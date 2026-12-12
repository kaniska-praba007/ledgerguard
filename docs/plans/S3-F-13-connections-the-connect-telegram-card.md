# S3-F-13: Connections — the Connect Telegram card plan

Lane: C · Issue: #84 · Author: Antigravity · Date: 2026-12-13

## Goal
Build the `/connections` page (`ConnectionsScreen`) with only the Connect Telegram card wired to `GET /api/me/channels`, `POST /api/me/channels/telegram/link`, and `DELETE /api/me/channels/telegram`, labelled as sample data, so judges and users can link and use the Telegram bot from a phone or desktop.

## Scenarios and requirements covered
- Storyboard scenes: Judge quick-start (link Telegram from Connections, then send `/numbers`, `/needs`, `/why 0457`, `/ask`), scenes 2 and 8 on the linked bot
- Scenarios / requirements: S3-frontend-app §3.6 (trimmed to Connect Telegram per §6 Cut lines)

## Contracts touched
None. `ChannelName`, `LinkedChannel`, `MyChannels`, and `ChannelLinkCode` already exist in `web/src/lib/story/types.ts` and `backend/app/api/models/channels.py`. All three endpoints exist in `backend/app/api/channel_routes.py`.

No new dependencies are needed.

## Steps
1. **Add channel API functions (`web/src/lib/api/story.ts`)**
   - Add `fetchMyChannels(personId)`, `createTelegramLink(personId)`, and `disconnectChannel(personId, channel)` calling `GET /api/me/channels`, `POST /api/me/channels/telegram/link`, and `DELETE /api/me/channels/{channel}` via `storyFetchJson` (`X-Person-Id`, `StoryApiError` handling for `401`, `429`, `503`, `5xx`).
   - *Check:* `npm.cmd --prefix web run build` (TypeScript strict check).

2. **Build `ConnectionsScreen` and `/connections` route (`web/src/components/story/ConnectionsScreen.tsx`, `web/src/app/[locale]/connections/page.tsx`)**
   - Wrap `/connections` in a story-aware layout (`ComplianceLine`, `KillSwitchBanner`, header with `LampGlyph`, `HeaderDate`, `LanguageSwitcher`, back-to-home link, and `MockGate`) guarded by `useRoleGuard(["owner", "family", "bookkeeper", "ca"])` so any signed-in role can link their own Telegram.
   - Fetch `MyChannels` on mount and refresh on `effectivePersonId`, `businessId`, `resetGeneration`, and window `focus` / `visibilitychange`.
   - Show the Telegram card only if `available` includes `"telegram"` (otherwise render `StoryEmpty`).
   - When unlinked: **Connect Telegram** button calls `POST /api/me/channels/telegram/link` (never `window.open`), stores `ChannelLinkCode` in component state only (never `localStorage`/`sessionStorage`, never logged), and displays the `t.me` `deepLink` as a large `min-h-11` button plus `"Valid for 10 minutes, one use"` and a **Refresh status** button.
   - When linked: shows **Connected** status (with `linkedAt`) and **Disconnect** (`DELETE /api/me/channels/telegram`).
   - Always label the card with `<SampleMark />` (sample data: Telegram shows the demo business only) and re-fetch `GET /api/me/channels` when `resetGeneration` changes (`test_s3_telegram_the_link_survives_a_demo_reset`, fixing the stale note in `docs/howto/demo-data.md` and `docs/plans/S3-frontend-app.md`).
   - Surface loading (`StoryLoading`) and `401`/`429`/`503`/network errors (`StoryStatusBanner`); keep mock mode (`isMockActive()`) rendering cleanly without API calls.
   - *Check:* `npm.cmd --prefix web run lint` and `npm.cmd --prefix web run build`.

3. **Link `/connections` from navigation (`web/src/components/story/OwnerShell.tsx`, `web/messages/story/{en,ta,kn,hi}.ts`)**
   - Add a `Connections` link (`navConnections` in `en`/`ta`/`kn`/`hi`, marking new `ta`/`kn`/`hi` strings `NEEDS NATIVE REVIEW`) in `OwnerShell` (`min-h-11` touch target, reachable on 390px phone and 1440px desktop without disturbing the 3-column mobile bottom bar) and add `connections.*` copy across all four languages.
   - *Check:* `npm.cmd --prefix web run lint` (`eslint` + `check-i18n.mjs`) and `npm.cmd --prefix web run build`.

4. **Verify on Vercel preview**
   - Open `/connections` on the PR's Vercel preview at 390px (phone) and 1440px (desktop):
     - Confirm Connect Telegram appears, generates a `t.me` deep link button, links in Telegram so `/numbers` answers for the sample business, shows **Connected** on Refresh/focus, **Disconnect** unlinks it, and after resetting the demo `/needs` in the linked bot still answers.

## Out of scope
- WhatsApp status/consent card, GSTIN lookup consent card, and GST portal / bank "Coming" cards (F-22).
- Backend changes to `channel_routes.py` or `bot.py`.

## Risks / open questions
- **Two-tap Telegram open:** Without `window.open` (which mobile browsers often block after `await`), the user taps **Connect Telegram** to create the code, then taps the large `t.me` button to open Telegram.
- **Link persistence across resets:** Links survive demo resets (`test_s3_telegram_the_link_survives_a_demo_reset`), so `ConnectionsScreen` re-fetches `GET /api/me/channels` when `resetGeneration` changes without prompting the user to reconnect.
