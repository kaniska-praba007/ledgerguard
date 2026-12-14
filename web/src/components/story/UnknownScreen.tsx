"use client";

import { ViewTransition } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Camera } from "lucide-react";
import { GovListIcon, StatusIcon } from "@/components/icons/vocab";
import type { OwnerImsChoice } from "@/lib/story/types";
import { caseById, personByRole, useStory } from "@/lib/story/repo";
import { formatStoryDate, rupees } from "@/lib/story/format";
import { cn } from "cn";
import { AgentTraceTrigger } from "./AgentTraceSheet";
import { CaseNotFound } from "./CaseNotFound";
import { CaseTimeline, type TimelineStep } from "./CaseTimeline";
import { CountdownRing } from "./CountdownRing";
import { KaavalSays } from "./KaavalSays";
import { SampleMark } from "./SampleMark";
import { StoryButton, StoryLink } from "./StoryButton";

function daysBetween(from: string, to: string): number {
  return Math.round((Date.parse(`${to}T00:00:00Z`) - Date.parse(`${from}T00:00:00Z`)) / 86_400_000);
}

/**
 * O4: a record on the owner's GSTIN that matches no bill, caught before the 14th, when silence
 * would count as acceptance (signature moment 2). He answers; the bookkeeper acts on the portal.
 */
export function UnknownScreen({ caseId }: { caseId: string }) {
  const t = useTranslations("story.unknown");
  const tKhata = useTranslations("story.khata");
  const locale = useLocale();
  const { story, acting, act } = useStory();
  const found = caseById(story, caseId);
  const d = (iso: string, style: "weekday" | "day" = "day") => formatStoryDate(iso, locale, style);
  if (found?.kind !== "unknown_record") return <CaseNotFound />;
  const record = found;
  const bookkeeper = personByRole(story, "bookkeeper");
  const ca = personByRole(story, "ca");

  const choose = (choice: OwnerImsChoice) => void act({ type: "unknown_decided", caseId: record.id, choice });
  const awaiting = record.status === "awaiting_owner";
  const settled = !!record.portalDone && record.decision === "reject";
  const daysLeft = Math.max(0, daysBetween(story.asOf, record.deemedAcceptOn));

  const say = awaiting
    ? tKhata("say.unknown", { amount: rupees(record.tax) })
    : record.decision === "mine"
      ? t("say.mine")
      : record.decision === "pending"
        ? t("say.pending", { name: ca?.name ?? "" })
        : record.portalDone
          ? t("say.offList")
          : t("say.rejected", { name: bookkeeper?.name ?? "" });

  return (
    <div className="mx-auto max-w-2xl space-y-4 pt-3 @3xl/app:pt-6">
      <KaavalSays
        tone={awaiting || record.decision === "pending" ? "alert" : record.portalDone ? "good" : "calm"}
        pose={awaiting || record.decision === "pending" ? "watch" : record.portalDone ? "verified" : "audit"}
      >
        {say}
      </KaavalSays>

      {/* The record as it sits on the government's list: someone's bill, on his number. */}
      <ViewTransition name={`case-${record.id}`} share="morph" default="none">
        <article className={cn("mx-4 border-2 border-dashed bg-white px-4 py-3", settled ? "border-ink/20 text-ink-soft" : "border-amber/45 bg-amber-soft/15")}>
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="flex items-center gap-1.5 text-sm text-ink-soft">
                <GovListIcon className="size-4" />
                {t("onList")}
              </p>
              <h1 className="mt-1 text-xl font-semibold">{t("item")}</h1>
              <p className={cn("figures text-2xl", settled ? "line-through decoration-2" : "text-amber")}>{t("tax", { amount: rupees(record.tax) })}</p>
              <p className="mt-1 text-sm text-ink-soft">
                {t("seller", { town: record.supplierTown })} · <span className="tabular-nums">{record.supplierGstinMasked}</span>{" "}
                {story.business.sample && <SampleMark />}
              </p>
              <p className={cn("mt-2 flex items-center gap-1.5 font-medium", settled ? "text-ink-soft" : "text-amber")}>
                <StatusIcon state={settled ? "done" : "approval"} className="size-4" />
                {t("noBill")}
              </p>
            </div>
            {awaiting && <CountdownRing daysLeft={daysLeft} totalDays={daysBetween(record.seenOn, record.deemedAcceptOn)} label={t("answerBy", { days: daysLeft })} />}
          </div>
        </article>
      </ViewTransition>

      <div className="mx-4">
        <AgentTraceTrigger target={{ kind: "case", caseId: record.id }} />
      </div>

      {awaiting ? (
        <section data-tour="reject-ims" className="mx-4 space-y-2">
          <StoryButton disabled={acting} onClick={() => choose("reject")} className="min-h-14 w-full justify-between px-5 text-lg">
            {t("reject")}
            <span className="rounded-full bg-white/20 px-2 py-0.5 text-xs font-normal">{t("suggested")}</span>
          </StoryButton>
          <StoryButton variant="secondary" disabled={acting} onClick={() => choose("mine")} className="min-h-14 w-full text-lg">
            {t("mine")}
          </StoryButton>
          <StoryButton variant="quiet" disabled={acting} onClick={() => choose("pending")} className="w-full">
            {t("pending")}
          </StoryButton>
        </section>
      ) : (
        <>
          <div data-tour="reject-ims">
            <CaseTimeline steps={steps()} className="mx-4" />
          </div>
          {record.decision === "mine" && (
            <p className="mx-4">
              <StoryLink href={`/capture?want=${record.id}`} className="min-h-12 px-5">
                <Camera className="size-5" />
                {t("photoButton")}
              </StoryLink>
            </p>
          )}
          {record.decided && !record.decided.assumed && !record.portalDone && (
            <StoryButton variant="quiet" className="mx-2" disabled={acting} onClick={() => void act({ type: "unknown_decision_undone", caseId: record.id })}>
              {t("change")}
            </StoryButton>
          )}
        </>
      )}
    </div>
  );

  function steps(): TimelineStep[] {
    const said: TimelineStep = {
      key: "said",
      actor: "you",
      label: record.decision === "mine" ? t("steps.saidMine") : record.decision === "pending" ? t("steps.saidPending") : t("steps.saidReject"),
      when: record.decided ? `${d(record.decided.on)}${record.decided.time ? `, ${record.decided.time}` : ""}` : undefined,
      state: "done",
    };
    const portal = record.portalDone;
    if (record.decision === "mine") {
      return [said, { key: "photo", actor: "you", label: t("steps.photo"), state: "waiting", current: true }];
    }
    if (record.decision === "pending") {
      return [
        said,
        { key: "portal", actor: "team", label: t("steps.portalPending", { name: bookkeeper?.name ?? "" }), when: portal ? d(portal.on) : undefined, state: portal ? "done" : "waiting", current: !portal },
        { key: "ca", actor: "team", label: t("steps.caLooks", { name: ca?.name ?? "" }), state: "waiting" },
      ];
    }
    return [
      said,
      { key: "portal", actor: "team", label: t("steps.portalReject", { name: bookkeeper?.name ?? "" }), when: portal ? d(portal.on) : undefined, state: portal ? "done" : "waiting", current: !portal },
      { key: "off", actor: "gov", label: t("steps.offList"), when: portal ? d(portal.on) : undefined, state: portal ? "done" : "waiting" },
    ];
  }
}
