"""Builders for the S2 reconcile tests. All data is synthetic."""

import io
import json
from datetime import date
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

from openpyxl import Workbook
from sqlmodel import Session

from app.db.enums import DataBadge, ImportKind
from app.db.models import Client, Document, Extraction, ImportBatch, Supplier, User
from app.passports.importers import IMS_VIEW_LAYOUT
from app.passports.imports import receive_import
from app.passports.reconcile import Reconciled, reconcile
from app.rules.service import evaluate_extraction
from tests.rule_helpers import PACKS, field

# the release day of gst.tolerances v3 and gst.timing_windows v2, or later
EVAL_DAY = date(2026, 12, 10)
PERIOD = "2026-11"
OUR_GSTIN = "33EXNLE3604R2ZA"  # the synthetic buyer of data/synthetic/d1-hosur
NANDI = "29LSKCW3901K3ZJ"
TILES = "33AAAAA0000A1Z5"
HOSUR = Path(__file__).resolve().parents[2] / "data" / "synthetic" / "d1-hosur" / "manifest.json"


def business(session: Session, *, sample: bool = True) -> Client:
    client = Client(
        name="Sri Murugan Stores (synthetic)",
        slug="sri-murugan" if sample else "real-co",
        gstin=OUR_GSTIN,
        is_sample=sample,
    )
    session.add(client)
    session.flush()
    for slug, role in (("lakshmi", "BOOKKEEPER"), ("ramesh", "OWNER")):
        session.add(User(client_id=client.id, name=slug, slug=slug, role=role))
    session.commit()
    return client


def supplier(session: Session, client: Client, gstin: str, frequency: str) -> None:
    session.add(Supplier(client_id=client.id, gstin=gstin, name="s", filing_frequency=frequency))
    session.commit()


def store_bill(
    session: Session,
    client: Client,
    fields: dict,
    *,
    received_on: date | None = None,
    badge: str | None = None,
) -> Document:
    """A document with one extraction, with the rules run on it."""
    content = json.dumps(fields, sort_keys=True, default=str).encode()
    digest = sha256(content).hexdigest()
    doc = Document(
        client_id=client.id, sha256=digest, mime="text/plain", size=len(content),
        original_filename="bill.txt", storage_key=digest, content=content,
        received_on=received_on, badge=badge,
    )  # fmt: skip
    session.add(doc)
    session.flush()
    extraction = Extraction(
        document_id=doc.id, doc_type="INVOICE", fields=fields,
        model_name="synthetic-test", prompt_version="none",
    )  # fmt: skip
    session.add(extraction)
    session.flush()
    evaluate_extraction(session, extraction.id, PACKS, evaluated_on=EVAL_DAY)
    session.commit()
    return doc


def bill(
    session, client, number, day, *,
    gstin=NANDI, taxable="50000.00", igst="9000.00", received_on=None,
):  # fmt: skip
    total = str(Decimal(taxable) + Decimal(igst))
    values = {
        "supplier_gstin": gstin, "invoice_number": number, "invoice_date": day,
        "taxable_value": taxable, "igst_amount": igst, "cgst_amount": "0.00",
        "sgst_amount": "0.00", "total_value": total,
    }  # fmt: skip
    fields = {k: field(v) for k, v in values.items()}
    return store_bill(session, client, fields, received_on=received_on)


def hosur_bill(session, client, bill_id: str) -> Document:
    manifest = json.loads(HOSUR.read_text("utf-8"))
    source = next(b for b in manifest["bills"] if b["id"] == bill_id)
    fields = {k: field(v) for k, v in source["fields"].items() if v is not None}
    lines = [{k: field(v) for k, v in line.items()} for line in source["line_items"]]
    fields["line_items"] = field(lines)
    return store_bill(session, client, fields)


def row(number, day, *, gstin=NANDI, taxable="50000.00", igst="9000.00", ims=None):
    """One portal invoice; `day` is ISO."""
    inv = {
        "inum": number,
        "dt": date.fromisoformat(day).strftime("%d-%m-%Y"),
        "txval": float(taxable),
        "igst": float(igst),
        "cgst": 0,
        "sgst": 0,
    }
    if ims:
        inv["imsStatus"] = ims
    return gstin, inv


def portal_body(rows, period=PERIOD):
    year, month = period.split("-")
    suppliers: dict[str, list] = {}
    for gstin, inv in rows:
        suppliers.setdefault(gstin, []).append(inv)
    return {
        "gstin": OUR_GSTIN,
        "rtnprd": month + year,
        "docdata": {"b2b": [{"ctin": g, "inv": v} for g, v in suppliers.items()]},
    }


def gstr2b(rows, period=PERIOD, on="14-12-2026") -> bytes:
    return json.dumps({"data": {**portal_body(rows, period), "gendt": on}}).encode()


def ims_view(rows, period=PERIOD, on="08-12-2026") -> bytes:
    body = {**portal_body(rows, period), "viewdt": on}
    return json.dumps({"layout": IMS_VIEW_LAYOUT, "data": body}).encode()


def excel_2b(rows, *, headings=None) -> bytes:
    book = Workbook()
    sheet = book.active
    sheet.title = "B2B"
    sheet.append(["Goods and Services Tax - GSTR-2B (synthetic)"])
    sheet.append(
        headings
        or [
            "GSTIN of supplier", "Trade/Legal name", "Invoice number", "Invoice Date",
            "Taxable Value (₹)", "Integrated Tax(₹)", "Central Tax(₹)", "State/UT Tax(₹)",
            "Cess(₹)",
        ]
    )  # fmt: skip
    for values in rows:
        sheet.append(list(values))
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def load(session, client, kind: ImportKind, data: bytes, on: date, period=PERIOD) -> ImportBatch:
    batch = receive_import(
        session, client, kind=kind, period=period, filename="synthetic-file", data=data,
        received_on=on, received_by=None, badge=DataBadge.SAMPLE, packs=PACKS,
        evaluated_on=EVAL_DAY,
    )  # fmt: skip
    session.commit()
    return batch


def run(session, client, as_of: date, period=PERIOD) -> Reconciled:
    out = reconcile(session, client, period, as_of, PACKS, evaluated_on=EVAL_DAY)
    session.commit()
    return out
