"use client";

import { caseById, useStory } from "@/lib/story/repo";
import { CaptureScreen } from "./CaptureScreen";
import { CaseNotFound } from "./CaseNotFound";
import { ChaseScreen } from "./ChaseScreen";
import { UnknownScreen } from "./UnknownScreen";

/**
 * Opens any case by its id. Each kind is its own self-contained flow: it needs nothing
 * visited first and always returns to the khata page.
 */
export function CaseScreen({ caseId }: { caseId: string }) {
  const { story } = useStory();
  const c = caseById(story, caseId);
  if (!c) return <CaseNotFound />;
  switch (c.kind) {
    case "supplier_chase":
      return <ChaseScreen caseId={c.id} />;
    case "unknown_record":
      return <UnknownScreen caseId={c.id} />;
    case "rate_mismatch":
      return <CaptureScreen billId={c.billId} />;
  }
}
