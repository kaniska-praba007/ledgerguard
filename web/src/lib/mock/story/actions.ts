"use client";

/**
 * Mock implementation of `act()`: records each action in the browser store with who and when.
 * The API version posts the same `Action` and gets back the case event it created.
 */
import type { Action, PersonId } from "@/lib/story/types";
import { messageKey, stampNow, updateStoryState } from "./store";

export function applyAction(action: Action, ctx: { by: PersonId; on: string }) {
  const stamp = stampNow(ctx.by, ctx.on);
  switch (action.type) {
    case "message_opened":
      updateStoryState((s) => ({
        opened: { ...s.opened, [messageKey(action.caseId, action.round)]: { ...stamp, lang: action.lang } },
      }));
      return;
    case "message_sent":
      updateStoryState((s) => ({ sent: { ...s.sent, [messageKey(action.caseId, action.round)]: stamp } }));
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
    case "proposal_approved":
      updateStoryState((s) => ({
        proposals: { ...s.proposals, [action.proposalId]: { ...stamp, status: "approved", editedText: action.editedText } },
      }));
      return;
    case "proposal_skipped":
      updateStoryState((s) => ({ proposals: { ...s.proposals, [action.proposalId]: { ...stamp, status: "skipped" } } }));
      return;
    case "rule_accepted":
      updateStoryState((s) => ({ rules: { ...s.rules, [action.ruleId]: { ...stamp, status: "active" } } }));
      return;
    case "rule_declined":
      updateStoryState((s) => ({ rules: { ...s.rules, [action.ruleId]: { ...stamp, status: "declined" } } }));
      return;
    case "rule_ca_approved":
      updateStoryState((s) => {
        const r = s.rules[action.ruleId];
        return r ? { rules: { ...s.rules, [action.ruleId]: { ...r, caApproved: { ...stamp, note: action.note } } } } : {};
      });
      return;
    case "capture_corrected":
      updateStoryState((s) => ({
        corrections: { ...s.corrections, [`${action.billId}#${action.field}`]: { ...stamp, value: action.value } },
      }));
      return;
    case "step_undone":
      updateStoryState((s) => ({ undone: { ...s.undone, [action.feedId]: stamp } }));
      return;
    case "case_closed":
      updateStoryState((s) => ({
        caseClosed: { ...s.caseClosed, [action.caseId]: { ...stamp, note: action.note } },
      }));
      return;
  }
}
