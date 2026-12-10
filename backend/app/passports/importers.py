"""Parsers for imported files: GSTR-2B (portal JSON or Excel), the IMS/2A view, the business's own
GSTR-1 JSON and a sales register CSV. Pure: bytes in, rows out.

The layouts are UNVERIFIED against current portal downloads. The 2B and GSTR-1 JSON follow the
published GSTN shapes; the IMS/2A view layout is our own sample layout and says so in its `layout`
key. Anything that does not fit is rejected whole (ImportRejected): we never guess a figure.
"""

import csv
import io
import json
import zipfile
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from app.db.enums import ImportKind, ImsAction, ReturnSection

IMS_VIEW_LAYOUT = "lg-sample-ims-view-1"
MAX_ROWS = 20_000

_IMS = {"N": ImsAction.NONE, "A": ImsAction.ACCEPT, "R": ImsAction.REJECT, "P": ImsAction.PENDING}
_IMS_WORDS = {
    "": ImsAction.NONE,
    "no action": ImsAction.NONE,
    "accepted": ImsAction.ACCEPT,
    "rejected": ImsAction.REJECT,
    "pending": ImsAction.PENDING,
}
# GSTR-1 sections that carry tax and that we do not read: importing without them would be wrong.
_GSTR1_UNSUPPORTED = (
    "b2ba", "b2cl", "b2cla", "b2csa", "cdnr", "cdnra", "cdnur", "cdnura", "exp", "expa",
    "at", "ata", "txpd", "txpda", "supeco", "ecom",
)  # fmt: skip
SALES_COLUMNS = (
    "invoice_number", "invoice_date", "buyer_gstin", "place_of_supply", "rate",
    "taxable_value", "igst_amount", "cgst_amount", "sgst_amount",
)  # fmt: skip
# Excel header (lower case, spaces and "(₹)" removed) -> record field
_EXCEL_COLUMNS = {
    "gstinofsupplier": "supplier_gstin",
    "trade/legalname": "trade_name",
    "invoicenumber": "invoice_no",
    "invoicedate": "invoice_date",
    "taxablevalue": "taxable",
    "integratedtax": "igst",
    "centraltax": "cgst",
    "state/uttax": "sgst",
    "cess": "cess",
    "imsaction": "ims_action",
    "itcavailability": "itc_available",
}
_EXCEL_OPTIONAL = {"trade_name", "ims_action", "itc_available"}
_EXCEL_HEADER_SEARCH_ROWS = 10


class ImportRejected(ValueError):
    """The file is not one we can read exactly. Nothing is stored."""


@dataclass
class Parsed:
    records: list[dict[str, Any]] = field(default_factory=list)  # ReturnRecord fields
    sales: list[dict[str, Any]] = field(default_factory=list)  # SalesRecord fields
    as_of: date | None = None
    findings: list[str] = field(default_factory=list)


def _money(value: Any, where: str) -> Decimal:
    if value is None or value == "":
        raise ImportRejected(f"{where}: amount is missing")
    try:
        amount = Decimal(str(value).replace(",", ""))
    except InvalidOperation:
        raise ImportRejected(f"{where}: {value!r} is not an amount") from None
    if not amount.is_finite() or amount != amount.quantize(Decimal("0.01")):
        raise ImportRejected(f"{where}: {value!r} is not an amount in rupees and paise")
    return amount.quantize(Decimal("0.01"))


def _optional_money(value: Any, where: str) -> Decimal:
    """A tax head that is not charged is left out of the portal file."""
    return Decimal("0.00") if value in (None, "") else _money(value, where)


def _text(value: Any, where: str) -> str:
    text = "" if value is None else str(value).strip()
    if not text:
        raise ImportRejected(f"{where}: a required value is missing")
    return text


def _portal_date(value: Any, where: str) -> date:
    """dd-mm-yyyy (also dd/mm/yyyy), as the portal writes it."""
    try:
        return datetime.strptime(_text(value, where).replace("/", "-"), "%d-%m-%Y").date()
    except ValueError:
        raise ImportRejected(f"{where}: {value!r} is not a dd-mm-yyyy date") from None


def _portal_period(period: str) -> str:
    year, month = period.split("-")
    return month + year


def _check_period(found: Any, period: str) -> None:
    if str(found) != _portal_period(period):
        raise ImportRejected(f"the file is for return period {found!r}, not {period}")


def _check_gstin(found: Any, business_gstin: str | None) -> None:
    if business_gstin and str(found or "").upper() != business_gstin.upper():
        raise ImportRejected("the file is for a different GSTIN than this business")


def _object(value: Any, where: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ImportRejected(f"{where}: expected an object")
    return value


def _list(value: Any, where: str) -> list[Any]:
    if not isinstance(value, list):
        raise ImportRejected(f"{where}: expected a list")
    return value


def _json(data: bytes) -> dict[str, Any]:
    try:
        loaded = json.loads(data.decode("utf-8-sig"), parse_float=Decimal)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
        raise ImportRejected("the file is not readable JSON") from None
    return _object(loaded, "file")


def _record(doc: dict[str, Any], supplier: dict[str, Any], section: ReturnSection) -> dict:
    note = section == ReturnSection.CDNR
    where = f"{section.value.lower()} {doc.get('ntnum' if note else 'inum')!r}"
    code = doc.get("imsStatus", "N")
    if code not in _IMS:
        raise ImportRejected(f"{where}: unknown IMS status {code!r}")
    filed = supplier.get("supfildt")
    reported = supplier.get("supprd")
    return {
        "section": section.value,
        "supplier_gstin": _text(supplier.get("ctin"), where).upper(),
        "trade_name": supplier.get("trdnm"),
        "invoice_no": _text(doc.get("ntnum" if note else "inum"), where),
        "invoice_date": _portal_date(doc.get("dt"), where),
        "taxable": _money(doc.get("txval"), where),
        "igst": _optional_money(doc.get("igst"), where),
        "cgst": _optional_money(doc.get("cgst"), where),
        "sgst": _optional_money(doc.get("sgst"), where),
        "cess": _optional_money(doc.get("cess"), where),
        "ims_action": _IMS[code].value,
        "supplier_filed_on": _portal_date(filed, where) if filed else None,
        "supplier_period": f"{reported[2:]}-{reported[:2]}" if reported else None,
        "itc_available": doc.get("itcavl"),
    }


def _portal_records(data: dict[str, Any], period: str, gstin: str | None) -> list[dict[str, Any]]:
    _check_period(data.get("rtnprd"), period)
    _check_gstin(data.get("gstin"), gstin)
    sections = _object(data.get("docdata"), "docdata")
    unknown = sorted(k for k, v in sections.items() if k not in ("b2b", "cdnr") and v)
    if unknown:
        raise ImportRejected(f"sections not supported yet: {', '.join(unknown)}")
    records = []
    for key, docs_key, section in (
        ("b2b", "inv", ReturnSection.B2B),
        ("cdnr", "nt", ReturnSection.CDNR),
    ):
        for supplier in _list(sections.get(key, []), key):
            supplier = _object(supplier, key)
            for doc in _list(supplier.get(docs_key), f"{key}.{docs_key}"):
                records.append(_record(_object(doc, key), supplier, section))
    return records


def _gstr2b_json(data: bytes, period: str, gstin: str | None) -> Parsed:
    top = _json(data)
    if "layout" in top:
        raise ImportRejected("this is not a GSTR-2B download (it names another layout)")
    body = _object(top.get("data"), "data")
    return Parsed(
        records=_portal_records(body, period, gstin),
        as_of=_portal_date(body.get("gendt"), "data.gendt"),
    )


def _ims_view(data: bytes, period: str, gstin: str | None) -> Parsed:
    top = _json(data)
    if top.get("layout") != IMS_VIEW_LAYOUT:
        raise ImportRejected(f"unknown IMS/2A layout; only {IMS_VIEW_LAYOUT!r} is read")
    body = _object(top.get("data"), "data")
    return Parsed(
        records=_portal_records(body, period, gstin),
        as_of=_portal_date(body.get("viewdt"), "data.viewdt"),
    )


def _gstr2b_excel(data: bytes, period: str) -> Parsed:
    try:
        book = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except (zipfile.BadZipFile, InvalidFileException, KeyError, OSError, ValueError):
        raise ImportRejected("the file is not a readable Excel workbook") from None
    if "B2B" not in book.sheetnames:
        raise ImportRejected("the workbook has no B2B sheet")
    columns: dict[str, int] = {}
    records: list[dict[str, Any]] = []
    for number, row in enumerate(book["B2B"].iter_rows(values_only=True), start=1):
        if not columns:
            found = {}
            for i, cell in enumerate(row):
                name = str(cell or "").lower().replace("(₹)", "").replace(" ", "")
                if name in _EXCEL_COLUMNS:
                    found[_EXCEL_COLUMNS[name]] = i
            if set(_EXCEL_COLUMNS.values()) - _EXCEL_OPTIONAL <= set(found):
                columns = found
            elif number >= _EXCEL_HEADER_SEARCH_ROWS:
                break
            continue
        if all(cell in (None, "") for cell in row):
            continue
        records.append(_excel_record(row, columns, f"B2B row {number}"))
        if len(records) > MAX_ROWS:
            raise ImportRejected(f"more than {MAX_ROWS} rows")
    if not columns:
        raise ImportRejected("the B2B sheet does not have the expected column headings")
    return Parsed(
        records=records,
        findings=[
            "Only the B2B sheet was read; other sheets (credit notes, amendments) were not.",
            f"The workbook does not state a return period; filed under {period} as chosen.",
        ],
    )


def _excel_record(row: tuple, columns: dict[str, int], where: str) -> dict[str, Any]:
    def cell(name: str) -> Any:
        i = columns.get(name)
        return None if i is None or i >= len(row) else row[i]

    def amount(name: str) -> Decimal:
        value = cell(name)
        if isinstance(value, float):  # Excel stores numbers as binary floats
            value = f"{value:.6f}"
        return _money(value, where)

    day = cell("invoice_date")
    action = str(cell("ims_action") or "").strip().lower()
    if action not in _IMS_WORDS:
        raise ImportRejected(f"{where}: unknown IMS action {action!r}")
    return {
        "section": ReturnSection.B2B.value,
        "supplier_gstin": _text(cell("supplier_gstin"), where).upper(),
        "trade_name": cell("trade_name"),
        "invoice_no": _text(cell("invoice_no"), where),
        "invoice_date": day.date() if isinstance(day, datetime) else _portal_date(day, where),
        "taxable": amount("taxable"),
        "igst": amount("igst"),
        "cgst": amount("cgst"),
        "sgst": amount("sgst"),
        "cess": amount("cess"),
        "ims_action": _IMS_WORDS[action].value,
        "supplier_filed_on": None,
        "supplier_period": None,
        "itc_available": cell("itc_available"),
    }


def _gstr1(data: bytes, period: str, gstin: str | None) -> Parsed:
    top = _json(data)
    _check_period(top.get("fp"), period)
    _check_gstin(top.get("gstin"), gstin)
    unsupported = [k for k in _GSTR1_UNSUPPORTED if top.get(k)]
    if unsupported:
        raise ImportRejected(f"sections not supported yet: {', '.join(unsupported)}")
    if "b2b" not in top and "b2cs" not in top:
        raise ImportRejected("no b2b or b2cs section: this is not a GSTR-1 file")

    def row(source: dict[str, Any], where: str, **extra: Any) -> dict[str, Any]:
        return {
            "period": period,
            "rate": _money(source.get("rt"), where),
            "taxable": _money(source.get("txval"), where),
            "igst": _optional_money(source.get("iamt"), where),
            "cgst": _optional_money(source.get("camt"), where),
            "sgst": _optional_money(source.get("samt"), where),
            **extra,
        }

    sales = []
    for buyer in _list(top.get("b2b", []), "b2b"):
        buyer = _object(buyer, "b2b")
        for invoice in _list(buyer.get("inv"), "b2b.inv"):
            invoice = _object(invoice, "b2b.inv")
            where = f"b2b {invoice.get('inum')!r}"
            for item in _list(invoice.get("itms"), where):
                sales.append(
                    row(
                        _object(_object(item, where).get("itm_det"), where),
                        where,
                        invoice_no=_text(invoice.get("inum"), where),
                        invoice_date=_portal_date(invoice.get("idt"), where),
                        buyer_gstin=_text(buyer.get("ctin"), where).upper(),
                        place_of_supply=invoice.get("pos"),
                    )
                )
    for summary in _list(top.get("b2cs", []), "b2cs"):
        summary = _object(summary, "b2cs")
        sales.append(
            row(
                summary,
                "b2cs",
                invoice_no=None,
                invoice_date=None,
                buyer_gstin=None,
                place_of_supply=summary.get("pos"),
            )
        )
    return Parsed(sales=sales)


def _sales_csv(data: bytes, period: str) -> Parsed:
    try:
        reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
        if sorted(reader.fieldnames or []) != sorted(SALES_COLUMNS):
            raise ImportRejected(f"the columns must be exactly: {', '.join(SALES_COLUMNS)}")
        rows = list(reader)
    except (UnicodeDecodeError, csv.Error):
        raise ImportRejected("the file is not a readable UTF-8 CSV") from None
    sales = []
    for number, row in enumerate(rows, start=2):
        where = f"line {number}"
        if None in row or None in row.values():
            raise ImportRejected(f"{where}: wrong number of columns")
        try:
            day = date.fromisoformat(row["invoice_date"].strip())
        except ValueError:
            raise ImportRejected(f"{where}: invoice_date must be yyyy-mm-dd") from None
        if f"{day:%Y-%m}" != period:
            raise ImportRejected(f"{where}: dated {day}, outside {period}")
        sales.append(
            {
                "period": period,
                "invoice_no": row["invoice_number"].strip() or None,
                "invoice_date": day,
                "buyer_gstin": row["buyer_gstin"].strip().upper() or None,
                "place_of_supply": row["place_of_supply"].strip() or None,
                "rate": _money(row["rate"].strip(), where),
                "taxable": _money(row["taxable_value"].strip(), where),
                "igst": _optional_money(row["igst_amount"].strip(), where),
                "cgst": _optional_money(row["cgst_amount"].strip(), where),
                "sgst": _optional_money(row["sgst_amount"].strip(), where),
            }
        )
    return Parsed(sales=sales)


def parse(kind: ImportKind, data: bytes, period: str, business_gstin: str | None) -> Parsed:
    if kind == ImportKind.GSTR_2B:
        if data.startswith(b"PK"):  # an .xlsx file is a zip
            parsed = _gstr2b_excel(data, period)
        else:
            parsed = _gstr2b_json(data, period, business_gstin)
    elif kind == ImportKind.IMS_2A_VIEW:
        parsed = _ims_view(data, period, business_gstin)
    elif kind == ImportKind.GSTR_1:
        parsed = _gstr1(data, period, business_gstin)
    else:
        parsed = _sales_csv(data, period)
    if len(parsed.records) + len(parsed.sales) > MAX_ROWS:
        raise ImportRejected(f"more than {MAX_ROWS} rows")
    return parsed
