"use client";

import { useLocale, useTranslations } from "next-intl";
import { CoinIcon, GovListIcon, KaavalIcon, ShopIcon, SupplierIcon, TeamIcon } from "@/components/icons/vocab";
import type { FeedItem, LearnedRule, Proposal, StorySnapshot } from "@/lib/story/types";
import { caseById, personById, personByRole, supplierById } from "@/lib/story/repo";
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

  const bill = (id: string | undefined) => story.bills.find((b) => b.id === id);
  const billSupplier = (id: string | undefined) => {
    const b = bill(id);
    return b ? supplierById(story, b.supplierId).name : "";
  };
  const caseBill = (caseId: string | undefined) => {
    const c = caseId ? caseById(story, caseId) : undefined;
    return c && "billId" in c ? bill(c.billId) : undefined;
  };

  function ruleTitle(rule: LearnedRule | undefined): string {
    if (!rule) return "";
    if (rule.effect === "route_to_ca") return t("rules.toCa", { name: caName });
    const supplierId = rule.scope.startsWith("supplier:") ? rule.scope.slice("supplier:".length) : "";
    return t("rules.correctedBill", { supplier: supplierId ? supplierById(story, supplierId).name : "" });
  }
  const ruleOf = (id: string | undefined) => story.learnedRules?.find((r) => r.id === id);

  function feedLine(f: FeedItem): string {
    const b = caseBill(f.caseId) ?? bill(f.evidenceRefs[0]);
    const billNo = b?.invoiceNumber ?? "";
    const supplier = b ? supplierById(story, b.supplierId).name : "";
    const c = f.caseId ? caseById(story, f.caseId) : undefined;
    switch (f.kind) {
      case "returns_matched":
        return t("lines.returnsMatched");
      case "mismatch_found":
        if (c?.kind === "supplier_chase") return t("lines.missing", { billNo, supplier });
        if (c?.kind === "unknown_record") return t("lines.unknown");
        if (c?.kind === "rate_mismatch") return t("lines.rate", { supplier, billNo, printed: pct(c.printedRate), rule: pct(c.ruleRate) });
        return t("lines.gstin", { supplier, billNo });
      case "message_drafted":
        return f.evidenceRefs.includes("round-2") ? t("lines.drafted2", { supplier }) : t("lines.drafted", { supplier });
      case "bill_read":
        return t("lines.billRead", { supplier, billNo });
      case "figures_updated":
        return f.evidenceRefs[0] === "carried"
          ? t("lines.carried", { supplier, amount: c && c.kind === "supplier_chase" ? rupees(c.amountAtStake) : "" })
          : t("lines.final");
      case "case_verified":
        return t("lines.verified", { amount: c && c.kind === "supplier_chase" ? rupees(c.amountAtStake) : "" });
      case "rule_learned":
        return t("lines.learned", { rule: ruleTitle(ruleOf(f.ruleId)) });
      case "rule_applied":
        return t("lines.applied", { billNo: bill(f.evidenceRefs[0])?.invoiceNumber ?? "", name: caName });
      case "reminder":
      case "person_acted": {
        const who = name(f.actor.id);
        const [what, a, b2] = f.evidenceRefs;
        if (what === "message_opened") return t("lines.opened", { name: who, supplier });
        if (what === "message_sent") return t("lines.sent", { name: who, supplier });
        if (what === "unknown_decided") return t("lines.answered", { name: who, answer: t(`choice.${a as "reject" | "mine" | "pending"}`) });
        if (what === "portal_action_recorded") return t("lines.portal", { name: who });
        if (what === "capture_confirmed") return t("lines.captureSaved", { name: who, billNo });
        if (what === "capture_corrected")
          return t("lines.useAnswer", { name: who, billNo: bill(a)?.invoiceNumber ?? "", answer: t(`use.${b2 as "for_sale" | "shop_floor"}`) });
        return who;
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
    const b = caseBill(p.caseId);
    const supplier = b ? supplierById(story, b.supplierId).name : "";
    switch (p.kind) {
      case "send_chase":
        return p.decisionId.endsWith("-2") ? t("proposal.sendChase2", { supplier }) : t("proposal.sendChase", { supplier, billNo: b?.invoiceNumber ?? "" });
      case "ims_action":
        return t("proposal.imsAction");
      case "remember_rule":
        return t("proposal.rememberRule", { rule: ruleTitle(ruleOf(p.ruleId)) });
      case "confirm_reading":
        return t("proposal.question", { billNo: bill(p.question?.billId)?.invoiceNumber ?? "" });
      case "confirm_match":
        return t("proposal.confirmMatch", { billNo: bill(p.question?.billId)?.invoiceNumber ?? "" });
      default:
        return p.why;
    }
  }

  function proposalWhy(p: Proposal): string {
    const b = caseBill(p.caseId);
    if (p.kind === "send_chase") return t("proposal.whyChase", { supplier: b ? supplierById(story, b.supplierId).name : "" });
    if (p.kind === "ims_action") return t("proposal.whyIms");
    if (p.kind === "remember_rule")
      return ruleOf(p.ruleId)?.effect === "route_to_ca" ? t("proposal.whyRule", { name: caName }) : t("proposal.whyRuleDraft");
    if (p.kind === "confirm_reading") return t("proposal.whyQuestion");
    if (p.kind === "confirm_match") return t("proposal.whyMatch");
    return p.why;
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
