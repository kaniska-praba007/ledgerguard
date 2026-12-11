"""Writes the sample business's November 2026 into data/synthetic/sms-2026-11/: `just gen-sample`.

Everything is SYNTHETIC. The purchases and sales are the worked example in
docs/research/02-how-gst-money-moves.md §9.1–9.2 (R2); three bills (hosur-004, hosur-007,
hosur-013) are reused unchanged from data/synthetic/d1-hosur, so their SHA-256 hashes still match
the frontend mock. Names, GSTINs and invoice numbers not in either are invented. The government
files use our reading of the portal layouts, which is UNVERIFIED (app/passports/importers.py).

The output is deterministic: running this again writes the same bytes.
"""

import csv
import io
import json
import random
from datetime import date
from decimal import Decimal
from hashlib import sha256
from typing import Any

from app.passports.importers import IMS_VIEW_LAYOUT, SALES_COLUMNS
from app.rules.packs import load_packs
from app.scripts.gen_bills import (
    HOSUR_OUT,
    SYNTHETIC_DIR,
    gstin,
    make_bill,
    make_line,
    render_bill,
)

OUT = SYNTHETIC_DIR / "sms-2026-11"
PERIOD = "2026-11"
R2 = "docs/research/02-how-gst-money-moves.md"
R2_WORKED = f"R2 §9 worked example ({R2})"
MANIFEST_PATH = "data/synthetic/sms-2026-11/manifest.json"
HOSUR_PATH = "data/synthetic/d1-hosur/manifest.json"

PEOPLE = (
    ("ramesh", "Ramesh", "owner", "ta"),
    ("karthik", "Karthik", "family", "ta"),
    ("lakshmi", "Lakshmi", "bookkeeper", "ta"),
    ("prakash", "Prakash", "ca", "en"),
)

# slug, name, city, state name, state code, language, GSTIN (None: invented here)
SUPPLIERS = (
    ("nandi-paint", "Nandi Paint Distributors", "Bengaluru", "Karnataka", "29", "kn",
     "29LSKCW3901K3ZJ"),
    ("kaveri-agencies", "Kaveri Agencies", "Bengaluru", "Karnataka", "29", "kn",
     "29GODOE6094V6ZP"),
    ("hosur-toiletries", "Hosur Toiletries Agency", "Hosur", "Tamil Nadu", "33", "ta", None),
    ("krishnagiri-cement", "Krishnagiri Cement Depot", "Krishnagiri", "Tamil Nadu", "33", "ta",
     None),
    ("hosur-fasteners", "Hosur Fasteners Wholesale", "Hosur", "Tamil Nadu", "33", "ta", None),
    ("hosur-tile-house", "Hosur Tile House", "Hosur", "Tamil Nadu", "33", "ta", None),
    ("hosur-salt-traders", "Hosur Salt Traders", "Hosur", "Tamil Nadu", "33", "ta", None),
)  # fmt: skip

# id, R2 row, supplier, invoice number, date, [(HSN, quantity, unit price)]
NEW_BILLS = (
    ("sms-001", "P1", "hosur-toiletries", "HTA/1182", date(2026, 11, 2),
     [("3305", 100, "400.00"), ("3306", 300, "100.00"), ("3401", 600, "50.00")]),
    ("sms-002", "P2", "krishnagiri-cement", "KCD-318", date(2026, 11, 5),
     [("2523", 300, "400.00")]),
    ("sms-003", "P3a", "nandi-paint", "0431", date(2026, 11, 9), [("3209", 12, "5000.00")]),
    ("sms-004", "P3a", "nandi-paint", "0468", date(2026, 11, 16), [("6907", 60, "900.00")]),
    ("sms-005", "P3a", "nandi-paint", "0492", date(2026, 11, 23), [("3917", 80, "450.00")]),
    ("sms-006", "P4", "hosur-fasteners", "HFW/207", date(2026, 11, 11),
     [("7318", 60, "300.00"), ("8205", 30, "400.00")]),
    ("sms-007", "P5", "hosur-tile-house", "HTH-094", date(2026, 11, 19),
     [("6907", 20, "1000.00")]),
)  # fmt: skip

# manifest id in d1-hosur, supplier it belongs to, note after the source
REUSED = (
    ("hosur-013", "nandi-paint", ""),
    ("hosur-004", "kaveri-agencies", ""),
    # Its printed GSTIN fails the check character, so it differs from the supplier's.
    ("hosur-007", "kaveri-agencies", " (expected rule GSTIN_CHECKSUM: FAIL)"),
)
BILLS_RECEIVED_ON = "2026-11-30"

# The learning pair (backend only, not in the screens' mock): this supplier prints series S, the
# government list shows series T, so a person has to say they are the same purchase. The lines are
# nil-rated, so neither bill moves any figure of the month.
# id, bill number, record number, date, received on, the government list that has it, taxable
LEARNING_PAIR = (
    ("sms-008", "S-212", "T-212", date(2026, 11, 26), "2026-12-14", "upload-2b-nov", "1200.00"),
    ("sms-009", "S-231", "T-231", date(2026, 11, 28), "2027-01-12", "upload-2b-dec", "900.00"),
)
LEARNING_SUPPLIER = "hosur-salt-traders"

# A record on the government list that the business has no bill for (R8 §5.1 step 7)
UNKNOWN = {"trade_name": "Tile seller, Hosur", "number": "TS/118", "date": date(2026, 11, 18),
           "taxable": "40000.00", "cgst": "3600.00", "sgst": "3600.00"}  # fmt: skip

CA_FLAG = {
    "id": "p5-own-shop-tiles",
    "bill": "sms-007",
    "raised_on": BILLS_RECEIVED_ON,
    "title": "Tiles laid in own shop floor (P5)",
    "detail": "Tile dealer, Hosur (TN). Taxable ₹20,000 at 18%: CGST ₹1,800 + SGST ₹1,800. "
    "Accepted in IMS, auto-populated in 3B Table 4A(5). Possible s.17(5)(d) if capitalised.",
    "amount": "3600.00",
    "rule_ref": "s.17(5)(d) CGST Act; Circular 170/02/2022-GST",
    "options": [
        {"id": "blocked", "label": "Blocked: reverse in Table 4B(1)", "keeps_credit": False},
        {"id": "temporary",
         "label": "Not decided yet: temporary reversal in 4B(2), reclaim via 4D(1)",
         "keeps_credit": False},
        {"id": "not_blocked", "label": "Not blocked: keep the credit", "keeps_credit": True},
    ],
    "source": f"{R2_WORKED} §9.2, P5 (assumed accountant decision)",
}  # fmt: skip


def _write(name: str, text: str) -> str:
    path = OUT / name
    path.write_text(text, encoding="utf-8", newline="\n")
    return sha256(path.read_bytes()).hexdigest()


def _json(value: Any) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def _portal_date(day: date) -> str:
    return day.strftime("%d-%m-%Y")


def _record(fields: dict, *, ims: str = "N") -> dict:
    return {
        "inum": fields["invoice_number"],
        "dt": _portal_date(date.fromisoformat(fields["invoice_date"])),
        "txval": float(fields["taxable_value"]),
        "igst": float(fields["igst_amount"]),
        "cgst": float(fields["cgst_amount"]),
        "sgst": float(fields["sgst_amount"]),
        "imsStatus": ims,
    }


def _portal(buyer_gstin: str, period: str, rows: list[tuple[str, str, dict]]) -> dict:
    """rows: (supplier GSTIN, trade name, invoice)"""
    suppliers: dict[str, dict] = {}
    for supplier_gstin, name, invoice in rows:
        entry = suppliers.setdefault(
            supplier_gstin, {"ctin": supplier_gstin, "trdnm": name, "inv": []}
        )
        entry["inv"].append(invoice)
    year, month = period.split("-")
    return {
        "gstin": buyer_gstin,
        "rtnprd": month + year,
        "docdata": {"b2b": list(suppliers.values())},
    }


def _sales(workshop: str, contractor: str, hotel: str, bengaluru: str) -> list[dict]:
    """R2 §9.1: S1 counter sales at 5%, S2 hardware to businesses at 18%, S3 to Bengaluru."""

    def row(number, day, buyer, pos, rate, taxable, igst="0.00", cgst="0.00", sgst="0.00"):
        return dict(zip(SALES_COLUMNS, (number, day, buyer, pos, rate, taxable, igst, cgst, sgst),
                        strict=True))  # fmt: skip

    return [
        row("", "2026-11-30", "", "33", "5", "120000.00", cgst="3000.00", sgst="3000.00"),
        row("SMS/311", "2026-11-07", workshop, "33", "18", "180000.00",
            cgst="16200.00", sgst="16200.00"),
        row("SMS/324", "2026-11-17", contractor, "33", "18", "150000.00",
            cgst="13500.00", sgst="13500.00"),
        row("SMS/339", "2026-11-27", hotel, "33", "18", "90000.00",
            cgst="8100.00", sgst="8100.00"),
        row("SMS/330", "2026-11-21", bengaluru, "29", "18", "50000.00", igst="9000.00"),
    ]  # fmt: skip


def _gstr1(buyer_gstin: str, sales: list[dict]) -> dict:
    def amounts(r: dict) -> dict:
        return {
            "rt": float(r["rate"]),
            "txval": float(r["taxable_value"]),
            "iamt": float(r["igst_amount"]),
            "camt": float(r["cgst_amount"]),
            "samt": float(r["sgst_amount"]),
        }

    return {
        "gstin": buyer_gstin,
        "fp": "112026",
        "b2b": [
            {
                "ctin": r["buyer_gstin"],
                "inv": [
                    {
                        "inum": r["invoice_number"],
                        "idt": _portal_date(date.fromisoformat(r["invoice_date"])),
                        "pos": r["place_of_supply"],
                        "itms": [{"itm_det": amounts(r)}],
                    }
                ],
            }
            for r in sales
            if r["buyer_gstin"]
        ],
        "b2cs": [
            {"pos": r["place_of_supply"], **amounts(r)} for r in sales if not r["buyer_gstin"]
        ],
    }


def _nil_rated_line(taxable: str) -> dict[str, str]:
    return {
        "hsn_code": "2501",
        "description": "Common salt 1 kg (nil-rated)",
        "quantity": "1",
        "unit": "LOT",
        "unit_price": taxable,
        "taxable_value": taxable,
        "cgst_amount": "0.00",
        "sgst_amount": "0.00",
        "igst_amount": "0.00",
        "cgst_rate": "0",
        "sgst_rate": "0",
        "igst_rate": "0.00",
    }


def generate() -> dict[str, Any]:
    packs = load_packs()
    OUT.mkdir(parents=True, exist_ok=True)
    hosur = json.loads((HOSUR_OUT / "manifest.json").read_text("utf-8"))
    from_hosur = {b["id"]: b for b in hosur["bills"]}
    buyer_fields = from_hosur["hosur-013"]["fields"]
    buyer = {
        "name": buyer_fields["recipient_name"],
        "address": buyer_fields["recipient_address"],
        "gstin": buyer_fields["recipient_gstin"],
        "state": "33",
        "state_name": "Tamil Nadu",
    }

    def invented(seed: str, state: str) -> str:
        return gstin(random.Random(f"sms:{seed}"), packs, state, date(2026, 11, 1))

    suppliers = [
        {
            "id": slug,
            "name": name,
            "city": city,
            "state": state_name,
            "gstin": known or invented(slug, code),
            "lang": lang,
            "wa_number": None,
            "filing_frequency": "MONTHLY",
        }
        for slug, name, city, state_name, code, lang, known in SUPPLIERS
    ]
    by_slug = {s["id"]: s for s in suppliers}

    bills = []
    fields_of: dict[str, tuple[str, dict]] = {}  # bill id -> (supplier slug, fields)
    for bill_id, r2_row, slug, number, day, lines in NEW_BILLS:
        s = by_slug[slug]
        mode = "inter" if s["gstin"][:2] != buyer["state"] else "intra"
        bill = make_bill(
            title="TAX INVOICE",
            supplier={
                "name": s["name"],
                "address": f"{s['city']}, {s['state']}",
                "gstin": s["gstin"],
            },
            recipient=buyer,
            number=number,
            on=day,
            lines=[
                make_line(packs, day, mode, hsn, qty, Decimal(price)) for hsn, qty, price in lines
            ],
        )
        digest = _write(f"{bill_id}.html", render_bill(bill))
        bills.append(
            {
                "id": bill_id,
                "supplier": slug,
                "received_on": BILLS_RECEIVED_ON,
                "source": f"{MANIFEST_PATH} · {bill_id}",
                "r2_row": r2_row,
                **bill,
                "files": {"html": f"{bill_id}.html", "html_sha256": digest},
            }
        )
        fields_of[bill_id] = (slug, bill["fields"])
    learned: dict[str, list[tuple[str, str, dict]]] = {}  # government file -> its records
    for bill_id, number, record_no, day, received_on, listed_in, taxable in LEARNING_PAIR:
        s = by_slug[LEARNING_SUPPLIER]
        bill = make_bill(
            title="TAX INVOICE",
            supplier={
                "name": s["name"],
                "address": f"{s['city']}, {s['state']}",
                "gstin": s["gstin"],
            },
            recipient=buyer,
            number=number,
            on=day,
            lines=[_nil_rated_line(taxable)],
            extra_fields={"tax_amount": "0.00"},  # printed as zero, not left out
        )
        digest = _write(f"{bill_id}.html", render_bill(bill))
        bills.append(
            {
                "id": bill_id,
                "supplier": LEARNING_SUPPLIER,
                "received_on": received_on,
                "source": f"{MANIFEST_PATH} · {bill_id} (learning pair)",
                **bill,
                "files": {"html": f"{bill_id}.html", "html_sha256": digest},
            }
        )
        record = _record({**bill["fields"], "invoice_number": record_no})
        learned.setdefault(listed_in, []).append((s["gstin"], s["name"], record))
    for bill_id, slug, note in REUSED:
        bills.append(
            {
                "id": bill_id,
                "supplier": slug,
                "received_on": BILLS_RECEIVED_ON,
                "source": f"{HOSUR_PATH} · {bill_id}{note}",
                "from": "d1-hosur",
            }
        )
        fields_of[bill_id] = (slug, from_hosur[bill_id]["fields"])

    def listed(bill_id: str, ims: str = "N") -> tuple[str, str, dict]:
        slug, fields = fields_of[bill_id]
        s = by_slug[slug]
        return s["gstin"], s["name"], _record(fields, ims=ims)

    # 0457 (hosur-013) is not on any November list; hosur-007's GSTIN cannot be on one.
    on_list = [b[0] for b in NEW_BILLS] + ["hosur-004"]
    unknown_gstin = invented("unknown-tiles", "33")

    def unknown(ims: str) -> tuple[str, str, dict]:
        fields = {
            "invoice_number": UNKNOWN["number"],
            "invoice_date": UNKNOWN["date"].isoformat(),
            "taxable_value": UNKNOWN["taxable"],
            "igst_amount": "0.00",
            "cgst_amount": UNKNOWN["cgst"],
            "sgst_amount": UNKNOWN["sgst"],
        }
        return unknown_gstin, UNKNOWN["trade_name"], _record(fields, ims=ims)

    def ims_view(day: date, rows) -> str:
        body = {**_portal(buyer["gstin"], PERIOD, rows), "viewdt": _portal_date(day)}
        return _json({"layout": IMS_VIEW_LAYOUT, "synthetic": True, "data": body})

    def gstr2b(period: str, day: date, rows) -> str:
        body = {**_portal(buyer["gstin"], period, rows), "gendt": _portal_date(day)}
        return _json({"synthetic": True, "data": body})

    sales = _sales(*(invented(f"customer-{n}", s) for n, s in enumerate(("33", "33", "33", "29"))))
    register = io.StringIO()
    writer = csv.DictWriter(register, SALES_COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(sales)

    paid_0457 = listed("hosur-013")
    # id, kind, period, received on, file name, contents
    files = [
        ("upload-sales-nov", "SALES_REGISTER", PERIOD, "2026-12-01",
         "sales-register-2026-11.sample.csv", register.getvalue()),
        ("upload-ims-nov", "IMS_2A_VIEW", PERIOD, "2026-12-08",
         "IMS-2A-view-2026-11.sample.json",
         ims_view(date(2026, 12, 8), [listed(i) for i in on_list])),
        ("upload-ims-nov-refresh", "IMS_2A_VIEW", PERIOD, "2026-12-10",
         "IMS-2A-view-2026-11-refresh.sample.json",
         ims_view(date(2026, 12, 10), [*(listed(i) for i in on_list), unknown("N")])),
        ("upload-gstr1-nov", "GSTR_1", PERIOD, "2026-12-11",
         "GSTR-1-2026-11.sample.json", _json(_gstr1(buyer["gstin"], sales))),
        # The story path: the owner said "not mine" and it was rejected in IMS before the 14th.
        ("upload-2b-nov", "GSTR_2B", PERIOD, "2026-12-14", "GSTR-2B-2026-11.sample.json",
         gstr2b(PERIOD, date(2026, 12, 14),
                [*(listed(i, "A" if i == "sms-007" else "N") for i in on_list), unknown("R"),
                 *learned["upload-2b-nov"]])),
        ("upload-2b-dec", "GSTR_2B", "2026-12", "2027-01-14", "GSTR-2B-2026-12.sample.json",
         gstr2b("2026-12", date(2027, 1, 14), [paid_0457, *learned["upload-2b-dec"]])),
    ]  # fmt: skip
    imports = []
    for ref, kind, period, received_on, name, text in files:
        imports.append(
            {
                "id": ref,
                "kind": kind,
                "period": period,
                "received_on": received_on,
                "by": "lakshmi",
                "file": name,
                "sha256": _write(name, text),
            }
        )

    manifest = {
        "set": "SMS-2026-11",
        "synthetic": True,
        "use": "the sample business in the demo; not for evaluation",
        "generator": "app.scripts.gen_sample",
        "source": f"{R2_WORKED}, §9.1 sales and §9.2 purchases",
        "period": PERIOD,
        "business": {
            "id": "sri-murugan",
            "name": buyer["name"],
            "town": "Hosur",
            "state": "Tamil Nadu",
            "state_code": "33",
            "gstin": buyer["gstin"],
            "scheme": "regular",
            "filing_frequency": "MONTHLY",
        },
        "people": [
            {"id": slug, "name": name, "role": role, "lang": lang}
            for slug, name, role, lang in PEOPLE
        ],
        "suppliers": suppliers,
        "bills": bills,
        "imports": imports,
        "ca_flags": [CA_FLAG],
        # the dates reconcile runs on, and the story ids of the cases it opens
        "reconcile_on": ["2026-12-08", "2026-12-10", "2026-12-14", "2027-01-14"],
        "case_ids": [
            {"bill": "hosur-013", "kind": "2b", "id": "case-0457"},
            {"bill": "hosur-004", "kind": "rate", "id": "rate-hosur-004"},
            {"record": UNKNOWN["number"], "id": "ims-tiles"},
        ],
    }
    _write("manifest.json", _json(manifest))
    return manifest


if __name__ == "__main__":
    made = generate()
    print(f"wrote {len(made['bills'])} bills and {len(made['imports'])} files to {OUT}")
