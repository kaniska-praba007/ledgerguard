"use client";

import { useLocale, useTranslations } from "next-intl";
import { CoinIcon, GovListIcon, KaavalIcon, ShopIcon, SupplierIcon, TeamIcon } from "@/components/icons/vocab";
import type { FeedItem, LearnedRule, Proposal, StorySnapshot } from "@/lib/story/types";
import { caseById, personById, personByRole } from "@/lib/story/repo";
import { formatStoryDate, pct, rupees } from "@/lib/story/format";

export type FeedIconKey = "shop" | "team" | "coin" | "gov" | "supplier" | "kaaval";

/** Icons for the feed, looked up by key so no component is made during render. */
export const FEED_ICONS: Record<FeedIconKey, React.ComponentType<{ className?: string }>> = {
  shop: ShopIcon,
  team: TeamIcon,
  coin: CoinIcon,
  gov: GovListIcon,
  supplier: SupplierIcon,
  kaaval: KaavalIcon,
};

/**
 * The owner's words for the agent layer. Plan, feed and proposals carry English summaries for
 * the CA's log; the screen never shows those. It builds each line from the item's kind and the
 * records it points at, in the reader's language (no screen falls back to English mid-flow).
 */
export function useAgentText(story: StorySnapshot) {
  const t = useTranslations("story.agent");
  const locale = useLocale();
  const name = (id: string | undefined) => personById(story, id)?.name ?? "";
  const caName = personByRole(story, "ca")?.name ?? "";
  const day = (iso: string) => formatStoryDate(iso, locale, "day");

  const bill = (id: string | undefined) => (id ? story.bills.find((b) => b.id === id) : undefined);
  const supplierName = (id: string | undefined) =>
    id ? (story.suppliers.find((s) => s.id === id)?.name ?? "") : "";
  const billSupplier = (id: string | undefined) => {
    const b = bill(id);
    return b ? supplierName(b.supplierId) : "";
  };
  const caseBill = (caseId: string | undefined) => {
    const c = caseId ? caseById(story, caseId) : undefined;
    return c && "billId" in c ? bill(c.billId) : undefined;
  };

  function ruleTitle(rule: LearnedRule | undefined): string {
    if (!rule) return "";
    if (rule.effect === "route_to_ca") return t("rules.toCa", { name: caName });
    const supplierId = rule.scope.startsWith("supplier:") ? rule.scope.slice("supplier:".length) : "";
    const sName = supplierName(supplierId);
    if (rule.effect === "normalise_invoice_no") return t("rules.numbering", { supplier: sName });
    return t("rules.correctedBill", { supplier: sName });
  }
  const ruleOf = (id: string | undefined) => story.learnedRules?.find((r) => r.id === id);

  function feedLine(f: FeedItem): string {
    const b = caseBill(f.caseId) ?? bill(f.params?.billId) ?? bill(f.evidenceRefs[0]);
    const billNo = b?.invoiceNumber ?? "";
    const supplier = (b ? supplierName(b.supplierId) : "") || supplierName(f.params?.supplierId);
    const c = f.caseId ? caseById(story, f.caseId) : undefined;
    switch (f.kind) {
      case "returns_matched":
        return t("lines.returnsMatched");
      case "mismatch_found":
        if (c?.kind === "supplier_chase") return t("lines.missing", { billNo, supplier });
        if (c?.kind === "unknown_record") return t("lines.unknown");
        if (c?.kind === "rate_mismatch") {
          return t("lines.rate", { supplier, billNo, printed: pct(c.printedRate), rule: pct(c.ruleRate) });
        }
        if (f.id.includes("candidate-")) return t("lines.candidate", { supplier, billNo });
        return t("lines.gstin", { supplier, billNo });
      case "message_drafted":
        if (f.id.includes("canote-")) return t("lines.caNote", { billNo, name: caName });
        if (f.id.includes("gstin-") || f.id.includes("rate-")) return t("lines.draftedCorrected", { supplier, billNo });
        return f.params?.round === 2 || f.evidenceRefs.includes("round-2")
          ? t("lines.drafted2", { supplier })
          : t("lines.drafted", { supplier });
      case "bill_read":
        return t("lines.billRead", { supplier, billNo });
      case "figures_updated": {
        const amt = f.params?.amount ?? (c && c.kind === "supplier_chase" ? c.amountAtStake : "0.00");
        if (f.evidenceRefs[0] === "carried" || f.id.includes("carried-")) {
          return t("lines.carried", { supplier, amount: rupees(amt) });
        }
        if (f.id.includes("missed-")) {
          return t("lines.missedCutoff", { supplier, amount: rupees(amt) });
        }
        if (f.id.includes("summary-") && f.params?.amount && f.params?.date) {
          return t("lines.depositReady", { amount: rupees(f.params.amount), date: day(f.params.date) });
        }
        return t("lines.final");
      }
      case "case_verified": {
        const amt = f.params?.amount ?? (c && c.kind === "supplier_chase" ? c.amountAtStake : "0.00");
        return t("lines.verified", { amount: rupees(amt) });
      }
      case "rule_learned":
        return t("lines.learned", { rule: ruleTitle(ruleOf(f.ruleId)) });
      case "rule_applied": {
        const appliedBillNo = bill(f.params?.billId ?? f.evidenceRefs[0])?.invoiceNumber ?? billNo;
        const rule = ruleOf(f.ruleId);
        if (rule?.effect === "normalise_invoice_no" || f.id.includes("ruleapplied-")) {
          return t("lines.appliedMatch", { billNo: appliedBillNo });
        }
        return t("lines.applied", { billNo: appliedBillNo, name: caName });
      }
      case "reminder":
        return t("lines.uploadReminder");
      case "person_acted": {
        const who = name(f.actor.id);
        const [what, a, b2] = f.evidenceRefs;
        if (what === "message_opened") return t("lines.opened", { name: who, supplier });
        if (what === "message_sent") return t("lines.sent", { name: who, supplier });
        if (what === "proposal_approved") return t("lines.approved", { name: who });
        if (what === "proposal_skipped") return t("lines.skipped", { name: who });
        if (what === "call_chosen") return t("lines.called", { name: who, supplier });
        if (what === "unknown_decided") {
          const choice = a === "reject" || a === "mine" || a === "pending" ? a : "pending";
          return t("lines.answered", { name: who, answer: t(`choice.${choice}`) });
        }
        if (what === "unknown_decision_undone") return t("lines.unknownUndone", { name: who });
        if (what === "portal_action_recorded") return t("lines.portal", { name: who });
        if (what === "capture_confirmed") return t("lines.captureSaved", { name: who, billNo });
        if (what === "capture_corrected") {
          if (b2 === "for_sale" || b2 === "shop_floor") {
            return t("lines.useAnswer", {
              name: who,
              billNo: bill(a)?.invoiceNumber ?? billNo,
              answer: t(`use.${b2}`),
            });
          }
          if (a === "for_sale" || a === "shop_floor") {
            return t("lines.useAnswer", { name: who, billNo, answer: t(`use.${a}`) });
          }
          if (a === "same" || a === "different" || b2 === "same" || b2 === "different") {
            const matchVal = a === "same" || b2 === "same" ? "matchYes" : "matchNo";
            return t("lines.matchAnswer", { name: who, answer: t(`proposal.${matchVal}`) });
          }
          return t("lines.corrected", { name: who });
        }
        if (what === "rule_accepted") return t("lines.ruleAccepted", { name: who });
        if (what === "rule_declined") return t("lines.ruleDeclined", { name: who });
        if (what === "rule_ca_approved") return t("lines.ruleCaApproved", { name: who });
        if (what === "ca_decided") return t("lines.caDecided", { name: who });
        if (what === "case_closed") return t("lines.caseClosed", { name: who });
        if (what === "signed_off") return t("lines.signedOff", { name: who });
        if (what === "deposit_confirmed") return t("lines.depositConfirmed", { name: who });
        return t("lines.personActed", { name: who });
      }
    }
  }

  function feedIcon(f: FeedItem): FeedIconKey {
    if (f.actor.type === "person") return f.actor.id === story.people.find((p) => p.role === "owner")?.id ? "shop" : "team";
    const c = f.caseId ? caseById(story, f.caseId) : undefined;
    if (f.kind === "case_verified") return "coin";
    if (f.kind === "figures_updated" || c?.kind === "unknown_record") return "gov";
    if (f.kind === "message_drafted" || f.kind === "mismatch_found" || f.kind === "bill_read") return "supplier";
    return "kaaval";
  }

  function proposalTitle(p: Proposal): string {
    const b = caseBill(p.caseId) ?? bill(p.params?.billId ?? p.question?.billId);
    const supplier = b ? supplierName(b.supplierId) : supplierName(p.params?.supplierId);
    const billNo = b?.invoiceNumber ?? "";
    const linkedCase = p.caseId ? caseById(story, p.caseId) : undefined;
    switch (p.kind) {
      case "send_chase":
        if (linkedCase?.kind === "rate_mismatch" || p.caseId?.startsWith("gstin-") || (!p.caseId && p.params?.billId)) {
          return t("proposal.sendCorrected", { supplier, billNo });
        }
        return p.params?.round === 2 || p.decisionId.endsWith("-2")
          ? t("proposal.sendChase2", { supplier })
          : t("proposal.sendChase", { supplier, billNo });
      case "ims_action":
        return t("proposal.imsAction");
      case "remember_rule":
        return t("proposal.rememberRule", { rule: ruleTitle(ruleOf(p.ruleId)) });
      case "confirm_reading":
        return p.question?.field === "supplier_gstin"
          ? t("proposal.questionGstin", { billNo })
          : t("proposal.question", { billNo });
      case "confirm_match":
        return t("proposal.confirmMatch", { billNo });
      case "upload_needed":
        return t("proposal.uploadNeeded");
      case "close_case":
        return t("proposal.closeCase", { billNo });
    }
  }

  function proposalWhy(p: Proposal): string {
    const b = caseBill(p.caseId) ?? bill(p.params?.billId ?? p.question?.billId);
    const supplier = b ? supplierName(b.supplierId) : supplierName(p.params?.supplierId);
    if (p.kind === "send_chase") {
      const c = story.cases.find((x) => x.id === p.caseId);
      if (c?.kind === "rate_mismatch") {
        return t("proposal.whyRate", {
          printed: `${c.printedRate.replace(/\.0+$/, "")}%`,
          rule: `${c.ruleRate.replace(/\.0+$/, "")}%`,
        });
      }
      return t("proposal.whyChase", { supplier });
    }
    if (p.kind === "ims_action") return t("proposal.whyIms");
    if (p.kind === "remember_rule") {
      const rule = ruleOf(p.ruleId);
      if (rule?.effect === "route_to_ca") return t("proposal.whyRule", { name: caName });
      if (rule?.effect === "normalise_invoice_no") return t("proposal.whyRuleMatch");
      return t("proposal.whyRuleDraft");
    }
    if (p.kind === "confirm_reading") {
      return p.question?.field === "supplier_gstin" ? t("proposal.whyGstin") : t("proposal.whyQuestion");
    }
    if (p.kind === "confirm_match") return t("proposal.whyMatch");
    if (p.kind === "upload_needed") return t("proposal.whyUpload");
    if (p.kind === "close_case") return t("proposal.whyClose");
    return "";
  }

  /** A record a step read, named for the owner. */
  function evidenceLabel(ref: string): string {
    const b = bill(ref);
    if (b) return t("decision.bill", { billNo: b.invoiceNumber, supplier: billSupplier(ref) });
    const u = story.uploads.find((x) => x.id === ref);
    if (u?.fileName) return u.fileName;
    const cb = caseBill(ref);
    if (cb) return t("decision.bill", { billNo: cb.invoiceNumber, supplier: billSupplier(cb.id) });
    const r = ruleOf(ref);
    if (r) return ruleTitle(r);
    if (caseById(story, ref)?.kind === "unknown_record") return t("lines.unknown");
    return ref;
  }

  return { t, name, day, ruleTitle, feedLine, feedIcon, proposalTitle, proposalWhy, evidenceLabel };
}
