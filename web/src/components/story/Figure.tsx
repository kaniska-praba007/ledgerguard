"use client";

import { useEffect, useState } from "react";
import type { Money } from "@/lib/story/types";
import { rupees } from "@/lib/story/format";
import { cn } from "cn";

/** The last value each named figure showed, so a change (a new date, a closed case) counts. */
const lastShown = new Map<string, number>();

function reducedMotion(): boolean {
  return typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/**
 * A rupee figure that counts from its previous value to the new one when it changes, so the
 * owner sees which number moved. Display only: the final text is always the exact amount.
 * With reduced motion, or the first time a figure is seen, it simply shows the value.
 */
export function Figure({ value, id, className }: { value: Money; id: string; className?: string }) {
  const target = Number(value);
  const [shown, setShown] = useState<number>(() => lastShown.get(id) ?? target);

  useEffect(() => {
    const from = lastShown.get(id) ?? target;
    lastShown.set(id, target);
    const instant = from === target || reducedMotion();
    const start = performance.now();
    const duration = 650;
    let frame = requestAnimationFrame(function tick(now) {
      const p = instant ? 1 : Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - p, 3);
      setShown(p >= 1 ? target : from + (target - from) * eased);
      if (p < 1) frame = requestAnimationFrame(tick);
    });
    return () => cancelAnimationFrame(frame);
  }, [id, target]);

  const counting = shown !== target;
  return (
    <span className={cn("figures tabular-nums", className)}>
      {counting ? rupees(String(Math.round(shown))) : rupees(value)}
    </span>
  );
}
