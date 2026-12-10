"use client";

import { useMemo } from "react";
import { buildSnapshot } from "@/lib/mock/story/snapshot";
import { useStoryState, type StoryState } from "@/lib/mock/story/store";
import type { Bill, StorySnapshot, Supplier } from "./types";

/**
 * The single entry point screens use for story data.
 *
 * Mock mode: built from offline fixtures and the demo date. When the API is wired,
 * this hook fetches the same `StorySnapshot` shape instead (and gains a loading state).
 */
export function useStory(): { story: StorySnapshot; state: StoryState } {
  const state = useStoryState();
  const story = useMemo(() => buildSnapshot(state), [state]);
  return { story, state };
}

export function billById(story: StorySnapshot, id: string): Bill {
  const bill = story.bills.find((b) => b.id === id);
  if (!bill) throw new Error(`Unknown bill ${id}`);
  return bill;
}

export function supplierById(story: StorySnapshot, id: string): Supplier {
  const supplier = story.suppliers.find((s) => s.id === id);
  if (!supplier) throw new Error(`Unknown supplier ${id}`);
  return supplier;
}
