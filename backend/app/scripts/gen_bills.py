"""D1 synthetic bill generator: `just gen-bills [count] [seed]`, and the Hosur demo set:
`just gen-bills-hosur`. Plans: docs/plans/S1-synthetic-generator.md, S1-hosur-demo-set.md.

Writes one HTML file per bill, a PDF of each rendered by headless Microsoft Edge (HTML only if Edge
cannot run) and `manifest.json` with the ground truth. D1 is the DEVELOPMENT set only: the D2
hold-out set must be authored separately, by someone other than lane B.

Ground truth is by construction. Each recipe declares what it seeded and so which rule outcomes it
expects; this module never runs the rules to fill the manifest. Rates, state codes, the change date
and the GSTIN check algorithm come from the rule packs. All names, addresses and GSTINs are
invented; "valid GSTIN" only means it passes the pack's UNVERIFIED checksum.
"""

import argparse
import html
import json
import random
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from hashlib import sha256
from pathlib import Path
from typing import Any

from app.rules.gstin import ALGORITHMS
from app.rules.packs import PackRegistry, load_packs

FOOTER = "SYNTHETIC — for testing"
SYNTHETIC_DIR = Path(__file__).resolve().parents[3] / "data" / "synthetic"
DEFAULT_OUT = SYNTHETIC_DIR / "d1"
HOSUR_OUT = SYNTHETIC_DIR / "d1-hosur"

RATES = "gst.tax_rates_demo"
CHANGE_VERSION = 3  # the pack version whose effective_from is the NS-26 change date
CEMENT = "2523"
CENT = Decimal("0.01")
ABSENT = "0.00"  # a tax head not charged on the bill: confidently absent (p-extract-02)
HEADS = ("CGST", "SGST", "IGST")
HUNDRED = Decimal(100)  # percent conversion

# head -> rate key in the rate pack
RATE_KEYS = {
    "CGST": "cgst_rate_percent",
    "SGST": "sgst_utgst_rate_percent",
    "IGST": "igst_rate_percent",
}
HEADS_FOR = {"intra": ("CGST", "SGST"), "inter": ("IGST",), "none": ()}


@dataclass(frozen=True)
class Product:
    name: str
    unit: str
    price: tuple[int, int]  # invented rupee range
    qty: tuple[int, int]


PRODUCTS = {
    "2523": Product("Cement 50 kg bag", "BAG", (330, 420), (10, 80)),
    "7318": Product("Hex bolts M10, box of 100", "BOX", (180, 400), (2, 30)),
    "8205": Product("Claw hammer 500 g", "NOS", (250, 600), (2, 25)),
    "3209": Product("Emulsion paint 20 L", "CAN", (2500, 6000), (1, 8)),
    "3917": Product("PVC pipe 25 mm, 3 m", "NOS", (150, 500), (5, 60)),
    "6907": Product("Ceramic floor tile 600x600, box", "BOX", (400, 900), (5, 50)),
    "3305": Product("Hair oil 200 ml", "NOS", (80, 300), (6, 60)),
    "3306": Product("Toothpaste 150 g", "NOS", (50, 150), (12, 90)),
    "33061010": Product("Tooth powder 100 g", "NOS", (40, 120), (12, 90)),
    "3401": Product("Toilet soap bar 100 g", "NOS", (20, 60), (24, 144)),
}
NAME_FIRST = ("Sri Ganesh", "Maple Leaf", "Blue Lotus", "Kaveri", "Orchid", "Mango Grove",
              "Silver Oak", "Sunrise", "Banyan", "Coral Reef")  # fmt: skip
NAME_LAST = ("Hardware Traders", "Builders Supply", "General Stores", "Distributors",
             "Paints and Tools", "Agencies", "Enterprises", "Wholesale Mart")  # fmt: skip
STREETS = ("Market Road", "Station Road", "Temple Street", "Industrial Estate", "Lake View Road")
STATE_CHOICES = ("27", "29", "33", "24", "07", "19", "36", "32")

# Hosur demo story (research 00-summary.md): the buyer is a regular monthly filer in Tamil Nadu who
# buys mostly from Karnataka. Names are invented; state codes are looked up in gst.state_codes.
KARNATAKA, TAMIL_NADU = "29", "33"
HOSUR_BUYER_NAME = "Sri Murugan Stores & Hardwares"
HOSUR_PERIOD = date(2026, 11, 1)  # the demo tax period, November 2026 (after the NS-26 change)
STORY_SUPPLIER = "Nandi Paint Distributors"
STORY_NUMBER = "0457"
STORY_DATE = date(2026, 11, 3)
STORY_LINE = ("3209", 10, Decimal("5000.00"))  # 10 cans x 5,000 = 50,000 taxable; 18% IGST = 9,000
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


# ---------------------------------------------------------------------------- values and parties


def money(d: Decimal) -> str:
    return format(d.quantize(CENT, ROUND_HALF_UP), "f")


def change_date(packs: PackRegistry) -> date:
    return packs.get(RATES, CHANGE_VERSION).effective_from


def after_change(rng: random.Random, packs: PackRegistry) -> date:
    return change_date(packs) + timedelta(days=rng.randint(40, 65))


def before_change(rng: random.Random, packs: PackRegistry) -> date:
    return change_date(packs) - timedelta(days=rng.randint(5, 40))


def either_side(rng: random.Random, packs: PackRegistry) -> date:
    return rng.choice((before_change, after_change))(rng, packs)


def fy_label(on: date) -> str:
    start = on.year if on.month >= 4 else on.year - 1
    return f"{start % 100:02d}-{(start + 1) % 100:02d}"


def number_slash(on: date, n: int) -> str:
    return f"INV/{fy_label(on)}/{n:04d}"


def number_plain(on: date, n: int) -> str:
    return str(n)


def number_dash(on: date, n: int) -> str:
    return f"A-{n:03d}"


def any_number(rng: random.Random, on: date) -> str:
    return rng.choice((number_slash, number_plain, number_dash))(on, rng.randint(1, 400))


def gstin(rng: random.Random, packs: PackRegistry, state: str, on: date) -> str:
    """Invented GSTIN whose check character passes the pack's algorithm."""
    algo = packs.resolve("gst.gstin_format", on).value["checksum_algorithm"]
    pan = (
        "".join(rng.choice(LETTERS) for _ in range(5))
        + f"{rng.randint(0, 9999):04d}"
        + rng.choice(LETTERS)
    )
    payload = f"{state}{pan}{rng.randint(1, 9)}Z"
    return payload + ALGORITHMS[algo["algorithm"]](payload, algo)


def wrong_check(rng: random.Random, packs: PackRegistry, good: str, on: date) -> str:
    alphabet = packs.resolve("gst.gstin_format", on).value["checksum_algorithm"]["alphabet"]
    return good[:-1] + rng.choice([c for c in alphabet if c != good[-1]])


def party(
    rng: random.Random, packs: PackRegistry, state: str, on: date, city: str | None = None
) -> dict[str, str]:
    state_name = packs.resolve("gst.state_codes", on).value["states"][state].title()
    place = f"{city}, {state_name}" if city else state_name
    return {
        "name": f"{rng.choice(NAME_FIRST)} {rng.choice(NAME_LAST)}",
        "address": f"{rng.randint(1, 240)}, {rng.choice(STREETS)}, {place}",
        "state": state,
        "state_name": state_name,
        "gstin": gstin(rng, packs, state, on),
    }


def parties(rng, packs, on, *, inter: bool) -> tuple[dict, dict]:
    supplier_state = rng.choice(STATE_CHOICES)
    recipient_state = supplier_state
    if inter:
        recipient_state = rng.choice([s for s in STATE_CHOICES if s != supplier_state])
    return party(rng, packs, supplier_state, on), party(rng, packs, recipient_state, on)


@dataclass
class Scene:
    """Who buys, from where and when. `d1` keeps each recipe's own choices and random draws, so
    D1 output does not change; `hosur` is the demo story: one Tamil Nadu buyer, Karnataka
    suppliers (IGST) except the recipes marked local, and "after the change" in November 2026."""

    profile: str = "d1"
    buyer: dict[str, str] | None = None
    told: set[str] = field(default_factory=set)  # storyline bills already written

    @property
    def hosur(self) -> bool:
        return self.profile == "hosur"

    def inter(self, d1_inter: bool, *, local: bool = False) -> bool:
        return (not local) if self.hosur else d1_inter

    def after(self, rng: random.Random, packs: PackRegistry) -> date:
        if not self.hosur:
            return after_change(rng, packs)
        return HOSUR_PERIOD + timedelta(days=rng.randint(0, 29))

    def either(self, rng: random.Random, packs: PackRegistry) -> date:
        if not self.hosur:
            return either_side(rng, packs)
        return rng.choice((before_change, self.after))(rng, packs)

    def parties(self, rng, packs, on, *, inter: bool) -> tuple[dict, dict]:
        if not self.hosur:
            return parties(rng, packs, on, inter=inter)
        state, city = (KARNATAKA, "Bengaluru") if inter else (TAMIL_NADU, "Hosur")
        return party(rng, packs, state, on, city=city), self.buyer


def hosur_buyer(seed: int, packs: PackRegistry) -> dict[str, str]:
    """Ramesh's business: a fixed name and a synthetic state-33 GSTIN that passes the checksum."""
    made = party(random.Random(f"{seed}:buyer"), packs, TAMIL_NADU, HOSUR_PERIOD, city="Hosur")
    return {**made, "name": HOSUR_BUYER_NAME}


def mode_of(inter: bool) -> str:
    return "inter" if inter else "intra"


# ---------------------------------------------------------------------------- lines and bills


def build_lines(
    rng: random.Random,
    packs: PackRegistry,
    on: date,
    heads_mode: str,
    hsns: list[str],
    *,
    rate_override: dict[str, dict[str, str]] | None = None,
    amount_error: tuple[int, Decimal] | None = None,
) -> list[dict[str, Any]]:
    """Printed lines. `rate_override` = {hsn: {head: rate}} seeds a wrong rate; `amount_error` =
    (line number, extra rupees) makes that line's amount differ from quantity x unit price."""
    lines = []
    for number, hsn in enumerate(hsns, start=1):
        product = PRODUCTS[hsn]
        qty = rng.randint(*product.qty)
        price = Decimal(rng.randint(*product.price)) + Decimal(rng.choice(("0.00", "0.50")))
        extra = amount_error[1] if amount_error and amount_error[0] == number else Decimal(0)
        lines.append(
            make_line(packs, on, heads_mode, hsn, qty, price, extra, (rate_override or {}).get(hsn))
        )
    return lines


def make_line(
    packs: PackRegistry,
    on: date,
    heads_mode: str,
    hsn: str,
    qty: int,
    price: Decimal,
    extra: Decimal = Decimal(0),
    rates_override: dict[str, str] | None = None,
) -> dict[str, Any]:
    """One printed line; tax at the pack's rate for the date unless `rates_override` says else."""
    rates = packs.resolve(RATES, on).value["hsn_rates"]
    product = PRODUCTS[hsn]
    amount = qty * price + extra
    line: dict[str, Any] = {
        "hsn_code": hsn,
        "description": product.name,
        "quantity": str(qty),
        "unit": product.unit,
        "unit_price": money(price),
        "taxable_value": money(amount),
        **{f"{h.lower()}_amount": ABSENT for h in HEADS},
        **{f"{h.lower()}_rate": ABSENT for h in HEADS},
    }
    for head in HEADS_FOR[heads_mode]:
        rate = (rates_override or {}).get(head) or str(rates[hsn][RATE_KEYS[head]])
        line[f"{head.lower()}_rate"] = rate
        line[f"{head.lower()}_amount"] = money(amount * Decimal(rate) / HUNDRED)
    return line


def expected_rules(
    n_lines: int, *, bad_lines: tuple[int, ...] = (), **overrides: str
) -> list[dict]:
    """Expected outcomes in the order the rule service produces them. Defaults to PASS."""

    def one(rule_id: str) -> dict:
        return {"rule_id": rule_id, "status": overrides.get(rule_id, "PASS")}

    lines = [
        {"rule_id": "ARITHMETIC_LINE", "line": i, "status": "FAIL" if i in bad_lines else "PASS"}
        for i in range(1, n_lines + 1)
    ]
    return [
        one("GSTIN_FORMAT"),
        one("GSTIN_CHECKSUM"),
        one("ARITHMETIC_TOTAL"),
        *lines,
        one("TAX_TYPE"),
        one("TAX_RATE"),
        one("DUPLICATE"),
        one("MISSING_FIELD"),
    ]


def _sum(lines: list[dict], key: str) -> Decimal:
    return sum((Decimal(ln[key]) for ln in lines), Decimal(0))


def charged_heads(line: dict) -> list[str]:
    return [h for h in HEADS if Decimal(line[f"{h.lower()}_rate"]) > 0]


def make_bill(
    *,
    title: str,
    supplier: dict,
    recipient: dict,
    number: str,
    on: date,
    lines: list[dict],
    doc_type: str = "INVOICE",
    total_delta: Decimal = Decimal(0),
    extra_fields: dict[str, str] | None = None,
    note: str | None = None,
) -> dict[str, Any]:
    taxable = _sum(lines, "taxable_value")
    heads = {h: _sum(lines, f"{h}_amount") for h in ("cgst", "sgst", "igst")}
    # A bill that charges no tax prints no total-tax figure.
    tax = sum(heads.values(), Decimal(0)) if charged_heads(lines[0]) else None
    single = lines[0] if len(lines) == 1 else None
    fields = {
        "supplier_name": supplier["name"],
        "supplier_address": supplier["address"],
        "supplier_gstin": supplier["gstin"],
        "recipient_name": recipient["name"],
        "recipient_address": recipient["address"],
        "recipient_gstin": recipient["gstin"],
        "invoice_number": number,
        "invoice_date": on.isoformat(),
        "place_of_supply": f"{recipient['state_name']} ({recipient['state']})",
        "reverse_charge": "N",
        "hsn_code": single["hsn_code"] if single else None,
        "description": single["description"] if single else None,
        "tax_rate": None,  # these layouts print rates in the line columns only
        "taxable_value": money(taxable),
        **{f"{h}_amount": money(v) for h, v in heads.items()},
        "tax_amount": None if tax is None else money(tax),
        "total_value": money(taxable + (tax or Decimal(0)) + total_delta),
        **(extra_fields or {}),
    }
    return {
        "doc_type": doc_type,
        "title": title,
        "note": note,
        "fields": fields,
        "line_items": lines,
    }


def labelled(bill: dict, scenario: str, expected: list[dict], **meta: Any) -> dict:
    return {
        "scenario": scenario,
        "scenario_ids": meta.get("ids", []),
        "seeded_error": meta.get("error"),
        **bill,
        "expected_rules": expected,
    }


# ---------------------------------------------------------------------------- recipes (catalogue)
# Each: (rng, packs, this_cycle, scene) -> bill. `this_cycle` holds the earlier bills of the same
# pass through the catalogue, so a recipe can copy or refer to the first one. `scene` picks parties
# and dates (D1 or the Hosur story) without changing what the recipe seeds.


def clean_intra(rng, packs, cycle, scene):
    on = scene.after(rng, packs)
    sup, rec = scene.parties(rng, packs, on, inter=scene.inter(False, local=True))
    lines = build_lines(rng, packs, on, "intra", ["3305", "3401", "3306"])
    bill = make_bill(title="TAX INVOICE", supplier=sup, recipient=rec,
                     number=number_slash(on, 45), on=on, lines=lines)  # fmt: skip
    bill["_parties"] = (sup, rec)
    return labelled(bill, "clean_intra_state", expected_rules(3))


def duplicate_copy(rng, packs, cycle, scene):
    first = cycle[0]
    on = date.fromisoformat(first["fields"]["invoice_date"]) + timedelta(days=1)
    bill = {k: first[k] for k in ("doc_type", "title", "note", "line_items")}
    bill["fields"] = {**first["fields"], "invoice_date": on.isoformat()}
    return labelled(
        bill, "duplicate_of_first", expected_rules(len(bill["line_items"]), DUPLICATE="FAIL"),
        ids=["NS-09"],
        error=f"same supplier and invoice number as {first['id']}, dated one day later",
    )  # fmt: skip


def clean_inter_before(rng, packs, cycle, scene):
    on = before_change(rng, packs)
    sup, rec = scene.parties(rng, packs, on, inter=scene.inter(True))
    lines = build_lines(rng, packs, on, "inter", [CEMENT, "7318", "8205"])
    bill = make_bill(title="TAX INVOICE", supplier=sup, recipient=rec,
                     number=number_plain(on, 45), on=on, lines=lines)  # fmt: skip
    return labelled(bill, "clean_inter_state_before_change", expected_rules(3), ids=["NS-26"])


def wrong_rate(rng, packs, cycle, scene):
    on = scene.after(rng, packs)
    old = packs.get(RATES, CHANGE_VERSION - 1).value["hsn_rates"][CEMENT]
    mode = mode_of(scene.inter(False))
    override = {h: str(old[RATE_KEYS[h]]) for h in HEADS_FOR[mode]}
    sup, rec = scene.parties(rng, packs, on, inter=mode == "inter")
    lines = build_lines(rng, packs, on, mode, [CEMENT], rate_override={CEMENT: override})
    bill = make_bill(title="TAX INVOICE", supplier=sup, recipient=rec,
                     number=number_dash(on, 45), on=on, lines=lines)  # fmt: skip
    return labelled(
        bill, "cement_at_previous_rate", expected_rules(1, TAX_RATE="FAIL"), ids=["NS-26"],
        error=f"cement charged at {' + '.join(f'{h} {r}%' for h, r in override.items())}, "
              "the rates in force before the change",
    )  # fmt: skip


def wrong_tax_type(rng, packs, cycle, scene):
    on = scene.either(rng, packs)
    sup, rec = scene.parties(rng, packs, on, inter=scene.inter(True))
    lines = build_lines(rng, packs, on, "intra", ["3917", "6907"])
    bill = make_bill(title="TAX INVOICE", supplier=sup, recipient=rec,
                     number=any_number(rng, on), on=on, lines=lines)  # fmt: skip
    return labelled(
        bill, "wrong_tax_type", expected_rules(2, TAX_TYPE="FAIL"),
        error="CGST + SGST charged although supplier and recipient are in different States",
    )  # fmt: skip


def line_arithmetic_off(rng, packs, cycle, scene):
    on = scene.either(rng, packs)
    inter = scene.inter(False)
    sup, rec = scene.parties(rng, packs, on, inter=inter)
    floor = int(Decimal(packs.resolve("gst.tolerances", on).value["line_amount_inr"]) * 100)
    extra = Decimal(rng.randint(floor, floor * 5))
    hsns = ["3209", "7318", "8205"]
    lines = build_lines(rng, packs, on, mode_of(inter), hsns, amount_error=(2, extra))
    bill = make_bill(title="TAX INVOICE", supplier=sup, recipient=rec,
                     number=any_number(rng, on), on=on, lines=lines)  # fmt: skip
    return labelled(
        bill, "line_arithmetic_off", expected_rules(3, bad_lines=(2,)), ids=["NS-13"],
        error=f"line 2 amount is {money(extra)} more than quantity x unit price",
    )  # fmt: skip


def bad_gstin(rng, packs, cycle, scene):
    on = scene.either(rng, packs)
    sup, rec = scene.parties(rng, packs, on, inter=scene.inter(True))
    good = sup["gstin"]
    sup = {**sup, "gstin": wrong_check(rng, packs, good, on)}
    lines = build_lines(rng, packs, on, "inter", ["6907", "3917"])
    bill = make_bill(title="TAX INVOICE", supplier=sup, recipient=rec,
                     number=any_number(rng, on), on=on, lines=lines)  # fmt: skip
    return labelled(
        bill, "wrong_gstin_check_character", expected_rules(2, GSTIN_CHECKSUM="FAIL"),
        ids=["NS-10"],
        error=f"supplier GSTIN check character should be {good[-1]}, printed {sup['gstin'][-1]}",
    )  # fmt: skip


def menu(rng, packs, cycle, scene):
    dishes = ["Idli sambar", "Masala dosa", "Veg thali", "Lemon rice", "Curd rice",
              "Paneer butter masala", "Butter naan", "Filter coffee", "Masala chai"]  # fmt: skip
    items = [
        {"name": d, "price": money(Decimal(rng.randrange(20, 260, 5)))}
        for d in rng.sample(dishes, 6)
    ]
    return {
        "scenario": "non_invoice_menu",
        "scenario_ids": ["NS-21"],
        "seeded_error": "not an invoice: a restaurant menu",
        "doc_type": "NOT_INVOICE",
        "title": f"{rng.choice(NAME_FIRST)} Cafe — Menu",
        "note": None,
        "fields": {},
        "line_items": [],
        "menu_items": items,
        "expected_rules": [],  # classification stops the pipeline before any rule
    }


def missing_field(rng, packs, cycle, scene):
    on = scene.either(rng, packs)
    inter = scene.inter(False)
    sup, rec = scene.parties(rng, packs, on, inter=inter)
    lines = build_lines(rng, packs, on, mode_of(inter), ["33061010", "3401"])
    bill = make_bill(title="TAX INVOICE", supplier=sup, recipient=rec,
                     number=any_number(rng, on), on=on, lines=lines)  # fmt: skip
    bill["fields"]["supplier_address"] = None
    return labelled(
        bill, "missing_supplier_address", expected_rules(2, MISSING_FIELD="FAIL"),
        error="supplier address is not printed",
    )  # fmt: skip


def credit_note(rng, packs, cycle, scene):
    first = cycle[0]
    sup, rec = first["_parties"]
    original_on = date.fromisoformat(first["fields"]["invoice_date"])
    on = original_on + timedelta(days=rng.randint(5, 14))
    lines = build_lines(rng, packs, on, "intra", [first["line_items"][0]["hsn_code"]])
    bill = make_bill(
        title="CREDIT NOTE", doc_type="CREDIT_NOTE", supplier=sup, recipient=rec,
        number=f"CN/{fy_label(on)}/{rng.randint(1, 99):04d}", on=on, lines=lines,
        extra_fields={
            "document_nature": "Credit Note",
            "original_invoice_number": first["fields"]["invoice_number"],
            "original_invoice_date": first["fields"]["invoice_date"],
        },
        note="Goods returned.",
    )  # fmt: skip
    return labelled(bill, "credit_note", expected_rules(1))


def bill_of_supply(rng, packs, cycle, scene):
    # A composition supplier cannot supply goods inter-State (s.10(2)(c) CGST Act): always local.
    on = scene.either(rng, packs)
    sup, rec = scene.parties(rng, packs, on, inter=scene.inter(False, local=True))
    lines = build_lines(rng, packs, on, "none", ["3306", "3401"])
    bill = make_bill(
        title="BILL OF SUPPLY", doc_type="BILL_OF_SUPPLY", supplier=sup, recipient=rec,
        number=any_number(rng, on), on=on, lines=lines,
        note="Composition taxable person. Tax is not collected on this supply.",
    )  # fmt: skip
    # No tax is printed, so the three rules that need a tax amount cannot decide (issue #34).
    expected = expected_rules(
        2, ARITHMETIC_TOTAL="UNCERTAIN", TAX_TYPE="UNCERTAIN", TAX_RATE="UNCERTAIN"
    )
    return labelled(bill, "composition_bill_of_supply", expected)


def total_off(rng, packs, cycle, scene):
    on = scene.either(rng, packs)
    sup, rec = scene.parties(rng, packs, on, inter=scene.inter(True))
    floor = int(Decimal(packs.resolve("gst.tolerances", on).value["invoice_total_inr"]) * 100)
    extra = Decimal(rng.randint(floor, floor * 5))
    lines = build_lines(rng, packs, on, "inter", ["3209", "3305"])
    bill = make_bill(title="TAX INVOICE", supplier=sup, recipient=rec,
                     number=any_number(rng, on), on=on, lines=lines, total_delta=extra)  # fmt: skip
    return labelled(
        bill, "invoice_total_off", expected_rules(2, ARITHMETIC_TOTAL="FAIL"), ids=["NS-13"],
        error=f"invoice total is {money(extra)} more than taxable value plus tax",
    )  # fmt: skip


def hosur_storyline_0457(rng, packs, cycle, scene):
    """The demo's stuck bill: paint from Bengaluru, ₹9,000 IGST, that the supplier has not yet
    reported. The bill itself is clean; what goes wrong is outside it (absent from GSTR-2B).
    Written once; later passes through the catalogue get an ordinary Bengaluru paint bill."""
    first = STORY_NUMBER not in scene.told
    scene.told.add(STORY_NUMBER)
    on = STORY_DATE if first else scene.after(rng, packs)
    sup, rec = scene.parties(rng, packs, on, inter=True)
    if first:
        sup = {**sup, "name": STORY_SUPPLIER}
    hsn, qty, price = STORY_LINE
    lines = [make_line(packs, on, "inter", hsn, qty, price)]
    number = STORY_NUMBER if first else any_number(rng, on)
    bill = make_bill(title="TAX INVOICE", supplier=sup, recipient=rec,
                     number=number, on=on, lines=lines)  # fmt: skip
    return labelled(
        bill, "hosur_storyline_0457" if first else "hosur_clean_paint", expected_rules(1),
        error=None,
    )  # fmt: skip


CATALOGUE: tuple[Callable, ...] = (
    clean_intra,
    duplicate_copy,
    clean_inter_before,
    wrong_rate,
    wrong_tax_type,
    line_arithmetic_off,
    bad_gstin,
    menu,
    missing_field,
    credit_note,
    bill_of_supply,
    total_off,
)
HOSUR_CATALOGUE: tuple[Callable, ...] = (*CATALOGUE, hosur_storyline_0457)
PROFILES = {"d1": (CATALOGUE, "d1", DEFAULT_OUT), "hosur": (HOSUR_CATALOGUE, "hosur", HOSUR_OUT)}


def build_bills(
    count: int, seed: int, packs: PackRegistry, profile: str = "d1"
) -> list[dict[str, Any]]:
    """Bill i uses its own generator seeded by (seed, i): a larger count never changes earlier
    bills. Recipes cycle once the catalogue is used up."""
    catalogue, prefix, _ = PROFILES[profile]
    scene = Scene(profile, hosur_buyer(seed, packs) if profile == "hosur" else None)
    bills: list[dict[str, Any]] = []
    for i in range(count):
        position = i % len(catalogue)
        rng = random.Random(f"{seed}:{i}")
        bill = catalogue[position](rng, packs, bills[i - position : i], scene)
        bills.append({"id": f"{prefix}-{i + 1:03d}", **bill})
    return bills


# ---------------------------------------------------------------------------- HTML

CSS = """
@page { size: A4; margin: 12mm; }
body { font-family: Arial, sans-serif; font-size: 11px; color: #111; margin: 0; }
h1 { font-size: 16px; text-align: center; margin: 0 0 10px; }
.parties { display: flex; justify-content: space-between; gap: 24px; margin-bottom: 10px; }
.parties > div { flex: 1; }
p { margin: 2px 0; }
table { width: 100%; border-collapse: collapse; margin-top: 8px; }
th, td { border: 1px solid #555; padding: 3px 4px; }
td.n { text-align: right; white-space: nowrap; }
table.totals { width: 45%; margin-left: auto; }
footer { position: fixed; bottom: 0; left: 0; right: 0; text-align: center; font-weight: bold; }
"""


def inr(value: str) -> str:
    """Indian digit grouping for print; the manifest keeps plain numbers."""
    whole, _, paise = value.partition(".")
    head, tail = whole[:-3], whole[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return ",".join([*groups, tail]) + (f".{paise}" if paise else "")


def esc(value: Any) -> str:
    return html.escape(str(value))


def page(title: str, body: str) -> str:
    return (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{esc(title)}</title>\n<style>{CSS}</style>\n</head>\n<body>\n"
        f"{body}\n<footer>{esc(FOOTER)}</footer>\n</body>\n</html>\n"
    )


def _para(label: str, value: Any) -> str:
    return "" if value is None else f"<p><b>{esc(label)}:</b> {esc(value)}</p>"


def render_menu(bill: dict) -> str:
    rows = "".join(
        f'<tr><td>{esc(i["name"])}</td><td class="n">₹ {inr(i["price"])}</td></tr>'
        for i in bill["menu_items"]
    )
    body = (
        f"<h1>{esc(bill['title'])}</h1>\n<table><tr><th>Dish</th><th>Price</th></tr>{rows}</table>"
    )
    return page(bill["title"], body)


def render_bill(bill: dict) -> str:
    if bill["doc_type"] == "NOT_INVOICE":
        return render_menu(bill)
    f, lines = bill["fields"], bill["line_items"]
    heads = charged_heads(lines[0])
    credit = bill["doc_type"] == "CREDIT_NOTE"
    supplier = "".join(
        [
            f"<p><b>{esc(f['supplier_name'])}</b></p>",
            f"<p>{esc(f['supplier_address'])}</p>" if f["supplier_address"] else "",
            _para("GSTIN", f["supplier_gstin"]),
        ]
    )
    meta = "".join(
        [
            _para("Credit note no." if credit else "Invoice no.", f["invoice_number"]),
            _para("Date", date.fromisoformat(f["invoice_date"]).strftime("%d-%m-%Y")),
            _para("Original invoice no.", f.get("original_invoice_number")),
            _para(
                "Original invoice date",
                f.get("original_invoice_date")
                and date.fromisoformat(f["original_invoice_date"]).strftime("%d-%m-%Y"),
            ),
            _para("Place of supply", f["place_of_supply"]),
            _para("Reverse charge", {"Y": "Yes", "N": "No"}[f["reverse_charge"]]),
        ]
    )
    recipient = "".join(
        [
            "<p><b>Billed to</b></p>",
            f"<p>{esc(f['recipient_name'])}</p>",
            f"<p>{esc(f['recipient_address'])}</p>",
            _para("GSTIN", f["recipient_gstin"]),
        ]
    )
    columns = ["#", "Description", "HSN", "Qty", "Unit", "Rate (₹)", "Taxable value (₹)"]
    columns += [c for h in heads for c in (f"{h} %", f"{h} (₹)")]
    header = "".join(f"<th>{esc(c)}</th>" for c in columns)
    rows = []
    for number, ln in enumerate(lines, start=1):
        cells = [
            f"<td>{number}</td>",
            f"<td>{esc(ln['description'])}</td>",
            f"<td>{esc(ln['hsn_code'])}</td>",
            f'<td class="n">{esc(ln["quantity"])}</td>',
            f"<td>{esc(ln['unit'])}</td>",
            f'<td class="n">{inr(ln["unit_price"])}</td>',
            f'<td class="n">{inr(ln["taxable_value"])}</td>',
        ]
        for h in heads:
            cells.append(f'<td class="n">{esc(ln[f"{h.lower()}_rate"])}%</td>')
            cells.append(f'<td class="n">{inr(ln[f"{h.lower()}_amount"])}</td>')
        rows.append(f"<tr>{''.join(cells)}</tr>")
    totals = [("Taxable value", f["taxable_value"])]
    totals += [(f"{h} total", f[f"{h.lower()}_amount"]) for h in heads]
    if f["tax_amount"] is not None:
        totals.append(("Total tax", f["tax_amount"]))
    totals.append(("Total credit value" if credit else "Total value", f["total_value"]))
    total_rows = "".join(
        f'<tr><td>{esc(label)}</td><td class="n">₹ {inr(v)}</td></tr>' for label, v in totals
    )
    body = (
        f"<h1>{esc(bill['title'])}</h1>\n"
        f'<div class="parties"><div>{supplier}</div><div>{meta}</div></div>\n'
        f"<div>{recipient}</div>\n"
        f"<table><tr>{header}</tr>{''.join(rows)}</table>\n"
        f'<table class="totals">{total_rows}</table>\n'
        + (f"<p>{esc(bill['note'])}</p>\n" if bill["note"] else "")
        + f'<p style="margin-top:28px">For {esc(f["supplier_name"])} — authorised signatory</p>'
    )
    return page(f"{bill['title']} {f['invoice_number']}", body)


# ---------------------------------------------------------------------------- PDF (headless Edge)

EDGE_PATHS = (
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
)


def find_edge() -> str | None:
    return next((p for p in EDGE_PATHS if Path(p).exists()), None) or shutil.which("msedge")


def render_pdf(edge: str, source: Path, target: Path, profile: str) -> str | None:
    """Returns None on success, otherwise why it failed. A throwaway profile keeps this apart
    from any Edge window that is already open."""
    target.unlink(missing_ok=True)  # only our own derived render, so a stale one cannot pass
    command = [
        edge, "--headless", "--disable-gpu", "--no-pdf-header-footer",
        f"--user-data-dir={profile}", f"--print-to-pdf={target}", source.as_uri(),
    ]  # fmt: skip
    try:
        done = subprocess.run(command, capture_output=True, timeout=90, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"{type(exc).__name__}: {exc}"
    if done.returncode != 0 or not target.exists() or target.stat().st_size == 0:
        return f"Edge exited with {done.returncode} and wrote no PDF"
    return None


# ---------------------------------------------------------------------------- write


def generate(
    count: int, seed: int, out: Path, *, pdf: bool = True, profile: str = "d1"
) -> dict[str, Any]:
    packs = load_packs()
    bills = build_bills(count, seed, packs, profile)
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    edge = find_edge() if pdf else None
    problem = None if edge or not pdf else "Microsoft Edge was not found"

    entries = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as edge_profile:
        for bill in bills:
            source = out / f"{bill['id']}.html"
            source.write_text(render_bill(bill), encoding="utf-8", newline="\n")
            pdf_name = None
            if edge and not problem:
                target = out / f"{bill['id']}.pdf"
                problem = render_pdf(edge, source, target, edge_profile)
                pdf_name = None if problem else target.name
            entry = {k: v for k, v in bill.items() if not k.startswith("_")}
            entry["files"] = {
                "html": source.name,
                "html_sha256": sha256(source.read_bytes()).hexdigest(),
                "pdf": pdf_name,
            }
            entries.append(entry)

    manifest: dict[str, Any] = {
        "set": "D1",
        "synthetic": True,
        "use": "development only; not for evaluation (D2 is authored separately)",
        "generator": "app.scripts.gen_bills",
        "seed": seed,
        "count": count,
        "duplicate_basis": "each bill is checked against earlier bills in this list only",
    }
    if profile == "hosur":
        buyer = hosur_buyer(seed, packs)["gstin"]
        manifest |= {
            "set": "D1-HOSUR",
            "profile": "hosur",
            "use": "demo story and development only; not for evaluation (D2 is separate)",
            "buyer": {
                "name": HOSUR_BUYER_NAME,
                "state": TAMIL_NADU,
                "gstin": buyer,
                "filing": "regular, monthly (ASSUMED story)",
            },  # fmt: skip
            "storyline": f"bill {STORY_NUMBER} from {STORY_SUPPLIER}, Bengaluru: ₹9,000 IGST "
            "not yet in the buyer's GSTR-2B (research 00-summary.md)",
        }
    manifest["bills"] = entries
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    if problem:
        print(f"PDF rendering failed, HTML only from here: {problem}", file=sys.stderr)
    return manifest


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="gen-bills")
    ap.add_argument("count", type=int, nargs="?", default=None, help="default: one catalogue pass")
    ap.add_argument("seed", type=int, nargs="?", default=1)
    ap.add_argument("--profile", choices=sorted(PROFILES), default="d1")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--no-pdf", action="store_true", help="write HTML only")
    args = ap.parse_args(argv)
    catalogue, prefix, default_out = PROFILES[args.profile]
    count = len(catalogue) if args.count is None else args.count
    out = args.out or default_out
    if count < 1:
        ap.error("count must be at least 1")

    manifest = generate(count, args.seed, out, pdf=not args.no_pdf, profile=args.profile)
    names = {b["files"][k] for b in manifest["bills"] for k in ("html", "pdf")}
    stale = sorted(p.name for p in out.glob(f"{prefix}-*") if p.name not in names)
    pdfs = sum(1 for b in manifest["bills"] if b["files"]["pdf"])
    print(f"wrote {len(manifest['bills'])} HTML, {pdfs} PDF and manifest.json to {out}")
    for b in manifest["bills"]:
        print(f"  {b['id']}  {b['scenario']}")
    if stale:
        print(f"left over from an earlier run (not in the manifest): {', '.join(stale)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
