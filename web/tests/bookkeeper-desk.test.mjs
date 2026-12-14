import assert from "node:assert/strict";
import test from "node:test";

import { reconBillKind } from "../src/lib/story/ca-display.ts";
import { deriveBookkeeperDeskSummary } from "../src/lib/story/bookkeeper-desk.ts";

function makeMinimalStory(overrides = {}) {
  return {
    asOf: "2026-12-14",
    dataWindow: { from: "2026-12-08", to: "2027-01-14" },
    calendar: { period: "2026-11", marks: [], source: "" },
    passportId: "sms-2026-11",
    latestCapture: { billId: "hosur-004", caseId: "rate-hosur-004" },
    business: {
      id: "sri-murugan",
      sample: true,
      name: "Sri Murugan Stores",
      town: "Hosur",
      state: "Tamil Nadu",
      stateCode: "33",
      gstin: "33EXNLE3604R2ZA",
      scheme: "regular",
      filing: "monthly",
    },
    people: [],
    suppliers: [],
    bills: [
      { id: "hosur-013", invoiceNumber: "0457", invoiceDate: "2026-11-03", supplierId: "nandi-paint", placeOfSupply: "33", taxable: "50000.00", cgst: "0.00", sgst: "0.00", igst: "9000.00", tax: "9000.00", total: "59000.00", lines: [], imageUrl: "", sha256: "", badge: "SAMPLE", source: "hosur-013" },
      { id: "hosur-004", invoiceNumber: "A-045", invoiceDate: "2026-11-06", supplierId: "kaveri-agencies", placeOfSupply: "33", taxable: "27703.50", cgst: "0.00", sgst: "0.00", igst: "7756.98", tax: "7756.98", total: "35460.48", lines: [], imageUrl: "", sha256: "", badge: "SAMPLE", source: "hosur-004" },
      { id: "hosur-007", invoiceNumber: "A-117", invoiceDate: "2026-11-12", supplierId: "kaveri-agencies", placeOfSupply: "33", taxable: "30421.50", cgst: "0.00", sgst: "0.00", igst: "5475.87", tax: "5475.87", total: "35897.37", lines: [], imageUrl: "", sha256: "", badge: "SAMPLE", source: "hosur-007" },
    ],
    month: {
      period: "2026-11",
      basis: "final_2b",
      taxCollected: "90600.00",
      creditConfirmed: "59000.00",
      stuck: "9000.00",
      stuckCaseIds: ["case-0457"],
      toPay: "31600.00",
      fixBy: "2026-12-11",
      payBy: "2026-12-20",
      source: "",
    },
    cases: [
      { id: "case-0457", kind: "supplier_chase", billId: "hosur-013", supplierId: "nandi-paint", amountAtStake: "9000.00", stage: "missed", fixBy: "2027-01-11", checkOn: "2027-01-14", lastClaimDate: "2027-11-30", events: [], caNotes: [] },
      { id: "ims-tiles", kind: "unknown_record", supplierLabel: "Tile seller", supplierGstinMasked: "33XXX", supplierTown: "Hosur", description: "Tiles", taxable: "40000.00", tax: "7200.00", seenIn: "IMS", seenOn: "2026-12-10", deemedAcceptOn: "2026-12-14", recommended: "reject", status: "owner_decided", decision: "reject", decided: { by: "ramesh", on: "2026-12-10", time: "10:00" }, source: "" },
      { id: "rate-hosur-004", kind: "rate_mismatch", billId: "hosur-004", hsn: "2523", printedRate: "28", ruleRate: "18", printedTax: "7756.98", ruleTax: "4986.63", rulePack: { id: "tax", version: 3, status: "UNVERIFIED", effectiveFrom: "2025-09-22", citation: "" }, status: "held", caNotes: [], source: "" },
    ],
    caFlags: [{ id: "p5-own-shop-tiles", title: "Tiles", detail: "", amount: "3600.00", ruleRef: "", options: [], source: "" }],
    uploads: [
      { id: "u1", kind: "BILLS", period: "2026-11", at: "2026-11-30" },
      { id: "u2", kind: "IMS_2A_VIEW", period: "2026-11", at: "2026-12-08" },
      { id: "u3", kind: "GSTR_2B", period: "2026-11", at: "2026-12-14" },
      { id: "u4", kind: "GSTR_2B", period: "2026-12", at: "2027-01-14" },
      { id: "u5", kind: "BANK_STATEMENT", roadmap: true },
    ],
    close: null,
    ...overrides,
  };
}

test("deriveBookkeeperDeskSummary surfaces needs-you pose, IMS portal task, and A-117 GSTIN hold", () => {
  const story = makeMinimalStory();
  const gstinHeldBill = story.bills.find(
    (b) => reconBillKind(b, { chaseBillId: "hosur-013", rateBillId: "hosur-004", proposals: [] }) === "gstin_held"
  );
  const summary = deriveBookkeeperDeskSummary(story, { gstinHeldBill });
  assert.equal(summary.uploadedStatements, 3);
  assert.equal(summary.expectedStatements, 4);
  assert.equal(summary.billsCount, 3);
  assert.equal(summary.heldCount, 3);
  assert.equal(summary.needsBookkeeperCount, 2);
  assert.equal(summary.imsNeedsPortal, true);
  assert.equal(summary.gstinHeldBill?.invoiceNumber, "A-117");
  assert.equal(summary.pose, "needs-you");
});

test("deriveBookkeeperDeskSummary dims to head on killSwitch and switches to watch/verified cleanly", () => {
  const paused = deriveBookkeeperDeskSummary(makeMinimalStory(), { killSwitch: true });
  assert.equal(paused.pose, "head");

  const donePortalStory = makeMinimalStory({
    bills: [],
    cases: [
      { id: "case-0457", kind: "supplier_chase", billId: "hosur-013", supplierId: "nandi-paint", amountAtStake: "9000.00", stage: "missed", fixBy: "2027-01-11", checkOn: "2027-01-14", lastClaimDate: "2027-11-30", events: [], caNotes: [] },
      { id: "ims-tiles", kind: "unknown_record", supplierLabel: "Tile seller", supplierGstinMasked: "33XXX", supplierTown: "Hosur", description: "Tiles", taxable: "40000.00", tax: "7200.00", seenIn: "IMS", seenOn: "2026-12-10", deemedAcceptOn: "2026-12-14", recommended: "reject", status: "owner_decided", decision: "reject", decided: { by: "ramesh", on: "2026-12-10", time: "10:00" }, portalDone: { by: "lakshmi", on: "2026-12-11", time: "09:00" }, source: "" },
    ],
    caFlags: [],
  });
  const watchSummary = deriveBookkeeperDeskSummary(donePortalStory);
  assert.equal(watchSummary.needsBookkeeperCount, 0);
  assert.equal(watchSummary.pose, "watch");

  const allSettledStory = makeMinimalStory({
    bills: [],
    cases: [
      { id: "case-0457", kind: "supplier_chase", billId: "hosur-013", supplierId: "nandi-paint", amountAtStake: "9000.00", stage: "closed", fixBy: "2027-01-11", checkOn: "2027-01-14", lastClaimDate: "2027-11-30", events: [], caNotes: [] },
    ],
    caFlags: [],
  });
  assert.equal(deriveBookkeeperDeskSummary(allSettledStory).pose, "verified");
});
