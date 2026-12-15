# Who may call what

**There is no real sign-in yet.** A person is chosen with the demo header `X-Person-Id`, and it is accepted **only for sample businesses**, whose data is synthetic. Every route that reads or writes a business's documents, extractions, results, passports or Decision Cards answers **403 for a business that is not a sample**, whatever is sent, until real sign-in exists. The header is not a password: anyone who knows a sample person's id can act as them, so no real data may go into a sample business.

`backend/tests/test_pr11_permissions.py` calls every route as every caller below and compares the answer with this table. A route without a row fails the build.

## Callers

| Column | What it sends |
|---|---|
| owner, bookkeeper, ca, family | `X-Person-Id` of that person of the sample business |
| supplier link | only the token from a supplier's link |
| anonymous | nothing |
| non-sample | `X-Person-Id` of the owner of a real business, aiming at that business |
| run token | `Authorization: Bearer $AGENT_RUN_TOKEN` (the daily trigger; a server secret) |
| webhook secret | the secret header Telegram sends |

## Answers

`200`, `201`, `202`: served. `401`: no one this route accepts. `403`: refused for this caller or this business. `404`: looks absent. `422`: allowed in, and the test's empty file was then rejected. `501`: allowed in, but not built yet.

Routes that name no business answer `401` to a real business's person, because the header names nobody they accept.

| Route | owner | bookkeeper | ca | family | supplier link | anonymous | non-sample | run token | webhook secret |
|---|---|---|---|---|---|---|---|---|---|
| `POST /documents/{document_id}/process` | 202 | 202 | 202 | 202 | 401 | 401 | 403 | 401 | 401 |
| `POST /documents` | 201 | 201 | 201 | 201 | 401 | 401 | 403 | 401 | 401 |
| `GET /documents/{document_id}/extractions` | 200 | 200 | 200 | 200 | 401 | 401 | 403 | 401 | 401 |
| `GET /bill-images/{token}` | 200 | 200 | 200 | 200 | 404 | 404 | 403 | 404 | 404 |
| `GET /documents/{document_id}/file` | 200 | 200 | 200 | 200 | 401 | 401 | 403 | 401 | 401 |
| `GET /documents/{document_id}/results` | 404 | 404 | 404 | 404 | 401 | 401 | 403 | 401 | 401 |
| `GET /documents/{document_id}` | 200 | 200 | 200 | 200 | 401 | 401 | 403 | 401 | 401 |
| `GET /documents` | 200 | 200 | 200 | 200 | 401 | 401 | 403 | 401 | 401 |
| `GET /passports/{ref}/approvals` | 501 | 501 | 501 | 501 | 401 | 401 | 403 | 401 | 401 |
| `GET /passports/{ref}/lineage` | 501 | 501 | 501 | 501 | 401 | 401 | 403 | 401 | 401 |
| `GET /passports/{ref}` | 501 | 501 | 501 | 501 | 401 | 401 | 403 | 401 | 401 |
| `GET /passports` | 501 | 501 | 501 | 501 | 401 | 401 | 401 | 401 | 401 |
| `GET /decision-cards/{decision_id}` | 200 | 200 | 200 | 200 | 401 | 401 | 403 | 401 | 401 |
| `POST /api/agent-runs/tick` | 401 | 401 | 401 | 401 | 401 | 401 | 401 | 200 | 401 |
| `POST /api/businesses/{business_id}/actions` | 200 | 403 | 403 | 403 | 401 | 401 | 403 | 401 | 401 |
| `POST /api/businesses/{business_id}/ask` | 200 | 200 | 200 | 200 | 401 | 401 | 403 | 401 | 401 |
| `POST /api/businesses/{business_id}/ask/stream` | 200 | 200 | 200 | 200 | 401 | 401 | 403 | 401 | 401 |
| `POST /api/voice/transcribe` | 200 | 200 | 200 | 200 | 401 | 401 | 401 | 401 | 401 |
| `POST /api/voice/synthesize` | 200 | 200 | 200 | 200 | 401 | 401 | 401 | 401 | 401 |
| `POST /api/businesses/{business_id}/demo/reset` | 200 | 200 | 200 | 200 | 401 | 401 | 403 | 401 | 401 |
| `POST /api/businesses/{business_id}/imports` | 403 | 422 | 403 | 403 | 401 | 401 | 403 | 401 | 401 |
| `POST /api/businesses/{business_id}/runs` | 401 | 401 | 401 | 401 | 401 | 401 | 401 | 200 | 401 |
| `POST /api/channels/telegram/webhook` | 401 | 401 | 401 | 401 | 401 | 401 | 401 | 401 | 200 |
| `POST /api/gstin/check` | 200 | 200 | 200 | 200 | 401 | 401 | 403 | 401 | 401 |
| `POST /api/me/channels/telegram/link` | 200 | 200 | 200 | 200 | 401 | 401 | 401 | 401 | 401 |
| `POST /api/supplier-responses/{token}` | 404 | 404 | 404 | 404 | 200 | 404 | 403 | 404 | 404 |
| `GET /api/agents` | 200 | 200 | 200 | 200 | 200 | 200 | 200 | 200 | 200 |
| `GET /api/audit/verify` | 200 | 200 | 200 | 200 | 200 | 200 | 404 | 200 | 200 |
| `GET /api/businesses/{business_id}/figures/{period}/trace` | 200 | 200 | 200 | 200 | 401 | 401 | 403 | 401 | 401 |
| `GET /api/businesses/{business_id}/snapshot` | 200 | 200 | 200 | 200 | 401 | 401 | 403 | 401 | 401 |
| `GET /api/cases/{case_id}/supplier-link` | 200 | 403 | 403 | 403 | 401 | 401 | 401 | 401 | 401 |
| `GET /api/cases/{case_id}` | 200 | 200 | 200 | 200 | 401 | 401 | 401 | 401 | 401 |
| `GET /api/decisions/{decision_id}` | 200 | 200 | 200 | 200 | 401 | 401 | 403 | 401 | 401 |
| `GET /api/me/channels` | 200 | 200 | 200 | 200 | 401 | 401 | 401 | 401 | 401 |
| `PUT /api/me/prefs` | 200 | 200 | 200 | 200 | 401 | 401 | 401 | 401 | 401 |
| `GET /api/me` | 200 | 200 | 200 | 200 | 401 | 401 | 401 | 401 | 401 |
| `GET /api/supplier-responses/{token}` | 404 | 404 | 404 | 404 | 200 | 404 | 403 | 404 | 404 |
| `DELETE /api/me/channels/{channel}` | 200 | 200 | 200 | 200 | 401 | 401 | 401 | 401 | 401 |
| `GET /health/deep` | 200 | 200 | 200 | 200 | 200 | 200 | 200 | 200 | 200 |
| `GET /health` | 200 | 200 | 200 | 200 | 200 | 200 | 200 | 200 | 200 |

## Bill image links

An uploaded bill's `imageUrl` in the snapshot is `/bill-images/<token>`, so a browser `<img>` can load it without a header. The token is signed with `SUPPLIER_LINK_SECRET`, names one document of one business, and stops working after 15 to 30 minutes (410; reload the snapshot). No header is read: in the table, the people and the non-sample owner hold a valid link, the others do not. Anyone who is given a link can open that one image until it expires.

## Open on purpose

- `/health`, `/health/deep`: no business data. The deep one gives versions and yes/no only.
- `GET /api/agents`: the agent registry, the same for everyone.
- `GET /api/audit/verify`: whether one audit chain of a **sample** business is intact, and its number of events. No payload, actor or hash. Any other chain answers 404. Rate limited.

## Not covered by a person's header

- **Run token:** the two agent-run routes work for any business, real ones included. The token is a server secret held by the daily trigger, not by a user.
- **Telegram:** a chat is linked from a signed-in sample person, and uploads through it are accepted only while that business is a sample.
