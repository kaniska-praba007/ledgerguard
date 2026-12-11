# Runbook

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
