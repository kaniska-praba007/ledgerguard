"use client";

import { createContext, useContext } from "react";
import { cn } from "cn";
import { useOptionalLiveStoryContext } from "./StoryProvider";

export type KaavalPose =
  | "wave"
  | "verified"
  | "analyze"
  | "watch"
  | "audit"
  | "review"
  | "needs-you"
  | "alert";

export type KaavalVariant = "head" | KaavalPose;

export type KaavalSize = "xs" | "sm" | "md" | "lg" | "xl";

export type MascotSurfaceMode = "full" | "head-only";

const MascotSurfaceContext = createContext<MascotSurfaceMode>("full");

/**
 * Restricts descendant KaavalMascot instances to the small 2D head mark only (no 3D poses).
 * Used on DeskShell (CA / bookkeeper) and /s/[token] (supplier page).
 */
export function MascotSurface({
  mode,
  children,
}: {
  mode: MascotSurfaceMode;
  children: React.ReactNode;
}) {
  return <MascotSurfaceContext.Provider value={mode}>{children}</MascotSurfaceContext.Provider>;
}

const SIZE_CLASSES: Record<KaavalSize, string> = {
  xs: "size-5",
  sm: "size-7",
  md: "size-12",
  lg: "size-20",
  xl: "size-28",
};

const ASSET_SRC: Record<KaavalVariant, string> = {
  head: "/mascot/kaaval-head.svg",
  wave: "/mascot/pose-wave.webp",
  verified: "/mascot/pose-verified.webp",
  analyze: "/mascot/pose-analyze.webp",
  watch: "/mascot/pose-watch.webp",
  audit: "/mascot/pose-audit.webp",
  review: "/mascot/pose-review.webp",
  "needs-you": "/mascot/pose-needs-you.webp",
  alert: "/mascot/pose-alert.webp",
};

/**
 * Kanakku Kaaval mascot & brand mark.
 * - "head" renders the 2D checkmark-shield emblem.
 * - 3D poses render transparent WebPs (auto-clamped to "head" inside head-only surfaces).
 * - Automatically dims/pauses when the kill switch is active.
 */
export function KaavalMascot({
  variant = "head",
  size = "sm",
  paused,
  label,
  className,
}: {
  variant?: KaavalVariant;
  size?: KaavalSize;
  paused?: boolean;
  label?: string;
  className?: string;
}) {
  const surface = useContext(MascotSurfaceContext);
  const live = useOptionalLiveStoryContext();
  const isPaused = paused ?? live?.killSwitch ?? false;
  const resolved: KaavalVariant = surface === "head-only" && variant !== "head" ? "head" : variant;
  return (
    // Static pre-sized SVG and <=40 KB WebP assets in /public/mascot/.
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src={ASSET_SRC[resolved]}
      alt={label ?? ""}
      aria-hidden={label ? undefined : true}
      role={label ? "img" : undefined}
      decoding="async"
      draggable={false}
      className={cn(
        "inline-block shrink-0 object-contain select-none transition-[opacity,filter] duration-200",
        SIZE_CLASSES[size],
        isPaused && "opacity-45 grayscale contrast-90",
        className
      )}
    />
  );
}
