"use client";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { ExternalLink, Pencil } from "lucide-react";
import { Link } from "@/i18n/navigation";
import { act, caseById, caseHref, supplierById, useStory } from "@/lib/story/repo";
import {
  supplierMessage,
  supplierMessageText,
  whatsappLink,
  type ChaseRound,
} from "@/lib/mock/story/supplier-messages";
import type { Lang } from "@/lib/story/types";
import { formatStoryDate } from "@/lib/story/format";
import { cn } from "cn";
import { CaseNotFound } from "./CaseNotFound";
import { KaavalSays } from "./KaavalSays";
import { storyButtonClass } from "./StoryButton";

const MESSAGE_LANGS: { id: Lang; label: string }[] = [
  { id: "kn", label: "ಕನ್ನಡ" },
  { id: "ta", label: "தமிழ்" },
  { id: "hi", label: "हिन्दी" },
  { id: "en", label: "English" },
];

/**
 * O3b: the WhatsApp hand-off. The owner sees the supplier's-language message, can edit it,
 * then opens his own WhatsApp with it pre-filled and presses send himself (R8 §4.3).
 * We never claim "sent": only the government record closes the case.
 */
export function SendScreen({ caseId, round, startEditing }: { caseId: string; round: ChaseRound; startEditing: boolean }) {
  const t = useTranslations("story.send");
  const tCommon = useTranslations("story.common");
  const locale = useLocale();
  const { story, state } = useStory();
  const found = caseById(story, caseId);
  const supplierLang = found?.kind === "supplier_chase" ? supplierById(story, found.supplierId).lang : "en";
  const [lang, setLang] = useState<Lang>(supplierLang);
  const [editing, setEditing] = useState(startEditing);
  const [edited, setEdited] = useState<string | null>(null);
  if (found?.kind !== "supplier_chase") return <CaseNotFound />;
  const chase = found;
  const supplier = supplierById(story, chase.supplierId);

  const template = supplierMessage(round, lang);
  const text = edited ?? supplierMessageText(round, lang);
  const opened = round === 1 ? state.chaseOpened : state.rechaseOpened;
  const checkOn = formatStoryDate(chase.checkOn, locale, "weekday");

  const recordOpen = () => act({ type: "chase_opened", caseId: chase.id, round, lang });

  return (
    <div className="mx-auto max-w-2xl space-y-4 pt-3 @3xl/app:pt-6">
      <KaavalSays>{t("kaaval", { lang })}</KaavalSays>

      <section className="mx-4">
        <div className="flex items-baseline justify-between">
          <h1 className="text-lg font-semibold">{t("title", { supplier: supplier.name })}</h1>
          {round === 2 && (
            <span className="text-xs font-medium text-brass">{t("secondTag")}</span>
          )}
        </div>

        <fieldset className="mt-2">
          <legend className="text-xs text-ink-soft">{t("languageLabel")}</legend>
          <div className="mt-1 flex flex-wrap gap-1.5">
            {MESSAGE_LANGS.map((l) => (
              <button
                key={l.id}
                type="button"
                aria-pressed={l.id === lang}
                onClick={() => {
                  setLang(l.id);
                  setEdited(null);
                }}
                className={cn(
                  "rounded-full border px-3 py-1 text-sm transition-colors",
                  l.id === lang ? "border-ink bg-ink text-white" : "border-ink/25 hover:bg-white"
                )}
              >
                {l.label}
                {l.id === supplier.lang && <span className="ml-1 text-xs opacity-75">· {t("theirs")}</span>}
              </button>
            ))}
          </div>
        </fieldset>
      </section>

      {/* Preview of what lands in the supplier's chat. Not WhatsApp's own screen. */}
      <section className="mx-4 rounded-md bg-paper-edge p-3" aria-label={t("previewLabel")}>
        <div className="flex items-baseline justify-between text-xs text-ink-soft">
          <span>{t("previewLabel")}</span>
          <span className="rounded-sm border border-dashed border-current px-1">{tCommon("simulated")}</span>
        </div>
        {editing ? (
          <textarea
            value={text}
            onChange={(e) => setEdited(e.target.value)}
            rows={9}
            lang={lang}
            className="mt-2 w-full rounded-md border border-ink/25 bg-white p-3 text-[0.95rem] leading-relaxed outline-none focus-visible:ring-2 focus-visible:ring-brass"
          />
        ) : (
          <div lang={lang} className="relative mt-2 ml-6 rounded-lg rounded-tr-none bg-white p-3 text-[0.95rem] leading-relaxed shadow-sm">
            {edited ? (
              <p className="whitespace-pre-wrap">{edited}</p>
            ) : (
              <>
                <p>{template.body}</p>
                <p className="mt-2 border-t border-ink/10 pt-2 text-sm text-ink-soft" lang="en">
                  <span className="sr-only">{t("factLabel")}: </span>
                  {template.factLine}
                </p>
              </>
            )}
          </div>
        )}
        <p className="mt-2 text-xs text-ink-soft">{t("previewNote", { supplier: supplier.name })}</p>
      </section>

      <div className="mx-4 flex flex-wrap items-center gap-2">
        <a
          href={whatsappLink(text, supplier.waNumber)}
          target="_blank"
          rel="noopener noreferrer"
          onClick={recordOpen}
          className={storyButtonClass("primary")}
        >
          <ExternalLink className="size-4" />
          {t("open")}
        </a>
        <button
          type="button"
          onClick={() => setEditing((e) => !e)}
          aria-pressed={editing}
          className={storyButtonClass("secondary")}
        >
          <Pencil className="size-4" />
          {editing ? t("done") : t("edit")}
        </button>
      </div>

      {opened && (
        <p role="status" className="mx-4 border-l-2 border-settled pl-3 text-sm">
          <strong className="font-semibold text-settled">{t("opened")}</strong>{" "}
          <span className="text-ink-soft">{t("notObservable", { date: checkOn })}</span>
        </p>
      )}

      <p className="mx-4">
        <Link href={caseHref.open(chase.id)} className="text-sm text-ink-soft underline decoration-ink/30 underline-offset-4">
          {t("backToCard")}
        </Link>
      </p>
    </div>
  );
}
