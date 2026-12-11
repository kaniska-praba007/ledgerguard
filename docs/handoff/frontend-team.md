# Frontend hand-off (P4 onwards)

Written 11 Dec 2026. The frontend team starts after backend PR 5 (snapshot, actions, case progress) is merged.

## Setup

1. Accept the collaborator invite: github.com/kaniska-praba007/ledgerguard
2. Clone, then `cd web`, `npm install`, `npm run dev`.
3. Read `AGENTS.md` (rules for every AI tool, including Antigravity) and `docs/plans/S1-mock-v3.md` (the frontend plan).

## Where things stand

- **P1–P3 are done** and live on Vercel. The app runs on mock data (`NEXT_PUBLIC_USE_MOCK`).
- **P3 (the agentic layer)** shipped:
  - "What Kaaval did": one tap from the khata page on a phone, a side panel on desktop. It shows what needs you, the month's plan, every step with "Why did you do this?", and the rules Kaaval remembers.
  - Autonomy and approvals: steps that reach another person show whose OK, with date and time. Learned-rule steps say "Done by me" and offer Undo.
  - Learning: the floor tiles on the ₹3,600 shop-floor tiles bill ask one question with two answers (for sale, or for the shop floor). The mock still shows this question on A-117; that is wrong, and the API asks it on the ₹3,600 bill (`sms-007`).
- **The backend is live** on Render (https://ledgerguard-api-q81c.onrender.com, endpoint list at `/docs`):
  - bill reading, rules, Decision Cards and the audit chain;
  - imports of GSTR-2B, IMS, GSTR-1 and sales files; reconcile; the four numbers with a trace;
  - five agents (`GET /api/agents`) and the monthly agent loop.
- **After PR 5,** the snapshot endpoint serves the same data as the mock fixtures, so the screens can switch from mock to the live API.

## Your work, in order

1. **P4, the network:**
   - the supplier page `/s/[token]`;
   - the team card;
   - the bookkeeper desk;
   - the CA workspace.
2. **P5, onboarding, trimmed:**
   - mobile number and OTP;
   - GST registration certificate;
   - the three data paths;
   - invites;
   - connections and consents.
3. **The swap:** switch from mock to the live API. Do it on a Vercel preview first, never straight on production.
4. **P6, only if time:** Kaaval reading the four numbers aloud.

If there are two of you, one takes P4 and the other takes P5.

## P4 notes

- **A-117 is only the "wrong GSTIN printed on the bill" case.** The tiles question is not on it. The bookkeeper confirms the GSTIN problem first. Then the owner asks Kaveri Agencies for a corrected bill. That request is L2, so it needs the owner's recorded OK.
- **The CA's tiles decision (the ₹3,600 shop-floor tiles bill):**
  - by default, the numbers stay as R2;
  - if the CA picks "not blocked", credit confirmed becomes ₹62,600 and cash to pay ₹28,000, on the owner's screen too;
  - until the CA decides, the text says "held for the CA's decision", never "blocked". The app never decides whether credit is allowed; a named person does.
- **The tiles question** (`confirm_reading`, `billId: "sms-007"`, `field: "use"`): answer with `capture_corrected` and `for_sale` or `shop_floor`. After `shop_floor` the bill stays held for the CA's decision, and a `remember_rule` proposal appears: "Shop-floor tile bills go to Prakash".
- **The learning demo** (bills only the API has, `sms-008` and `sms-009`): on 14 Dec confirm the `confirm_match` about S-212 / T-212, accept the rule it offers, then step to 14 Jan: S-231 has matched by itself, with a `rule_applied` line, Undo and "Why?". Reset the demo to run it again.
- **A-045 (rate differs from the expected rate)** follows the mock's rate-mismatch flow. Confirm the next step with the backend's PR 5 notes.
- **Agent names** (Kaaval, Reader, Matcher, Chaser, Explainer) are translated from their `id`, like any other UI text.
- **The "Why?" view** shows the Decision Card together with the amount and message text, which PR 5 provides.

## Rules

- One branch per piece of work, from `main`. Open a PR, and never merge with red CI.
- If you change `web/src/lib/story/types.ts`, tell the backend owner. The backend has to match it on the same branch, or the contract test turns CI red.
- No English mid-flow on Tamil, Kannada or Hindi screens. Run the i18n check before every PR.
- No secrets in code or chat. Synthetic data only: no real bills or GSTINs.
- Check every PR on its Vercel preview on a phone before asking for a merge.
- Check the exact submission time for 15 Dec.

## Connect Telegram (S3, PR 7a)

The API side is live once the Telegram settings are on the server. The web needs one small piece:

- `GET /api/me/channels`: show **Connect Telegram** only if `available` includes `telegram`. If `linked` has an entry, show "Connected" and a **Disconnect** button (`DELETE /api/me/channels/telegram`).
- **Connect Telegram** calls `POST /api/me/channels/telegram/link` and opens `deepLink`. The code lasts 10 minutes and works once.
- All three take the `X-Person-Id` header, like the other routes.
- Label it as sample data: the chat shows the demo business only.

