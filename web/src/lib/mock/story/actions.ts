"use client";

/**
 * Mock implementation of `act()`: records each action in the browser store with who and when.
 * The API version posts the same `Action` and gets back the case event it created.
 */
import type { Action, PersonId } from "@/lib/story/types";
import { stampNow, updateStoryState } from "./store";

export function applyAction(action: Action, ctx: { by: PersonId; on: string }) {
  const stamp = stampNow(ctx.by, ctx.on);
  switch (action.type) {
    case "chase_opened":
      updateStoryState(() =>
        action.round === 1
          ? { chaseOpened: { ...stamp, lang: action.lang } }
          : { rechaseOpened: { ...stamp, lang: action.lang } }
      );
      return;
    case "call_chosen":
      updateStoryState(() => ({ callChosen: stamp }));
      return;
    case "unknown_decided":
      updateStoryState(() => ({ unknownChoice: { ...stamp, choice: action.choice } }));
      return;
    case "unknown_decision_undone":
      updateStoryState(() => ({ unknownChoice: undefined, imsActedOnPortal: undefined }));
      return;
    case "capture_confirmed":
      updateStoryState(() => ({ captureConfirmed: stamp }));
      return;
    case "deposit_confirmed":
      updateStoryState(() => ({ depositConfirmed: stamp }));
      return;
    case "portal_action_recorded":
      updateStoryState(() => ({ imsActedOnPortal: stamp }));
      return;
    case "ca_decided":
      updateStoryState((s) => ({
        caDecisions: { ...s.caDecisions, [action.flagId]: { ...stamp, option: action.option, note: action.note } },
      }));
      return;
    case "signed_off":
      updateStoryState(() => ({ signedOff: { ...stamp, note: action.note } }));
      return;
  }
}
