"use client";

/**
 * The demo layer. It is not the product: without it the app uses the real date and the
 * signed-in person. Turned on with `?demo=1` (or a long press on the date in any header),
 * off with `?demo=0` or "Leave demo". Kept for this browser tab only (sessionStorage).
 *
 * In demo mode one menu holds the story-date stepper, "View as…", the phone frame and reset.
 */
import { createBrowserStore } from "@/lib/browser-store";
import { STORY_DATES, setStoryDate, type StoryDate } from "@/lib/mock/story/store";

export interface DemoState {
  on: boolean;
  menuOpen: boolean;
  /** Show the app inside a phone outline on a wide screen. */
  phoneFrame: boolean;
  /** Live-mode override after POST /demo/reset; cleared on 410 reload to fall back to ENV.demoBusinessId. */
  businessId?: string;
}

export const demoStore = createBrowserStore<DemoState>(
  "lg.demo.v1",
  { on: false, menuOpen: false, phoneFrame: false },
  { storage: "session" }
);

export const useDemo = demoStore.use;

export function setDemo(on: boolean) {
  demoStore.update(() => (on ? { on: true } : { on: false, menuOpen: false, phoneFrame: false }));
}

export function toggleDemoMenu(open?: boolean) {
  demoStore.update((s) => ({ menuOpen: open ?? !s.menuOpen }));
}

export function setPhoneFrame(phoneFrame: boolean) {
  demoStore.update(() => ({ phoneFrame }));
}

export function setDemoBusinessId(businessId: string) {
  demoStore.update(() => ({ businessId }));
}

export function clearDemoBusinessId() {
  demoStore.update(() => ({ businessId: undefined }));
}

/**
 * Applies `?demo=1|0` and `?d=yyyy-mm-dd` from the address bar, then removes them so a
 * shared link doesn't keep re-applying them. Called once per page load.
 */
export function applyDemoParams() {
  const url = new URL(window.location.href);
  const demo = url.searchParams.get("demo");
  const d = url.searchParams.get("d");
  if (demo === null && d === null) return;
  if (demo === "1") setDemo(true);
  if (demo === "0") setDemo(false);
  if (d && STORY_DATES.includes(d as StoryDate)) {
    setDemo(true);
    setStoryDate(d as StoryDate);
  }
  url.searchParams.delete("demo");
  url.searchParams.delete("d");
  window.history.replaceState(window.history.state, "", url.toString());
}
