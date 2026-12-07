"""Recorded-model answers for tests. SYNTHETIC: invented bills, invented GSTINs whose check
character is computed with the pack's algorithm (not evidence that it matches GSTN). The same
shape `just extract-live --record` writes, so a real recording can replace any of them."""

import copy

from tests.rule_helpers import gstin_with_check

SUPPLIER = gstin_with_check("27AAAAA0000A1Z")  # state 27
BUYER = gstin_with_check("27BBBBB1111B1Z")  # state 27: same State, so CGST + SGST
BUYER_OTHER_STATE = gstin_with_check("29BBBBB1111B1Z")  # state 29


def e(value, conf=0.97):
    return {"value": value, "confidence": conf}


def line(
    hsn,
    desc,
    qty,
    price,
    taxable,
    cgst=None,
    sgst=None,
    igst=None,
    conf=0.96,
    rates=(None, None, None),
):  # (CGST, SGST, IGST) percentages as printed
    return {
        "hsn_code": e(hsn, conf), "description": e(desc, conf), "quantity": e(qty, conf),
        "unit_price": e(price, conf), "taxable_value": e(taxable, conf),
        "cgst_amount": e(cgst, conf), "sgst_amount": e(sgst, conf), "igst_amount": e(igst, conf),
        "cgst_rate": e(rates[0], conf), "sgst_rate": e(rates[1], conf),
        "igst_rate": e(rates[2], conf),
    }  # fmt: skip


def bill_fields(**over) -> dict:
    f = {
        "supplier_name": e("Sample Traders"), "supplier_address": e("1 Test Road, Pune"),
        "supplier_gstin": e(SUPPLIER), "recipient_name": e("Sample Buyer"),
        "recipient_address": e("2 Demo Lane, Pune"), "recipient_gstin": e(BUYER),
        "recipient_state": e("Maharashtra"), "invoice_number": e("INV-1001"),
        "invoice_date": e("2025-11-10"), "place_of_supply": e("Maharashtra"),
        "delivery_address": e(None), "hsn_code": e("2523"), "description": e("Cement 50kg bag"),
        "quantity": e("100"), "unit": e("BAG"), "taxable_value": e("10000.00"),
        "tax_rate": e("14"), "cgst_amount": e("1400.00"), "sgst_amount": e("1400.00"),
        "igst_amount": e(None), "tax_amount": e("2800.00"), "total_value": e("12800.00"),
        "reverse_charge": e("N"), "irn": e(None), "document_nature": e(None),
        "original_invoice_number": e(None), "original_invoice_date": e(None),
    }  # fmt: skip
    f.update(over)
    return f


def cement_bill(**over) -> dict:
    """Recorded steps for a November 2025 intra-state cement bill at 14% + 14%, which is the
    rate before 22 Sep 2025 (rate pack v3 says 9% + 9%)."""
    return {
        "classify": {"doc_type": "INVOICE", "confidence": 0.98, "reason": "Tax invoice."},
        "extract": {
            "fields": bill_fields(),
            "line_items": [line("2523", "Cement 50kg bag", "100", "100.00", "10000.00",
                                cgst="1400.00", sgst="1400.00", rates=("14", "14", "0.00"))],
        },
        **over,
    }  # fmt: skip


def not_an_invoice() -> dict:
    return {"classify": {"doc_type": "NOT_INVOICE", "confidence": 0.95, "reason": "A menu."}}


def patched(steps: dict, **flat) -> dict:
    """Copy of `steps` with flat extract fields replaced (use e(...) values)."""
    out = copy.deepcopy(steps)
    out["extract"]["fields"].update(flat)
    return out


if __name__ == "__main__":  # regenerate the committed fixture files
    import json
    from pathlib import Path

    here = Path(__file__).parent / "fixtures" / "model"
    for name, steps, note in (
        ("cement_nov_intra", cement_bill(), "November 2025 intra-state cement bill at 14%+14%"),
        ("menu_not_invoice", not_an_invoice(), "a restaurant menu (NS-21)"),
    ):
        body = {"_synthetic": True, "_note": f"SYNTHETIC: {note}", "model": "gemini-3.8-flash",
                "steps": steps}  # fmt: skip
        (here / f"{name}.json").write_text(json.dumps(body, indent=2) + "\n", "utf-8")
