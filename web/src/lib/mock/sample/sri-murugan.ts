/**
 * The sample business: Ramesh, Sri Murugan Stores & Hardwares, Hosur, November 2026.
 * One business, as data. Screens never import this file: they read it through the
 * repository (src/lib/story/repo.ts), so another business, or the API, can replace it.
 *
 * SYNTHETIC. Every figure is copied from a source, never computed here:
 * - Bills: data/synthetic/d1-hosur/manifest.json (hosur-013 = bill 0457, hosur-004 = cement at 28%).
 * - Four numbers and ₹22,600: docs/research/02-how-gst-money-moves.md §9.3–9.4 (R2).
 * - Unknown IMS record: docs/research/08-product-definition.md §5.1 step 7 (R8).
 * - Own-shop tiles (P5): R2 §9.2.
 * - 11 minutes: R8 §5.1 step 13, an illustrative story figure, not a measurement.
 */
import type {
  Bill,
  Business,
  CaFlag,
  MonthCalendar,
  MonthClose,
  MonthFigures,
  Person,
  RateCase,
  Supplier,
  UnknownRecordCase,
  UploadRecord,
} from "@/lib/story/types";

const MANIFEST = "data/synthetic/d1-hosur/manifest.json";
const R2_WORKED = "R2 §9 worked example (docs/research/02-how-gst-money-moves.md)";

export const BUSINESS: Business = {
  id: "sri-murugan",
  sample: true,
  name: "Sri Murugan Stores & Hardwares",
  town: "Hosur",
  state: "Tamil Nadu",
  stateCode: "33",
  gstin: "33EXNLE3604R2ZA",
  scheme: "regular",
  filing: "monthly",
};

export const PEOPLE: Person[] = [
  { id: "ramesh", name: "Ramesh", role: "owner", lang: "ta" },
  { id: "karthik", name: "Karthik", role: "family", lang: "ta" },
  { id: "lakshmi", name: "Lakshmi", role: "bookkeeper", lang: "ta" },
  { id: "prakash", name: "Prakash", role: "ca", lang: "en" },
];

export const SUPPLIERS: Supplier[] = [
  {
    id: "nandi-paint",
    name: "Nandi Paint Distributors",
    city: "Bengaluru",
    state: "Karnataka",
    gstin: "29LSKCW3901K3ZJ",
    lang: "kn",
    waNumber: null,
  },
  {
    id: "kaveri-agencies",
    name: "Kaveri Agencies",
    city: "Bengaluru",
    state: "Karnataka",
    gstin: "29GODOE6094V6ZP",
    lang: "kn",
    waNumber: null,
  },
];

/** hosur-013: bill 0457, the storyline bill. Strings copied from the manifest. */
export const BILL_0457: Bill = {
  id: "hosur-013",
  invoiceNumber: "0457",
  invoiceDate: "2026-11-03",
  supplierId: "nandi-paint",
  placeOfSupply: "Tamil Nadu (33)",
  taxable: "50000.00",
  cgst: "0.00",
  sgst: "0.00",
  igst: "9000.00",
  tax: "9000.00",
  total: "59000.00",
  lines: [
    {
      hsn: "3209",
      description: "Emulsion paint 20 L",
      quantity: "10",
      unit: "CAN",
      unitPrice: "5000.00",
      taxable: "50000.00",
      cgst: "0.00",
      sgst: "0.00",
      igst: "9000.00",
      cgstRate: "0.00",
      sgstRate: "0.00",
      igstRate: "18",
    },
  ],
  imageUrl: "/sample-bills/hosur-013.html",
  sha256: "27d65981f6db0c983c218e0f1b31458cf966184f5971a9b47a0063315629d1e4",
  badge: "SAMPLE",
  source: `${MANIFEST} · hosur-013`,
};

/** hosur-004: cement charged IGST 28%, the rate before 22 Sep 2025 (NS-26). */
export const BILL_CEMENT: Bill = {
  id: "hosur-004",
  invoiceNumber: "A-045",
  invoiceDate: "2026-11-06",
  supplierId: "kaveri-agencies",
  placeOfSupply: "Tamil Nadu (33)",
  taxable: "27703.50",
  cgst: "0.00",
  sgst: "0.00",
  igst: "7756.98",
  tax: "7756.98",
  total: "35460.48",
  lines: [
    {
      hsn: "2523",
      description: "Cement 50 kg bag",
      quantity: "69",
      unit: "BAG",
      unitPrice: "401.50",
      taxable: "27703.50",
      cgst: "0.00",
      sgst: "0.00",
      igst: "7756.98",
      cgstRate: "0.00",
      sgstRate: "0.00",
      igstRate: "28",
    },
  ],
  imageUrl: "/sample-bills/hosur-004.html",
  sha256: "4245ee9043b9414bcffd6cdcdcdb0f5fd654ca1db48d9d5ab18c5bc12282e719",
  badge: "SAMPLE",
  source: `${MANIFEST} · hosur-004`,
};

/**
 * hosur-007: Kaveri Agencies, floor tiles and PVC pipe (NS-10: the supplier GSTIN fails its check
 * character). In P3 it carries the low-confidence question (shop floor or for sale?) and the
 * learned tiles rule. Figures as in the manifest.
 */
export const BILL_TILES_A117: Bill = {
  id: "hosur-007",
  invoiceNumber: "A-117",
  invoiceDate: "2026-11-12",
  supplierId: "kaveri-agencies",
  placeOfSupply: "Tamil Nadu (33)",
  taxable: "30421.50",
  cgst: "0.00",
  sgst: "0.00",
  igst: "5475.87",
  tax: "5475.87",
  total: "35897.37",
  lines: [
    {
      hsn: "6907",
      description: "Ceramic floor tile 600x600, box",
      quantity: "21",
      unit: "BOX",
      unitPrice: "821.50",
      taxable: "17251.50",
      cgst: "0.00",
      sgst: "0.00",
      igst: "3105.27",
      cgstRate: "0.00",
      sgstRate: "0.00",
      igstRate: "18",
    },
    {
      hsn: "3917",
      description: "PVC pipe 25 mm, 3 m",
      quantity: "30",
      unit: "NOS",
      unitPrice: "439.00",
      taxable: "13170.00",
      cgst: "0.00",
      sgst: "0.00",
      igst: "2370.60",
      cgstRate: "0.00",
      sgstRate: "0.00",
      igstRate: "18",
    },
  ],
  imageUrl: "/sample-bills/hosur-007.html",
  sha256: "509694e46c8d9d749eb09f7663af6077f2f94890add8b1662224bfd46a5d2db5",
  badge: "SAMPLE",
  source: `${MANIFEST} · hosur-007 (expected rule GSTIN_CHECKSUM: FAIL)`,
};

export const RATE_CASE: Omit<RateCase, "caNotes"> = {
  id: "rate-hosur-004",
  kind: "rate_mismatch",
  billId: "hosur-004",
  hsn: "2523",
  printedRate: "28",
  ruleRate: "18",
  printedTax: "7756.98",
  // 27,703.50 × 18%. Display fixture until the TAX_RATE rule result carries the expected amount.
  ruleTax: "4986.63",
  rulePack: {
    id: "gst.tax_rates_demo",
    version: 3,
    status: "UNVERIFIED",
    effectiveFrom: "2025-09-22",
    citation:
      "Notification No. 9/2025-Integrated Tax (Rate), Schedule II S. No. 9, in force 22 Sep 2025",
  },
  status: "held",
  source: `${MANIFEST} · hosur-004 (expected rule TAX_RATE: FAIL)`,
};

/** The owner's month. All six figures from R2 §9.3–9.4; arithmetic verified there. */
export const MONTH_NOV: Omit<MonthFigures, "basis"> = {
  stuckCaseIds: ["case-0457"],
  period: "2026-11",
  taxCollected: "90600.00",
  creditConfirmed: "59000.00",
  stuck: "9000.00",
  toPay: "31600.00",
  toPayIfFixed: "22600.00",
  creditIfFixed: "68000.00",
  fixBy: "2026-12-11",
  payBy: "2026-12-20",
  source: R2_WORKED,
};

/** November figures once the CA keeps the shop-floor tiles credit (story oracle, 14 Dec). */
export const MONTH_NOV_TILES_KEPT = {
  creditConfirmed: "62600.00",
  toPay: "28000.00",
  toPayIfFixed: "19000.00",
  creditIfFixed: "71600.00",
} as const;

/** Chase case dates for bill 0457 (R8 §5.1 steps 4–15). */
export const CHASE_DATES = {
  flaggedOn: "2026-12-08",
  chaseOn: "2026-12-09",
  cutoff: "2026-12-11",
  firstCheckOn: "2026-12-14",
  nextCutoff: "2027-01-11",
  nextCheckOn: "2027-01-14",
  rechaseOn: "2027-01-09",
  fixedOn: "2027-01-12",
  verifiedOn: "2027-01-14",
  lastClaimDate: "2027-11-30",
  /** December GSTR-3B due date, where the returned credit is claimed (R2 §9.4 what-if B). */
  claimReturnDue: "2027-01-20",
} as const;

export const UNKNOWN_RECORD: Omit<UnknownRecordCase, "status" | "decision"> = {
  id: "ims-tiles",
  kind: "unknown_record",
  supplierLabel: "Tile seller, Hosur",
  supplierGstinMasked: "33•••••••••••••",
  supplierTown: "Hosur",
  description: "Ceramic tiles",
  taxable: "40000.00",
  tax: "7200.00",
  // The tile seller filed on 10 Dec, so the record first shows in the IMS view refreshed that day.
  seenIn: "IMS, November (view refreshed 10 Dec)",
  seenOn: "2026-12-10",
  deemedAcceptOn: "2026-12-14",
  recommended: "reject",
  source: "R8 §5.1 step 7 (sample record)",
};

/** Shown to the owner from this date (signature moment 2). */
export const UNKNOWN_RECORD_SHOWN_FROM = "2026-12-10";
/** Sample story: the bookkeeper rejects the record on the GST portal (IMS) the next day. */
export const UNKNOWN_RECORD_PORTAL_ON = "2026-12-11";

export const CA_FLAGS: CaFlag[] = [
  {
    id: "p5-own-shop-tiles",
    title: "Tiles laid in own shop floor (P5)",
    detail:
      "Tile dealer, Hosur (TN). Taxable ₹20,000 at 18%: CGST ₹1,800 + SGST ₹1,800. Accepted in IMS, auto-populated in 3B Table 4A(5). Possible s.17(5)(d) if capitalised.",
    amount: "3600.00",
    ruleRef: "s.17(5)(d) CGST Act; Circular 170/02/2022-GST",
    options: [
      { id: "blocked", label: "Blocked: reverse in Table 4B(1)" },
      { id: "temporary", label: "Not decided yet: temporary reversal in 4B(2), reclaim via 4D(1)" },
      { id: "not_blocked", label: "Not blocked: keep the credit" },
    ],
    source: `${R2_WORKED} §9.2, P5 (assumed accountant decision)`,
  },
];

export const UPLOADS: UploadRecord[] = [
  {
    id: "upload-bills-nov",
    kind: "BILLS",
    period: "2026-11",
    at: "2026-11-30",
    by: "karthik",
    badge: "SAMPLE",
    fileName: "D1-HOSUR (13 synthetic bills)",
    findings: [
      "13 synthetic bills in the D1-HOSUR set",
      "Bill A-045 (Kaveri Agencies): cement at 28%, rule says 18%. Held",
    ],
  },
  {
    id: "upload-ims-nov",
    kind: "IMS_2A_VIEW",
    period: "2026-11",
    at: "2026-12-08",
    by: "lakshmi",
    badge: "SAMPLE",
    fileName: "IMS-2A-view-2026-11.sample.json",
    findings: ["Bill 0457 (Nandi Paint Distributors, IGST ₹9,000) not yet in the supplier's return"],
  },
  {
    id: "upload-ims-nov-refresh",
    kind: "IMS_2A_VIEW",
    period: "2026-11",
    at: "2026-12-10",
    by: "lakshmi",
    badge: "SAMPLE",
    fileName: "IMS-2A-view-2026-11-refresh.sample.json",
    findings: ["1 record matches no bill: ceramic tiles, tax ₹7,200"],
  },
  {
    id: "upload-2b-nov",
    kind: "GSTR_2B",
    period: "2026-11",
    at: "2026-12-14",
    by: "lakshmi",
    badge: "SAMPLE",
    fileName: "GSTR-2B-2026-11.sample.json",
    findings: ["Credit confirmed ₹59,000", "Bill 0457 absent: ₹9,000 carried to December"],
  },
  {
    id: "upload-2b-dec",
    kind: "GSTR_2B",
    period: "2026-12",
    at: "2027-01-14",
    by: "lakshmi",
    badge: "SAMPLE",
    fileName: "GSTR-2B-2026-12.sample.json",
    findings: ["Bill 0457 present: ₹9,000 confirmed"],
  },
  { id: "bank-statement", kind: "BANK_STATEMENT", roadmap: true },
];

export const MONTH_CLOSE: MonthClose = {
  closedOn: "2026-12-20",
  ownerMinutes: {
    value: 11,
    illustrative: true,
    source: "R8 §5.1 step 13: story figure, not measured. Replace with measured owner time.",
  },
  // R8 §5.1 step 11: the CA reviews 16–18 Dec. Shown as "as in the story" when nobody signed in the demo.
  caSignedOff: { on: "2026-12-18", by: "prakash" },
};

export const PASSPORT_ID = "sms-2026-11";

/** The dates this sample covers. Outside them the product shows the nearest end, labelled. */
export const DATA_WINDOW = { from: "2026-12-08", to: "2027-01-14" } as const;

/**
 * The month's fixed dates for the timeline strip, copied from the R2 calendar (§4, §10).
 * In production they come from the rule pack's timing windows, never from the UI.
 */
export const CALENDAR_NOV: MonthCalendar = {
  period: "2026-11",
  marks: [
    { date: "2026-12-08", kind: "kaaval_check" },
    { date: "2026-12-11", kind: "supplier_cutoff" },
    { date: "2026-12-14", kind: "gov_list" },
    { date: "2026-12-20", kind: "pay_by" },
    { date: "2027-01-14", kind: "next_gov_list" },
  ],
  source: "R2 §4 and §10 (docs/research/02-how-gst-money-moves.md); rule pack timing windows in production",
};

/** The bill waiting for the owner's read-back: hosur-004, cement at 28%. */
export const LATEST_CAPTURE = { billId: "hosur-004", caseId: "rate-hosur-004" } as const;

/** The supplier-chase case for bill 0457. */
export const CHASE_CASE_ID = "case-0457";

/**
 * "For your CA" notes behind the owner's "Why?" (decision 5, 10 Dec). English, with section
 * references, worded as a potential reconciliation issue, never as an eligibility conclusion.
 */
export const WHY_0457_CA_NOTES: string[] = [
  "Potential reconciliation issue: invoice 0457 (Nandi Paint Distributors, GSTIN 29LSKCW3901K3ZJ, 03-11-2026), IGST ₹9,000, not in the supplier's November GSTR-1 as seen in the IMS/2A view of 8 Dec.",
  "Condition in s.16(2)(aa) CGST Act and Rule 36(4): the invoice must be furnished by the supplier in GSTR-1/IFF and communicated in GSTR-2B.",
  "A November GSTR-1 filed after 11 Dec, or a GSTR-1A, reaches only the December GSTR-2B (14 Jan). R2 §4.",
  "Last date under s.16(4) for an FY 2026-27 invoice: 30 Nov 2027, or the annual return date if earlier.",
  "Cash effect (R2 §9.4 what-if A): ₹22,600 if included by 11 Dec; ₹31,600 otherwise.",
];

/** "For your CA" notes on the cement bill (hosur-004), English, from the manifest and rule pack. */
export const RATE_CASE_CA_NOTES: string[] = [
  "Potential reconciliation issue: invoice A-045 (Kaveri Agencies, GSTIN 29GODOE6094V6ZP, 06-11-2026), HSN 2523, IGST charged at 28%: ₹7,756.98 on ₹27,703.50.",
  "Rule pack gst.tax_rates_demo v3 (status UNVERIFIED): HSN 2523 at 18% IGST from 22 Sep 2025, Notification No. 9/2025-Integrated Tax (Rate), Schedule II S. No. 9.",
  "IGST at 18% on ₹27,703.50 = ₹4,986.63. Held out of the month until the supplier issues a revised invoice or credit note; the accountant decides the treatment.",
];
