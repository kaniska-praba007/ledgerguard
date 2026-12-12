"use client";

import { useTranslations } from "next-intl";
import { FileText, Sparkles } from "lucide-react";
import type { AiWritten } from "@/lib/story/types";
import { cn } from "cn";

/**
 * Marks text produced with AI (`aiWritten.fallback === false` -> "AI-written",
 * `true` -> "Standard wording") and lists the server-supplied facts underneath.
 */
export function AiWrittenBlock({ aiWritten, className }: { aiWritten?: AiWritten; className?: string }) {
  const t = useTranslations("story.send");
  if (!aiWritten) return null;

  return (
    <div className={cn("rounded-lg border border-ink/10 bg-white/70 px-3 py-2 text-xs text-ink-soft", className)}>
      <p className="inline-flex items-center gap-1.5 font-medium text-ink">
        {aiWritten.fallback ? (
          <FileText className="size-3.5 text-ink-soft" aria-hidden="true" />
        ) : (
          <Sparkles className="size-3.5 text-brass" aria-hidden="true" />
        )}
        <span>{aiWritten.fallback ? t("standardWording") : t("aiWritten")}</span>
      </p>
      {aiWritten.facts.length > 0 && (
        <dl className="mt-1.5 space-y-0.5 border-t border-ink/10 pt-1.5">
          {aiWritten.facts.map((fact) => (
            <div key={fact.ref} className="flex flex-wrap justify-between gap-x-3">
              <dt className="text-ink-soft">{fact.label}</dt>
              <dd className="font-medium text-ink tabular-nums" lang="en">
                {fact.value}
              </dd>
            </div>
          ))}
        </dl>
      )}
    </div>
  );
}
