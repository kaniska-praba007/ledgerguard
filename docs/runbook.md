# Runbook

## Who can use the demo

There is no real sign-in yet. **Only sample (synthetic) businesses can be used**, through the demo header `X-Person-Id`. Every route that touches a business's documents, results, passports or Decision Cards answers **403 for a real business** until real sign-in exists. The header is not a password, so never load real data. The full table is [permissions.md](permissions.md).

### Once, after deploying this change

The seeded demo client (the one the web upload pages and `just demo-upload-hosur` use) has to be marked as a sample, or it answers 403. Put the demo database's URL in a variable and run the seed; it is safe to repeat.

```
$env:DEMO_DB = "<demo database URL>"     # never commit it
just seed DEMO_DB
```

Its people are `demo-owner`, `demo-staff` and `demo-accountant`. The web app signs in as `demo-owner` (`NEXT_PUBLIC_DEMO_PERSON_ID`).

## Check what is running

```
GET https://<api>/health/deep
```

`status` is `ok` when the database answers and its schema matches the code (otherwise HTTP 503). It also shows the kill switch, the runtime, rule-pack and agent-registry versions, the GSTIN lookup mode (`off`, `test`, `live`) and whether the model answers (`null`: not asked). `/health` only says the process is up.

Then run the whole demo story:

```
just smoke-live https://<api>
```

Every line should say `PASS`. `SKIPPED` means that step was **not** checked, and says why. It needs `TELEGRAM_WEBHOOK_SECRET` in `.env` for the Telegram step. It resets the demo, so run it before a session, not during one.

## Demo reset

A fresh copy of the sample business, with nothing approved yet:

```
curl.exe -X POST https://<api>/api/businesses/sri-murugan/demo/reset -H "X-Person-Id: ramesh"
```

Or `just demo-load` (writes to the database in `.env.demo` directly). Nothing is deleted: the last 10 copies are kept and older ones are retired. Reload the web app, and connect Telegram again: a chat linked to an earlier copy gets nothing new. Limited per hour (`RATE_LIMIT_RESETS_PER_HOUR`).

## Kill switch

Stops every model call and every agent action.

1. Render dashboard → the service → Environment → set `AGENT_KILL_SWITCH` to `1` → Save. Render restarts the service.
2. Check: `/health/deep` shows `"killSwitch": true`.
3. Uploaded bills are still stored, marked as waiting.

To switch back, delete the variable (or set it to `0`) and save. Waiting bills are read by the next daily tick, or when someone asks again.

## Switch runtime: local or Lyzr

`AGENT_RUNTIME=local` (the default) or `lyzr`. Lyzr is used for sample businesses only.

1. For Lyzr, once: `just lyzr-sync`, then copy the printed `LYZR_AGENT_ID_*` values and `LYZR_API_KEY` into Render's Environment.
2. Set `AGENT_RUNTIME` and save.
3. Check `/health/deep` shows the runtime, then `just smoke-live`.

To go back, set `AGENT_RUNTIME=local`. If Lyzr fails during a step, the standard wording is used.

## Keep-warm from 14 December

The free Render service sleeps after 15 minutes without traffic.

1. Set the repository variable once: `gh variable set RENDER_URL --body "https://<api>"`
2. On 14 December, in `.github/workflows/keep-warm.yml`, uncomment the two `schedule` lines and merge.
3. Check: `gh workflow run keep-warm`, then `gh run list --workflow keep-warm`.
4. After judging, comment the lines out again (each run uses Actions minutes).

GitHub may start a scheduled run late, so still open the site a few minutes before a demo.

## Recover from a cold start

Signs: the first request takes about a minute, or the web app shows a network error.

1. Open `https://<api>/health` and wait up to 90 seconds.
2. Open `https://<api>/health/deep`: this also wakes the database. If it says `degraded`, wait 30 seconds and reload.
3. Reload the web app.
4. Still down: Render dashboard → Logs. A failed migration stops the new version and keeps the old one serving. Restart with Manual Deploy → Restart service.

## Telegram webhook

Render needs `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET` and `TELEGRAM_BOT_USERNAME`. With the first two in this terminal's environment:

```
$hook = "https://api.telegram.org/bot$($env:TELEGRAM_BOT_TOKEN)"
Invoke-RestMethod -Method Post "$hook/setWebhook" -Body @{ url = "https://<api>/api/channels/telegram/webhook"; secret_token = $env:TELEGRAM_WEBHOOK_SECRET }
Invoke-RestMethod "$hook/getWebhookInfo"     # check: the url, and no last_error_message
```

The token is part of that address: don't paste the output of these commands anywhere. To stop updates: `Invoke-RestMethod -Method Post "$hook/deleteWebhook"`.

## Check the audit log

Every change is an event in a hash chain: each event's hash covers its content and the hash of the event before it.

```
just verify-audit                       # the database in DATABASE_URL
just verify-audit TEST_DATABASE_URL     # another one, by variable name
```

It only reads. It prints `OK` with the number of chains and events, or the first broken link and exits with an error:

```
BROKEN: chain period:1:2026-11, event 2 (MATCH_RUN)
  its content no longer gives its stored hash (it was edited)
1 of 23 chains broken (41 events checked)
```

For one chain of a sample business, over the API (no sign-in; limited per hour):

```
GET /api/audit/verify?chain=period:1:2026-11
{"chain": "period:1:2026-11", "ok": true, "events": 4}
```

When broken, `ok` is `false` and `firstBreak` gives the event's number, type and reason.

## Tamper demo (about two minutes)

Shows that editing one record behind the app's back is caught, at exactly that record. It runs on a **throwaway SQLite file**; `just audit-tamper` refuses any other database.

In PowerShell, from the repository root:

1. Point this terminal at a new file (it is created in `backend/`). This wins over `.env`.

   ```
   $env:DATABASE_URL = "sqlite:///tamper-demo.db"
   ```

2. Load the synthetic sample business and check it. Expect `OK`.

   ```
   just demo-load-dev
   just verify-audit
   ```

   Check that the output says `(sqlite)`.

3. Start the API in a second window (it keeps the same setting) and open the chain. Expect `"ok": true`.

   ```
   Start-Process pwsh -ArgumentList "-NoExit", "-Command", "just dev"
   ```

   <http://localhost:8000/api/audit/verify?chain=period:1:2026-11>

4. Edit one event directly in the database, as someone with database access might.

   ```
   just audit-tamper
   ```

   It says which event it edited.

5. Check again. Both now name that event.

   ```
   just verify-audit
   ```

   Refresh the browser: `"ok": false`, with `firstBreak.seq` equal to the edited event.

6. Clean up: close the API window, then

   ```
   Remove-Item backend/tamper-demo.db
   Remove-Item Env:DATABASE_URL
   ```

### What to say, and what not to

- On Postgres, database triggers also reject the edit itself. The hash chain is what catches it if someone gets past them.
- It catches an edited event, a rewritten hash and an event removed from the middle of a chain.
- It does **not** catch events removed from the end of a chain, or a whole chain rewritten from the edited event onwards. That would need the latest hashes to be kept somewhere outside the database, which we do not do.
