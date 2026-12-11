# API guide

The full schema is [openapi.json](openapi.json). A running API also serves it at `/openapi.json`, with interactive docs at `/docs`.

Re-export it after changing a route or API model (from the repository root):

```
uv run --directory backend python -c "import json,pathlib; from app.main import app; pathlib.Path('../docs/backend/openapi.json').write_text(json.dumps(app.openapi(),indent=2,ensure_ascii=False)+'\n','utf-8',newline='\n')"
```

## Who is calling

There is no real sign-in. See [permissions.md](../permissions.md) for the full table.

| Caller | Sends |
|---|---|
| A person of a **sample** business | `X-Person-Id: ramesh` (a person slug) |
| The daily trigger | `Authorization: Bearer <AGENT_RUN_TOKEN>` |
| A supplier | the token inside their link |
| Telegram | the `X-Telegram-Bot-Api-Secret-Token` header |

`as_of=YYYY-MM-DD` picks the story date on routes that take it.

## Endpoints

### Documents (take `client_id`)

| Method and path | Does |
|---|---|
| `POST /documents` | Store originals. 5 MB per file; the batch is all or nothing |
| `GET /documents` | List |
| `GET /documents/{document_id}` | One |
| `GET /documents/{document_id}/file` | The original, SHA-256 re-checked |
| `POST /documents/{document_id}/process` | Read and check it in the background (202) |
| `GET /documents/{document_id}/results` | Status, fields, rule results |
| `GET /documents/{document_id}/extractions` | Every extraction version |
| `GET /bill-images/{token}` | An image by signed, short-lived link (no `client_id`, no header) |

### The screens

| Method and path | Does |
|---|---|
| `GET /api/me`, `PUT /api/me/prefs` | Who am I; language |
| `GET /api/businesses/{business_id}/snapshot` | Everything the screens show, as of a date |
| `GET /api/cases/{case_id}` | One case |
| `GET /api/decisions/{decision_id}` | "Why?" for one step |
| `GET /decision-cards/{decision_id}` | The raw Decision Card |
| `POST /api/businesses/{business_id}/actions` | Anything a person decides (approve, skip, sign off…) |
| `POST /api/businesses/{business_id}/ask` | Ask Kaaval |
| `POST /api/businesses/{business_id}/imports?kind=…&period=yyyy-mm` | Import a government or sales file (bookkeeper) |
| `GET /api/businesses/{business_id}/figures/{period}/trace` | Where each figure comes from |
| `POST /api/businesses/{business_id}/demo/reset` | Fresh copy of the sample business |

### Suppliers

| Method and path | Does |
|---|---|
| `GET /api/cases/{case_id}/supplier-link` | Make a signed link (owner) |
| `GET /api/supplier-responses/{token}` | What the supplier sees |
| `POST /api/supplier-responses/{token}` | The supplier's reply |

### Agents, channels, checks

| Method and path | Does |
|---|---|
| `GET /api/agents` | The agent registry |
| `POST /api/agent-runs/tick` | Run what is due today (run token) |
| `POST /api/businesses/{business_id}/runs` | Run everything due by `as_of` (run token) |
| `GET /api/me/channels` | Connected chats |
| `POST /api/me/channels/telegram/link` | One-time connect code |
| `DELETE /api/me/channels/{channel}` | Disconnect |
| `POST /api/channels/telegram/webhook` | Telegram's updates. Left out of openapi.json on purpose |
| `POST /api/gstin/check` | Check a GSTIN |
| `GET /api/audit/verify?chain=…` | Is one audit chain intact (sample businesses) |
| `GET /health`, `GET /health/deep` | Process up; database, schema and settings |

### Not built yet

`GET /passports`, `GET /passports/{ref}`, `GET /passports/{ref}/lineage` and `GET /passports/{ref}/approvals` answer **501**. They are in the schema so the response shapes are visible.

## Try it locally

With `just dev` running and the sample loaded:

```
curl.exe http://localhost:8000/api/businesses/sri-murugan/snapshot -H "X-Person-Id: ramesh"
```

Over an hourly limit the API answers 429 with `Retry-After`.
