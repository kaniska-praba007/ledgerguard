"use client";

import { useRef } from "react";
import { useLocale } from "next-intl";
import { isMockActive } from "@/lib/env";
import { setDemo, useDemo } from "@/lib/demo/demo";
import { useStoryStatus } from "@/lib/story/repo";
import { formatStoryDate } from "@/lib/story/format";
import { cn } from "cn";

const HOLD_MS = 900;

/**
 * Today's date in the header. A long press here is the hidden switch for the demo layer
 * (the other is `?demo=1`), so presenters can reach it without it showing in the product.
 */
export function HeaderDate({ className, responsive = false }: { className?: string; responsive?: boolean }) {
  const locale = useLocale();
  const { story, meProfile } = useStoryStatus();
  const demo = useDemo();
  const timer = useRef<number | null>(null);
  const canDemo = isMockActive() || (Boolean(meProfile?.demo) && Boolean(story?.business.sample));

  const start = () => {
    if (!canDemo) return;
    timer.current = window.setTimeout(() => {
      navigator.vibrate?.(15);
      setDemo(!demo.on);
    }, HOLD_MS);
  };
  const cancel = () => {
    if (timer.current) window.clearTimeout(timer.current);
    timer.current = null;
  };

  if (!story) return null;

  return (
    <p
      onPointerDown={start}
      onPointerUp={cancel}
      onPointerLeave={cancel}
      onPointerCancel={cancel}
      onContextMenu={(e) => e.preventDefault()}
      aria-live="polite"
      className={cn("touch-manipulation text-right tabular-nums select-none", className)}
    >
      {responsive ? (
        <>
          {/* A phone header has room for "9 Dec"; the weekday shows from tablet width. */}
          <span className="@xl/app:hidden">{formatStoryDate(story.asOf, locale, "day")}</span>
          <span className="hidden @xl/app:inline">{formatStoryDate(story.asOf, locale, "weekday")}</span>
        </>
      ) : (
        formatStoryDate(story.asOf, locale, "weekday")
      )}
    </p>
  );
}
