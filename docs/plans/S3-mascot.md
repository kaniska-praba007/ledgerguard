# S3-mascot: Kaaval mascot, brand mark, and pop-up UX

Lane: C · Issue: #__ · Author: Antigravity · Date: 2026-12-13

## Goal
Integrate the Kanakku Kaaval mascot (2D checkmark-shield brand mark + 7 state-aware 3D WebP poses + `KaavalToast` / `KaavalSheet` / first-visit 3-step tour) across Owner, Landing, Activity, and system-state screens in two PRs (`PR 1`: Phase 1+2 now; `PR 2`: Phase 3 + dashboard fixes after merging `origin/main` with landing/session and heritage-v2), while keeping `DeskShell` and `/s/[token]` minimal, respecting `killSwitch` and `AGENTS.md` compliance rules, and passing `npm run lint` (`check:i18n`) and `npm run build`.

## Scenarios and requirements covered
- Storyboard scenes: 1 (Khata / landing), 3 (chase nudge), 5 (14 Dec questions & learning), 6 (CA desk stays minimal), 7 (14 Jan "Done by me" & verified closure), 9 (kill switch paused state)
- Scenarios / requirements: NS-04, NS-10, NS-12, NS-25, NS-26, NS-27; RQ-11, RQ-16, RQ-22, RQ-23; K5, K6, K7
- Policy update: Scoped override of `docs/research/09-voice-and-character.md` §1 ("No mascot face") for Owner, Landing, Activity, and system states; `DeskShell` (CA / bookkeeper) and `/s/[token]` (supplier) remain plain and receive only the small 2D head (`kaaval-head.svg`), with zero poses.

## Contracts touched
None. No backend schemas, API models, rule packs, or `web/src/lib/story/types.ts` contracts change. No npm packages are added (`web/package.json` stays unchanged); `uv tool run rembg` is used solely as an offline dev asset-prep tool for transparent WebP extraction (not an app dependency).

## Decisions locked in
1. **PR Split & Merge Order:**
   - **PR 1 (Phase 1 + Phase 2):** Assets, `KaavalMascot`, brand marks, `KaavalSays`, `StoryStates` (including `429` -> `watch` countdown), `killSwitch` paused/dimmed Kaaval, and `README.md` attribution.
   - **PR 2 (Phase 3):** Start **only** after both the landing/session PR and the `heritage-v2` dashboard PR are merged to `main`; merge `origin/main` first. Includes Owner/Landing/Activity pose placements, `KaavalToast`, `KaavalSheet`, session-scoped 3-step tour, and any remaining dashboard fixes listed in Step 6.
2. **Scoped R9 override:** Expressive 3D poses appear on Owner (`OwnerShell` routes), Landing (`LandingScreen`), Activity (`ActivityScreen`), `StartScreen`, `ConnectionsScreen`, and shared system states (`StoryStates`, `HomeRouter`). `DeskShell` (CA / bookkeeper) and `/s/[token]` (`SupplierPageClient`) use only the small 2D head (`kaaval-head.svg`) and never show 3D poses.
3. **Brand mark = CHECKMARK shield:** `kaaval-head.svg`, app icon (`icon.png` / `apple-icon.png`), and Telegram avatar use the **checkmark-shield** variant (flame-shield variant is unused). Because the brand mark carries a check, 3D poses holding a separate verified seal (`pose-verified`) appear **only** on verified outcomes (GSTR-2B matched, human-approved action done, month closed)—never beside held/CA items (`sms-007`, `A-045`).
4. **Poses (7 total, no substitutions if missing):**
   - `wave` — Greeting / landing hero / tour Step 1 (`media_..._977aade5.jpg` bottom-right)
   - `verified` — Verified outcome only (`media_..._9bb45d27.jpg` left / `media_..._977aade5.jpg` top-left)
   - `analyze` — Checking / loading / waking / processing (`media_..._977aade5.jpg` top-right)
   - `watch` — Time-window nudge (`KaavalSays tone="alert"`), chase spotlight, and `429` rate-limit countdown (`media_..._39f938ac.jpg` left — **note: chest shield in this upload has flame, not checkmark**)
   - `audit` — Inspecting bill / capture read-back / `WhyContent` / tour Step 3 (`media_..._516046fe.jpg` top-right)
   - `review` — Calm presentation / empty "all caught up" / bill reviewed (`media_..._516046fe.jpg` top-left)
   - `needs-you` — Holding pocket watch & small signed card (`media_1797151541707_bb5fc550.jpg`; **note: chest shield in this upload has flame, like `watch`**)
   - *Dropped:* `coins`, `deliver`.
   - *Error-only pose:* `alert` (warning triangle, `media_..._977aade5.jpg` bottom-left) is reserved **strictly** for real errors (network failure, 403/409 refused actions), **never** for nudges or `429`.
5. **Kill switch:** When `killSwitch` is `true`, Kaaval renders in a paused/dimmed state everywhere.
6. **Assets in `web/public/mascot/` & `web/src/app/`:**
   - Crop each pose cleanly from the composite source sheets so sheet watermarks remain outside the crop (never edit watermarks).
   - Remove backgrounds transparently (`uv tool run rembg`, offline tooling only) and encode each 3D sprite as WebP `<= 40 KB`.
   - Export `kaaval-head.svg` (2D checkmark-shield emblem) and place `icon.png` + `apple-icon.png` in `web/src/app/`.
7. **Pop-ups (`KaavalToast`, `KaavalSheet`, first-visit 3-step tour):**
   - Triggered by real events only, one at a time, `aria-live`, zero `window.alert`/`confirm`, every toast also recorded/visible in Activity, copy in all 4 languages (`en`, `ta`, `kn`, `hi`) with `en` default and `NEEDS NATIVE REVIEW` markers on new non-English copy.
   - Auto-dismiss `5s` for informational/success toasts; error toasts persist until dismissed/resolved.
   - Names, dates, and amounts always come from live/mock event data, never hard-coded.
   - Tour is **once per session** (`SessionProvider` / `sessionStorage`, not `localStorage`).
   - Verified undo actions in the app today: `step_undone` on `L1` agent steps (`rule_applied` and non-closed `case_verified` in `web/src/components/story/AgentParts.tsx`) and `unknown_decision_undone` (`web/src/components/story/UnknownScreen.tsx`). Step 3 of the tour can accurately reference undoing automatic steps.
8. **Attribution:** Add `"Kaaval mascot generated with Google Gemini and edited by the team."` to `README.md`.

## Steps

### PR 1 — Phase 1: Asset extraction, brand mark, and `KaavalMascot` foundation
1. **Prepare clean mascot assets (`web/public/mascot/`, `web/src/app/`)**
   - Extract and crop the 7 3D poses (`wave`, `verified`, `analyze`, `watch`, `audit`, `review`, `needs-you`) + error-only `alert` from the uploaded composite sheets, keeping the Gemini corner watermark strictly outside every crop.
   - Generate transparent backgrounds via `uv tool run rembg` (offline tooling only) and encode as `web/public/mascot/pose-*.webp`, verifying every file is `<= 40 KB`.
   - Produce crisp 2D `web/public/mascot/kaaval-head.svg` (checkmark-shield variant) and `web/src/app/icon.png` + `web/src/app/apple-icon.png` (checkmark-shield squircle app icon).
   - *Check:* Verify file sizes (`<= 40 KB` per WebP), transparent alpha, and zero watermarks on every cropped asset.

2. **Build `KaavalMascot` component & update policy/attribution (`web/src/components/story/KaavalMascot.tsx`, `web/src/components/icons/vocab.tsx`, `docs/research/09-voice-and-character.md`, `README.md`)**
   - Create `KaavalMascot.tsx` supporting `variant`: `"head"` (`kaaval-head.svg`), the 7 poses (`"wave" | "verified" | "analyze" | "watch" | "audit" | "review" | "needs-you"`), and error-only `"alert"`, plus `size`, `paused` (dimmed/paused styling when `killSwitch` is true), and `aria-hidden="true"` default when paired with text.
   - Wire `KaavalIcon` in `web/src/components/icons/vocab.tsx` to render `KaavalMascot variant="head"` (respecting `paused`), keeping `LampGlyph.tsx` exported for fallback.
   - Update `LandingScreen.tsx`, `OwnerShell.tsx`, `StartScreen.tsx`, `ConnectionsScreen.tsx`, `DeskShell.tsx`, and `SupplierPageClient.tsx` header marks to use the small 2D `kaaval-head` emblem (zero poses in `DeskShell` and `/s/[token]`).
   - Add `"Kaaval mascot generated with Google Gemini and edited by the team."` to `README.md` and document the scoped R9 update in `docs/research/09-voice-and-character.md`.
   - *Check:* `npm run lint` and `npm run build` in `web/`.

### PR 1 — Phase 2: State-aware `KaavalSays`, system states, and `killSwitch`
3. **Wire `KaavalSays` and system states (`web/src/components/story/KaavalSays.tsx`, `web/src/components/story/StoryStates.tsx`, `web/src/components/session/HomeRouter.tsx`)**
   - Update `KaavalSays`: `tone="calm"` -> `"head"` (or explicit `"audit"` / `"review"` / `"watch"`), `tone="alert"` -> `"watch"` (never `pose-alert`), `tone="good"` -> `"verified"` (verified outcomes only). Dim/pause when `killSwitch` is active.
   - Update `StoryStates.tsx`:
     - `StoryLoading`: `pose="analyze"` (respects `prefers-reduced-motion`).
     - `StoryEmpty`: `pose="review"` (e.g., Empty Needs: `"Nothing needs you right now. I'll tell you if that changes."` parameterized in `en`, `ta`, `kn`, `hi`).
     - `StoryError` (network failure) & `StoryRefused` (403/409): `pose="alert"` (warning triangle, e.g., `"I can't reach the server right now. Your last numbers are still here."`).
     - `StoryRateLimited` (429): `pose="watch"` + live `Retry-After` countdown (`"One moment, give me {seconds} seconds."`), never `pose-alert`.
     - `KillSwitchBanner`: paused/dimmed `kaaval-head` + `"I've paused all actions. Nothing will be sent until it's switched back on."`
   - Update `HomeRouter.tsx` loading screen to show `kaaval-head` / `pose="analyze"` (dimmed if paused).
   - *Check:* `npm run lint` (`check:i18n`) and `npm run build` in `web/`.

### PR 2 — Phase 3: Storyboard surfaces, pop-ups, tour, and dashboard fixes (after `origin/main` merge)
4. **Merge `origin/main` (landing/session + `heritage-v2` dashboard) and apply any missing dashboard polish**
   - Verify and apply if not already on `main`:
     - Hide Speak control unless `NEXT_PUBLIC_VOICE` is enabled.
     - Khata bar labels: `"₹31,600 to pay now · ₹22,600 if bill 0457 arrives"` (formatted from snapshot values, translated across 4 locales).
     - Copy: `"Not in your GSTR-2B yet"` instead of `"hasn't filed it yet"`.
     - Draft message clamped with `"Show full message"` + `"Message to {supplier} ({lang})"` (e.g., `"Message to Nandi Paint (Kannada)"`).
     - Tiles (`sms-007` / unknown tiles record): `"No bill in your books"` styled neutral/amber, not red.
     - Persistent `ComplianceLine` strip on every page (including `/s/[token]`).
     - Distinct names for the `₹7,200` IMS tiles record vs the `₹3,600` tiles bill.

5. **Integrate poses onto Owner, Landing, and Activity screens (`LandingScreen.tsx`, `KhataScreen.tsx`, `NeedsScreen.tsx`, `ActivityScreen.tsx`, `ChaseScreen.tsx`, `CaptureScreen.tsx`, `ClosedScreen.tsx`, `WhyContent.tsx`)**
   - `LandingScreen.tsx`: `pose="wave"` beside `#landing-title` (mobile-safe above-the-fold).
   - `KhataScreen.tsx` & `ChaseScreen.tsx`: `pose="watch"` on active chase spotlight; `pose="needs-you"` when owner decisions await; `pose="verified"` only when `closed` (`verifiedOn` set). Held-for-CA items (`sms-007`, `A-045`) show inline `KaavalSays` (`pose="watch"`): `"I wasn't sure about this one, so I asked {caName}."` — never `pose-verified`.
   - `NeedsScreen.tsx`: `pose="needs-you"` header when proposals await; `pose="review"` on empty state.
   - `ActivityScreen.tsx`: Navy header chooses `pose="analyze"` / `pose="needs-you"` / `pose="verified"` (only when all done and verified), dimmed on `killSwitch`.
   - `CaptureScreen.tsx` & `WhyContent.tsx`: `pose="audit"` in capture read-back / next-check callout (never overlapping `BillImage`, never `pose-verified` on unverified `hosur-004`).
   - `ClosedScreen.tsx`: `pose="verified"` only when `isChaseClosed(chase)` is true; `pose="watch"` when not yet closed.

6. **Implement `KaavalToast`, `KaavalSheet`, and session-scoped `KaavalTour` (`web/src/components/story/KaavalToast.tsx`, `web/src/components/story/KaavalSheet.tsx`, `web/src/components/story/KaavalTour.tsx`, `web/src/components/session/SessionProvider.tsx`, `web/messages/story/{en,ta,kn,hi}.ts`, `web/messages/{en,ta,kn,hi}.json`)**
   - Single-popup queue (`aria-live`, zero `window.alert`/`confirm`, `5s` auto-dismiss for non-errors, persistent for errors, every toast reflected in Activity).
   - Exact real-event toasts & banners (all names, dates, and amounts parameterized from event/snapshot data, translated across `en`, `ta`, `kn`, `hi` with `NEEDS NATIVE REVIEW` on non-English strings):
     - Approve success (`verified`): `"Done. {name} approved, {date}. I'll watch for {supplier}'s reply."`
     - Supplier says added (`watch`): `"{supplier} says it's added. I'll check the next GSTR-2B to be sure."`
     - CA decided (`review`): `"{caName} decided. Your numbers are updated."`
     - 14 Jan learned match (`verified`): `"I matched {billNo} by myself, the way you showed me."`
     - Month closed, once (`verified`): `"{month} is closed. Signed off by {caName}."`
     - Practice upload (`review`): `"Got it. This is a practice bill, so your sample numbers stay the same."`
     - Network error banner (`alert`): `"I can't reach the server right now. Your last numbers are still here."`
     - Kill switch banner (paused `kaaval-head`): `"I've paused all actions. Nothing will be sent until it's switched back on."`
     - Empty Needs (`review`): `"Nothing needs you right now. I'll tell you if that changes."`
     - *(Inline `KaavalSays`, not toast)* Held for CA (`watch`): `"I wasn't sure about this one, so I asked {caName}."`
   - `KaavalSheet`: built on `Sheet.tsx` (`<dialog>`) for on-demand Kaaval explanations/details.
   - `KaavalTour`: 3-step first-visit tour stored in `sessionStorage` via `SessionProvider` (once per session; never on `DeskShell` or `/s/[token]`, hidden if `killSwitch` is active):
     1. Step 1 (`wave`): Meet Kaaval — tracks your GST credit and flags what needs your OK.
     2. Step 2 (`needs-you`): "Needs you" & approvals — nothing is sent without your tap.
     3. Step 3 (`audit`): "What Kaaval did" & "Why?" — inspect every check and undo automatic steps (`step_undone`).

7. **Verification (both PRs)**
   - Run `npm run lint` (ESLint + `scripts/check-i18n.mjs`) and `npm run build` in `web/`.
   - Verify 360px mobile & 1440px desktop across `en`, `ta`, `kn`, `hi` in mock and live preview:
     - `DeskShell` and `/s/[token]` show only 2D `kaaval-head.svg`, zero poses/tour.
     - `sms-007` and `A-045` never show `pose-verified`.
     - `429` shows `watch` + countdown; network/403/409 show `alert`; `killSwitch` dims/pauses Kaaval everywhere.
     - Every toast auto-dismisses at `5s` (errors persist), one at a time, and matches Activity entries.

## Out of scope
- Any backend API changes, new endpoints, or contract changes (`schemas/`, `backend/`).
- Audio/TTS playback in `KaavalToast` / `KaavalTour` (unless `NEXT_PUBLIC_VOICE` already gates existing Speak controls).
- Mascot poses or onboarding tour inside `DeskShell` (CA / bookkeeper) or `/s/[token]` (supplier page).
- `coins` and `deliver` poses.

## Risks / open questions
- **Uploaded pose notes:** `needs-you` (`media_1797151541707_bb5fc550.jpg`) and `watch` (`media_1797148925421_39f938ac.jpg` left) carry the flame chest shield from their source renders, whereas `wave`, `verified`, `analyze`, `audit`, `review`, `alert`, `kaaval-head.svg`, and the app icons carry the checkmark shield.
- **Asset tooling:** `uv tool run rembg` (offline dev tooling only) was used to extract transparent WebP poses (`<= 40 KB` each).
- **`origin/main` status for PR 2:** `69af792` (`F-18: Landing page, session provider, English default & UI polish`) is on `main`, while the `heritage-v2` dashboard PR is not yet merged on `main` / `origin/main`.
