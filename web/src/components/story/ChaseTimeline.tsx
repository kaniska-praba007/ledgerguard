"use client";

import { useLocale, useTranslations } from "next-intl";
import type { ChaseCase } from "@/lib/story/types";
import { billById, messageStatus, supplierById, useStory } from "@/lib/story/repo";
import { calendarDate } from "@/lib/story/calendar";
import { formatStoryDate, rupees } from "@/lib/story/format";
import { CaseTimeline, type TimelineStep } from "./CaseTimeline";

/**
 * The chase from the reminder to the government's proof. Before the deadline it is four
 * steps; after a miss it shows the miss and the second round; closed, it is the history.
 */
export function ChaseTimeline({ chase, className, showTitle = true }: { chase: ChaseCase; className?: string; showTitle?: boolean }) {
  const t = useTranslations("story.timeline");
  const locale = useLocale();
  const { story, state } = useStory();
  const supplier = supplierById(story, chase.supplierId);
  const bill = billById(story, chase.billId);
  const d = (iso: string) => formatStoryDate(iso, locale, "day");
  const by = (iso: string) => t("by", { date: d(iso) });

  const first = messageStatus(state, chase.id, 1);
  const second = messageStatus(state, chase.id, 2);
  const firstCutoff = calendarDate(story, "supplier_cutoff");
  const firstList = calendarDate(story, "gov_list");
  const amount = rupees(chase.amountAtStake);

  const remind = (round: 1 | 2, done: boolean, on: string | undefined): TimelineStep => ({
    key: `remind-${round}`,
    actor: "you",
    label: round === 1 ? t("remind", { supplier: supplier.name }) : t("remind2"),
    when: on ? d(on) : undefined,
    state: done ? "done" : "waiting",
    current: !done,
  });
  const adds = (key: string, when: string, state: TimelineStep["state"], current = false): TimelineStep => ({
    key,
    actor: "supplier",
    label: t("supplierAdds", { supplier: supplier.name, billNo: bill.invoiceNumber }),
    when,
    state,
    current,
  });
  const list = (key: string, on: string, state: TimelineStep["state"]): TimelineStep => ({
    key,
    actor: "gov",
    label: t("govList"),
    when: d(on),
    state,
  });
  const credit = (done: boolean, on?: string): TimelineStep => ({
    key: "credit",
    actor: "money",
    label: t("credit", { amount }),
    when: on ? d(on) : undefined,
    state: done ? "done" : "waiting",
  });

  // After a miss, the first round folds into one line, so the screen shows what is still to come.
  const missedRound = (on: string): TimelineStep => ({
    key: "round-1",
    actor: "supplier",
    label: t("missed"),
    when: d(on),
    state: "failed",
  });

  let steps: TimelineStep[];
  if (chase.stage === "chase_now") {
    const sent = !!first.sent;
    steps = [
      remind(1, sent, first.sent?.on),
      adds("adds-1", by(chase.fixBy), "waiting", sent),
      list("list-1", chase.checkOn, "waiting"),
      credit(false),
    ];
  } else if (chase.stage === "missed") {
    const sent2 = !!second.sent;
    steps = [
      missedRound(story.asOf >= firstList ? firstList : firstCutoff),
      remind(2, sent2, second.sent?.on),
      adds("adds-2", by(chase.fixBy), "waiting", sent2),
      list("list-2", chase.checkOn, "waiting"),
      credit(false),
    ];
  } else {
    steps = [
      missedRound(firstCutoff),
      remind(2, true, chase.rechasedOn),
      adds("adds-2", d(chase.fixedOn!), "done"),
      list("list-2", chase.verifiedOn!, "done"),
      credit(true, chase.verifiedOn),
    ];
  }

  return <CaseTimeline steps={steps} title={showTitle ? t("title") : undefined} className={className} />;
}
