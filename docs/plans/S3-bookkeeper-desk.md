# S3-bookkeeper-desk plan

Lane: C · Issue: post-freeze polish · Author: Antigravity · Date: 2026-12-14

## Goal
Clean up the Bookkeeper Desk (`/[locale]/desk`) in the heritage-ledger layout style with a slim single-row summary strip, grouped upload/statement cards, an explicit bookkeeper action queue (including A-117 GSTIN confirmation and live-wired IMS portal action), and an interactive **Ask Kaaval · Voice & Insights** helper using the OG Kaaval mascot WebP poses and browser SpeechRecognition/TTS.

## Scenarios and requirements covered
- NS-10 (`A-117` GSTIN checksum failed · `In GSTR-2B · held: GSTIN check failed` · `Bookkeeper to confirm`)
- NS-12 (`portal_action_recorded` wired through `useStory().act()` for both live API and prototype mode)
- S3 Mascot & Assistant (`KaavalMascot` OG WebPs `needs-you`, `watch`, `review`, `verified` inside `<MascotSurface mode="full">` on the bookkeeper desk while CA `/ca` stays `head-only`)

## Contracts touched
None. Zero backend API, `types.ts`, tax calculation, or sample data changes.

## Steps
1. **Bookkeeper queue & insight helpers** (`web/src/lib/story/bookkeeper-desk.ts`, `web/tests/bookkeeper-desk.test.mjs`)
   - Pure helpers to derive bookkeeper summary counts (`uploadedCount`, `expectedCount`, `heldCount`, `needsBookkeeperCount`), identify A-117 (`reconBillKind === "gstin_held"`), determine the OG Kaaval pose (`needs-you` | `watch` | `verified`), and build the proactive bookkeeper insight state.
   - Extend `askMockStory` (`web/src/lib/mock/story/ask.ts`) with grounded A-117 / December 2B questions so bookkeeper quick-insight chips return accurate answers offline as well as on live `/ask`.
   - Unit-test helpers with `node --test`.

2. **Clean heritage-ledger `/desk` workspace** (`web/src/components/story/UploadsScreen.tsx`, `web/src/components/story/DeskShell.tsx`)
   - Keep `DeskShell` `head-only` for `role="ca"` and enable `full` mascot surface cleanly inside the Bookkeeper assistant panel.
   - Add slim one-row top strip (`business`, `sample` badge, `GSTIN`, `period`, `as-of`, `Statements X of Y`, `Bills checked`, `Held`, `Needs you: N`, `View bills` -> `/bills`, `CA pack` -> `/pack`).
   - Group `Monthly returns & uploaded files` into clean rounded-xl cards (`Uploaded ✓`, `Upcoming`, `Coming soon`, plus practice dropzone).
   - Structure `Bookkeeper action queue` into `Needs bookkeeper action` (Tiles IMS `Done on portal` wired to `useStory().act()`, and `A-117 · In GSTR-2B · held: GSTIN check failed · Bookkeeper to confirm`) and `Tracking / with owner or CA` (`0457`, `A-045`).

3. **Ask Kaaval · Voice & Insights panel** (`web/src/components/story/BookkeeperVoiceAssistant.tsx`)
   - Uses OG `<KaavalMascot variant={pose} size="md" />` (`pose-needs-you.webp`, `pose-watch.webp`, `pose-verified.webp`, `pose-review.webp`).
   - Proactive bookkeeper insight callout + 3 quick bookkeeper chips + `/ask` / `askMockStory` conversation turns.
   - Inline voice microphone (`SpeechRecognition` / `webkitSpeechRecognition` with clean unsupported status fallback in `ta-IN`/`kn-IN`/`hi-IN`/`en-IN`) and read-aloud toggle (`speechSynthesis`).

4. **Translations (4 locales) & Verification**
   - Add new `story.bookkeeper` keys in `en`, `ta`, `kn`, `hi` (`NEEDS NATIVE REVIEW`).
   - Verify `node --test`, `npm run lint` (`eslint` + `check-i18n.mjs`), `npm run build`, backend contract tests, and live headless Edge preview verification as Lakshmi (`14 Dec`) at `1440px` & `390px`, then open PR via `gh pr create --body`.

## Out of scope
- Any changes to `/[locale]/bills` (covered cleanly in open PR #112) or `/[locale]/ca` (covered in open PR #113).
- Any backend, API schema, tax rule, or synthetic data changes.

## Risks / open questions
- Browser `SpeechRecognition` support varies by browser/OS environment; UI gracefully falls back with clear feedback if unavailable while still providing typed + chip-driven Q&A and `speechSynthesis` readback.
