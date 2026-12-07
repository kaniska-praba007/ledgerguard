"""Extraction field names: the contract between the document agent and the rules. These are names
of fields, not regulatory values (K1). Flat fields are the invoice-level values (and the totals
for ARITHMETIC_TOTAL); `line_items` is the per-line contract (PR-3a, LINE_FIELD_NAMES)."""

FLAT_FIELDS = (
    "supplier_name", "supplier_address", "supplier_gstin",
    "recipient_name", "recipient_address", "recipient_gstin", "recipient_state",
    "invoice_number", "invoice_date", "place_of_supply", "delivery_address",
    "hsn_code", "description", "quantity", "unit",
    "taxable_value", "tax_rate", "cgst_amount", "sgst_amount", "igst_amount",
    "tax_amount", "total_value", "reverse_charge", "irn",
    "document_nature", "original_invoice_number", "original_invoice_date",
)  # fmt: skip

LINE_ITEMS = "line_items"
DATE_FIELDS = ("invoice_date", "original_invoice_date")
GSTIN_FIELDS = ("supplier_gstin", "recipient_gstin")
MONEY_FIELDS = (
    "taxable_value", "tax_amount", "total_value", "cgst_amount", "sgst_amount", "igst_amount",
    "unit_price",
)  # fmt: skip
RATE_FIELDS = ("cgst_rate", "sgst_rate", "igst_rate")  # percentages; "%" is dropped
NUMBER_FIELDS = (*MONEY_FIELDS, *RATE_FIELDS, "quantity")

# Canonical reverse_charge values, by what a bill or a model may write (upper-cased).
YES_NO = {"Y": "Y", "YES": "Y", "N": "N", "NO": "N"}

# The second pass reads only these: money, GSTIN and HSN codes (owner decision, docs/14 §8).
ESCALATE_FIELDS = frozenset((*MONEY_FIELDS, *GSTIN_FIELDS, "hsn_code"))
