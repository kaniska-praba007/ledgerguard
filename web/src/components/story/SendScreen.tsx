"use client";

import { useEffect, useState, ViewTransition } from "react";
import { useLocale, useTranslations } from "next-intl";
import { CheckCircle2, ChevronDown, ExternalLink, Pencil } from "lucide-react";
import { Link } from "@/i18n/navigation";
import { LOCALE_NAMES } from "@/components/LanguageSwitcher";
import { SupplierIcon } from "@/components/icons/vocab";
import { useIsMock } from "@/components/session/SessionProvider";
import { fetchSupplierLink } from "@/lib/api/story";
import {
  messageIdFor,
  supplierMessage,
  supplierMessageText,
  whatsappLink,
  type ChaseRound,
} from "@/lib/mock/story/supplier-messages";
import { formatStoryDate, pct } from "@/lib/story/format";
import {
  billById,
  caseById,
  caseHref,
  findSendProposal,
  liveMessageStatus,
  personById,
  supplierOfCase,
  useStory,
} from "@/lib/story/repo";
import type { Lang } from "@/lib/story/types";
import { cn } from "cn";
import { AiWrittenBlock } from "./AiWrittenBlock";
import { CaseNotFound } from "./CaseNotFound";
import { KaavalConfirmSheet } from "./KaavalSheet";
import { KaavalSays } from "./KaavalSays";
import { SentCheck } from "./SentCheck";
import { Sheet } from "./Sheet";
import { StoryButton, stickyActionsClass, storyButtonClass } from "./StoryButton";

const MESSAGE_LANGS: Lang[] = ["kn", "ta", "hi", "en"];

/**
 * O3b: the WhatsApp hand-off.
 * - In mock mode: keeps the interactive language picker & local draft editor.
 * - In live mode: shows the approved `Proposal.draft` read-only in its own language with
 *   `AiWrittenBlock`, meaning line, supplier link, and three separate taps:
 *   Approve (`proposal_approved`) -> Open WhatsApp (`message_opened`) -> Sent? Yes (`message_sent`).
 */
export function SendScreen({ caseId, round, startEditing }: { caseId: string; round: ChaseRound; startEditing: boolean }) {
  const mockActive = useIsMock();
  if (mockActive) {
    return <MockSendScreen caseId={caseId} round={round} startEditing={startEditing} />;
  }
  return <LiveSendScreen caseId={caseId} round={round} />;
}

function LiveSendScreen({ caseId, round }: { caseId: string; round: ChaseRound }) {
  const t = useTranslations("story.send");
  const tCommon = useTranslations("story.common");
  const locale = useLocale();
  const { story, state, businessId, effectivePersonId, resetGeneration, acting, act, mockActive } = useStory();
  const [loadedSupplierPath, setLoadedSupplierPath] = useState<{ key: string; path: string } | null>(null);
  const [confirmOpen, setConfirmOpen] = useState(false);

  const found = caseById(story, caseId);
  const isGstinCase = !found && caseId.startsWith("gstin-");
  const proposal = findSendProposal(story, caseId, round);
  const billId =
    found && "billId" in found
      ? found.billId
      : proposal?.params?.billId ?? (isGstinCase ? caseId.slice("gstin-".length) : undefined);
  const bill = billId ? story.bills.find((b) => b.id === billId) : undefined;
  const supplier = found
    ? supplierOfCase(story, found)
    : bill
      ? story.suppliers.find((s) => s.id === bill.supplierId)
      : undefined;
  const draft = proposal?.draft;

  const supplierLinkKey = found && found.kind === "supplier_chase" ? `${businessId}|${resetGeneration}|${found.id}|${round}` : null;
  const supplierPath = supplierLinkKey && loadedSupplierPath?.key === supplierLinkKey ? loadedSupplierPath.path : null;

  useEffect(() => {
    if (!found || found.kind !== "supplier_chase" || !supplierLinkKey) return;
    let cancelled = false;
    fetchSupplierLink(found.id, effectivePersonId, round)
      .then((res) => {
        if (!cancelled) setLoadedSupplierPath({ key: supplierLinkKey, path: res.path });
      })
      .catch(() => {
        // Non-owner callers or unavailable links simply omit the link.
      });
    return () => {
      cancelled = true;
    };
  }, [found, effectivePersonId, round, supplierLinkKey]);

  if ((!found && !isGstinCase) || !supplier || !bill || found?.kind === "unknown_record" || !draft) {
    return <CaseNotFound />;
  }

  const { approved, opened } = liveMessageStatus(story, state, caseId, round, mockActive);
  const approvalStamp = approved ?? opened;
  const isApproved = !!approvalStamp || proposal?.status === "approved";
  const d = (iso: string) => formatStoryDate(iso, locale, "weekday");
  const dShort = (iso: string) => formatStoryDate(iso, locale, "day");

  const gloss =
    found?.kind === "rate_mismatch"
      ? t("glossRate", { billNo: bill.invoiceNumber, printed: pct(found.printedRate) })
      : isGstinCase
        ? t("glossGstin", { billNo: bill.invoiceNumber })
        : round === 1
          ? t("glossChase1", { billNo: bill.invoiceNumber, date: d(found!.fixBy) })
          : t("glossChase2", { billNo: bill.invoiceNumber, date: d(found!.fixBy) });

  const say = opened
    ? t("sayOpened")
    : found?.kind === "rate_mismatch" || isGstinCase
      ? t("sayRate", { supplier: supplier.name })
      : t("say");

  const fullSupplierUrl =
    supplierPath && typeof window !== "undefined" ? `${window.location.origin}${supplierPath}` : null;
  const baseText = draft.factLine ? `${draft.text}\n\n${draft.factLine}` : draft.text;
  const whatsappText =
    fullSupplierUrl && !baseText.includes(supplierPath!) ? `${baseText}\n\n${fullSupplierUrl}` : baseText;

  const approverName = approvalStamp ? personById(story, approvalStamp.by)?.name ?? approvalStamp.by : null;

  return (
    <div className="mx-auto max-w-2xl space-y-4 pt-3 @3xl/app:pt-6">
      <KaavalSays>{say}</KaavalSays>

      <ViewTransition name={`case-${caseId}`} share="morph" default="none">
        <section className="mx-4 overflow-hidden rounded-xl border border-ink/15 bg-white" aria-labelledby="send-to">
          <header className="flex items-center gap-3 border-b border-ink/10 px-4 py-3">
            <span className="flex size-10 shrink-0 items-center justify-center rounded-full bg-ink/5">
              <SupplierIcon />
            </span>
            <div className="min-w-0 flex-1">
              <h1 id="send-to" className="truncate font-semibold">
                <span className="font-normal text-ink-soft">{t("to")}: </span>
                {supplier.name}
              </h1>
              <p className="text-xs text-ink-soft">{t("pickInWhatsapp")}</p>
            </div>
            {round === 2 && <span className="text-xs font-medium text-brass">{t("secondTag")}</span>}
          </header>

          <div className="relative bg-[#ece5dd] px-3 pt-3 pb-4">
            <div className="mb-2 flex items-center justify-between gap-2">
              <span className="rounded-sm border border-dashed border-ink/40 bg-white/70 px-1 text-[0.7rem] text-ink-soft">
                {tCommon("simulated")}
              </span>
              <span className="inline-flex min-h-8 items-center rounded-full bg-white px-3 text-xs font-medium text-ink shadow-sm">
                {LOCALE_NAMES[draft.lang]}
                {draft.lang === supplier.lang && <span className="ml-1 text-ink-soft">· {t("theirs")}</span>}
              </span>
            </div>

            <div
              lang={draft.lang}
              className="relative ml-8 rounded-lg rounded-tr-none bg-[#d9fdd3] px-3 py-2 text-[0.97rem] leading-relaxed text-[#111b21] shadow-[0_1px_0.5px_rgb(0_0_0/0.13)] before:absolute before:top-0 before:-right-2 before:border-t-[10px] before:border-r-[10px] before:border-t-[#d9fdd3] before:border-r-transparent"
            >
              <p className="whitespace-pre-wrap">{draft.text}</p>
              {draft.factLine && (
                <p className="mt-2 border-t border-black/10 pt-2 text-sm text-black/60" lang="en">
                  {draft.factLine}
                </p>
              )}
              {fullSupplierUrl && !baseText.includes(supplierPath!) && (
                <p className="mt-1.5 text-xs break-all text-black/60" lang="en">
                  {fullSupplierUrl}
                </p>
              )}
            </div>
          </div>
        </section>
      </ViewTransition>

      {draft.aiWritten && (
        <div className="mx-4">
          <AiWrittenBlock aiWritten={draft.aiWritten} />
        </div>
      )}

      {/* What it says, in the owner's own language. */}
      <p className="mx-4 border-l-4 border-brass pl-3">
        <span className="text-sm text-ink-soft">{t("means")}: </span>
        {gloss}
      </p>

      {approvalStamp && approverName && (
        <p role="status" className="mx-4 flex items-center gap-2 text-sm font-medium text-settled">
          <CheckCircle2 className="size-4 shrink-0" aria-hidden="true" />
          <span>
            {t("approvedBy", {
              name: approverName,
              date: dShort(approvalStamp.on),
              time: approvalStamp.time || "—",
            })}
          </span>
        </p>
      )}

      <div className={cn("flex flex-wrap items-center gap-2 px-4 @3xl/app:flex", stickyActionsClass)}>
        {!isApproved && proposal ? (
          <StoryButton
            disabled={acting}
            className="min-h-12 px-5 text-base"
            onClick={() => setConfirmOpen(true)}
          >
            {t("approve")}
          </StoryButton>
        ) : (
          <a
            href={whatsappLink(whatsappText, supplier.waNumber)}
            target="_blank"
            rel="noopener noreferrer"
            onClick={(e) => {
              if (acting) {
                e.preventDefault();
                return;
              }
              void act({ type: "message_opened", caseId, round, lang: draft.lang });
            }}
            className={storyButtonClass("primary", "min-h-12 px-5 text-base whitespace-nowrap")}
          >
            <ExternalLink className="size-4" aria-hidden="true" />
            {t("open")}
          </a>
        )}
      </div>

      <div className="mx-4">
        <SentCheck caseId={caseId} round={round} />
      </div>

      <p className="mx-4">
        <Link href={found ? caseHref.open(found.id) : "/needs"} className="text-sm text-ink-soft underline decoration-ink/30 underline-offset-4">
          {tCommon("back")}
        </Link>
      </p>

      {proposal && (
        <KaavalConfirmSheet
          open={confirmOpen}
          onClose={() => setConfirmOpen(false)}
          busy={acting}
          title={t("confirmTitle")}
          description={
            isGstinCase
              ? t("confirmCorrected", { supplier: supplier.name })
              : t("confirmWhatsapp", { supplier: supplier.name })
          }
          confirmLabel={t("confirmAction")}
          cancelLabel={tCommon("close")}
          pose="watch"
          onConfirm={async () => {
            const ok = await act({ type: "proposal_approved", proposalId: proposal.id });
            if (ok) setConfirmOpen(false);
          }}
        />
      )}
    </div>
  );
}

function MockSendScreen({ caseId, round, startEditing }: { caseId: string; round: ChaseRound; startEditing: boolean }) {
  const t = useTranslations("story.send");
  const tCommon = useTranslations("story.common");
  const locale = useLocale();
  const { story, state, act, mockActive } = useStory();
  const found = caseById(story, caseId);
  const supplier = found ? supplierOfCase(story, found) : undefined;
  const [lang, setLang] = useState<Lang>(supplier?.lang ?? "en");
  const [langOpen, setLangOpen] = useState(false);
  const [editing, setEditing] = useState(startEditing);
  const [edited, setEdited] = useState<string | null>(null);
  const messageId = found ? messageIdFor(found, round) : null;
  if (!found || !supplier || !messageId || found.kind === "unknown_record") return <CaseNotFound />;

  const bill = billById(story, found.billId);
  const template = supplierMessage(messageId, lang);
  const text = edited ?? supplierMessageText(messageId, lang);
  const { opened } = liveMessageStatus(story, state, found.id, round, mockActive);
  const d = (iso: string) => formatStoryDate(iso, locale, "weekday");

  const gloss =
    found.kind === "rate_mismatch"
      ? t("glossRate", { billNo: bill.invoiceNumber, printed: pct(found.printedRate) })
      : round === 1
        ? t("glossChase1", { billNo: bill.invoiceNumber, date: d(found.fixBy) })
        : t("glossChase2", { billNo: bill.invoiceNumber, date: d(found.fixBy) });

  const say = opened ? t("sayOpened") : found.kind === "rate_mismatch" ? t("sayRate", { supplier: supplier.name }) : t("say");

  return (
    <div className="mx-auto max-w-2xl space-y-4 pt-3 @3xl/app:pt-6">
      <KaavalSays>{say}</KaavalSays>

      <ViewTransition name={`case-${found.id}`} share="morph" default="none">
        <section className="mx-4 overflow-hidden rounded-xl border border-ink/15 bg-white" aria-labelledby="send-to">
          {/* "To:" — no number in the link, so WhatsApp asks him to pick the contact. */}
          <header className="flex items-center gap-3 border-b border-ink/10 px-4 py-3">
            <span className="flex size-10 shrink-0 items-center justify-center rounded-full bg-ink/5">
              <SupplierIcon />
            </span>
            <div className="min-w-0 flex-1">
              <h1 id="send-to" className="truncate font-semibold">
                <span className="font-normal text-ink-soft">{t("to")}: </span>
                {supplier.name}
              </h1>
              <p className="text-xs text-ink-soft">{t("pickInWhatsapp")}</p>
            </div>
            {round === 2 && <span className="text-xs font-medium text-brass">{t("secondTag")}</span>}
          </header>

          {/* The chat as it will look on their side: one outgoing bubble. A preview, not WhatsApp. */}
          <div className="relative bg-[#ece5dd] px-3 pt-3 pb-4">
            <div className="mb-2 flex items-center justify-between gap-2">
              <span className="rounded-sm border border-dashed border-ink/40 bg-white/70 px-1 text-[0.7rem] text-ink-soft">
                {tCommon("simulated")}
              </span>
              <button
                type="button"
                aria-expanded={langOpen}
                onClick={() => setLangOpen((o) => !o)}
                className="inline-flex min-h-9 items-center gap-1 rounded-full bg-white px-3 text-sm font-medium shadow-sm outline-none focus-visible:ring-2 focus-visible:ring-brass"
              >
                {LOCALE_NAMES[lang]}
                {lang === supplier.lang && <span className="text-xs font-normal text-ink-soft">· {t("theirs")}</span>}
                <ChevronDown className={cn("size-4 transition-transform", langOpen && "rotate-180")} />
              </button>
            </div>
            {langOpen && (
              <div className="pop-in mb-2 flex flex-wrap justify-end gap-1.5">
                {MESSAGE_LANGS.map((l) => (
                  <button
                    key={l}
                    type="button"
                    aria-pressed={l === lang}
                    onClick={() => {
                      setLang(l);
                      setEdited(null);
                      setLangOpen(false);
                    }}
                    className={cn(
                      "min-h-9 rounded-full border px-3 text-sm",
                      l === lang ? "border-ink bg-ink text-white" : "border-ink/20 bg-white hover:bg-paper"
                    )}
                  >
                    {LOCALE_NAMES[l]}
                  </button>
                ))}
              </div>
            )}
            <div
              lang={lang}
              className="relative ml-8 rounded-lg rounded-tr-none bg-[#d9fdd3] px-3 py-2 text-[0.97rem] leading-relaxed text-[#111b21] shadow-[0_1px_0.5px_rgb(0_0_0/0.13)] before:absolute before:top-0 before:-right-2 before:border-t-[10px] before:border-r-[10px] before:border-t-[#d9fdd3] before:border-r-transparent"
            >
              {edited ? (
                <p className="whitespace-pre-wrap">{edited}</p>
              ) : (
                <>
                  <p>{template.body}</p>
                  <p className="mt-2 border-t border-black/10 pt-2 text-sm text-black/60" lang="en">
                    {template.factLine}
                  </p>
                </>
              )}
            </div>
          </div>
        </section>
      </ViewTransition>

      {/* What it says, in his own language. */}
      <p className="mx-4 border-l-4 border-brass pl-3">
        <span className="text-sm text-ink-soft">{t("means")}: </span>
        {gloss}
      </p>

      <div className={cn("grid grid-cols-[1fr_auto] items-center gap-2 px-4 @3xl/app:flex", stickyActionsClass)}>
        <a
          data-tour="approve-chase"
          href={whatsappLink(text, supplier.waNumber)}
          target="_blank"
          rel="noopener noreferrer"
          onClick={() => void act({ type: "message_opened", caseId: found.id, round, lang })}
          className={storyButtonClass("primary", "min-h-12 px-5 text-base whitespace-nowrap")}
        >
          <ExternalLink className="size-4" />
          {t("open")}
        </a>
        <button type="button" onClick={() => setEditing(true)} className={storyButtonClass("secondary", "min-h-12")}>
          <Pencil className="size-4" />
          <span className="max-[430px]:sr-only">{t("edit")}</span>
        </button>
      </div>

      <div className="mx-4">
        <SentCheck caseId={found.id} round={round} />
      </div>

      <p className="mx-4">
        <Link href={caseHref.open(found.id)} className="text-sm text-ink-soft underline decoration-ink/30 underline-offset-4">
          {tCommon("back")}
        </Link>
      </p>

      <Sheet open={editing} onClose={() => setEditing(false)} title={t("editTitle")}>
        <textarea
          value={text}
          onChange={(e) => setEdited(e.target.value)}
          rows={10}
          lang={lang}
          className="w-full rounded-md border border-ink/25 bg-white p-3 text-[0.97rem] leading-relaxed outline-none focus-visible:ring-2 focus-visible:ring-brass"
        />
        <div className="mt-3 flex flex-wrap gap-2">
          <button type="button" onClick={() => setEditing(false)} className={storyButtonClass("primary", "min-h-12")}>
            {t("done")}
          </button>
          {edited !== null && (
            <button type="button" onClick={() => setEdited(null)} className={storyButtonClass("quiet")}>
              {t("resetText")}
            </button>
          )}
        </div>
      </Sheet>
    </div>
  );
}
