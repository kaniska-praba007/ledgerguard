"use client";

import { useState, ViewTransition } from "react";
import { useLocale, useTranslations } from "next-intl";
import { ChevronDown, ExternalLink, Pencil } from "lucide-react";
import { Link } from "@/i18n/navigation";
import { LOCALE_NAMES } from "@/components/LanguageSwitcher";
import { SupplierIcon } from "@/components/icons/vocab";
import { act, billById, caseById, caseHref, messageStatus, supplierOfCase, useStory } from "@/lib/story/repo";
import {
  messageIdFor,
  supplierMessage,
  supplierMessageText,
  whatsappLink,
  type ChaseRound,
} from "@/lib/mock/story/supplier-messages";
import type { Lang } from "@/lib/story/types";
import { formatStoryDate, pct } from "@/lib/story/format";
import { cn } from "cn";
import { CaseNotFound } from "./CaseNotFound";
import { KaavalSays } from "./KaavalSays";
import { SentCheck } from "./SentCheck";
import { Sheet } from "./Sheet";
import { stickyActionsClass, storyButtonClass } from "./StoryButton";

const MESSAGE_LANGS: Lang[] = ["kn", "ta", "hi", "en"];

/**
 * O3b: the WhatsApp hand-off. The owner sees the message as it will land, in the supplier's
 * language (a separate setting from his own), with its meaning in his language. He opens his
 * own WhatsApp and presses send himself (R8 §4.3). We never claim "sent"; we ask.
 */
export function SendScreen({ caseId, round, startEditing }: { caseId: string; round: ChaseRound; startEditing: boolean }) {
  const t = useTranslations("story.send");
  const tCommon = useTranslations("story.common");
  const locale = useLocale();
  const { story, state } = useStory();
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
  const { opened } = messageStatus(state, found.id, round);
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
          href={whatsappLink(text, supplier.waNumber)}
          target="_blank"
          rel="noopener noreferrer"
          onClick={() => act({ type: "message_opened", caseId: found.id, round, lang })}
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
