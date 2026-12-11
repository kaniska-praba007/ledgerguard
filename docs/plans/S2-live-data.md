# S2-live-data plan

Lane: A + B · Author: Claude Code · Date: 2026-12-11

## PR 9: live data validation (approved 11 Dec, with conditions)

**Goal.** Confirm a GSTIN against a provider and ship official reference data, with every answer
labelled `live`, `test` or `offline`. A lookup is evidence for a person: it never changes a rule
result, a figure or a case, and never says anything about ITC.

### Sources checked on 2026-12-11

| Source | Found | PR 9 |
|---|---|---|
| [Sandbox Search GSTIN](https://developer.sandbox.co.in/api-reference/gst/compliance/endpoints/public/search_gstin) | `POST /authenticate` with key and secret (token lasts 24 h), then `POST /gst/compliance/public/gstin/search`. Returns `lgnm`, `tradeNam`, `sts`, `pradr.addr.stcd`. The [test host](https://developer.sandbox.co.in/guides/developer-resources/test_environment) answers only its saved examples; anything else is 404 | Build |
| [State codes](https://einvoice1.gst.gov.in/Others/MasterCodes) | Official table, already in `gst.state_codes` v1 with URL, date and hash | Reuse, no second copy |
| HSN/SAC master | The [GST portal guide](https://tutorial.gst.gov.in/userguide/taxpayersdashboard/Search_HSN_SAC_Tax_Rates_manual.htm) names a "Download HSN Directory in Excel Format" link. The page holding it needs JavaScript, so the file is **not yet verified** | Needs the file downloaded by hand |
| [Pincode directory](https://data.gov.in/resource/all-india-pincode-directory-till-last-month) | data.gov.in answered 403, so file, date and licence text are **not yet verified** | Needs the file downloaded by hand |
| E-invoice QR verification key | NIC publishes a *sandbox* key behind a login. No production key found on NIC or GSTN pages. A private IRP (IRIS) lists its own, [marked valid up to 20-06-2026](https://einvoice6.gst.gov.in/content/public-keys/) | **Follow-up, not built** |

### Design
- **Port** (`backend/app/gstin_verify/`, new folder): `verify(gstin) -> GstinCheck` with source,
  provider, checked-at, outcome (`FOUND`, `NOT_FOUND`, `NOT_CHECKED` + reason), legal name, trade
  name, registration status, state code and name.
- **Adapters.** `offline`: the existing format and checksum code; state from the prefix; no name or
  status. `sandbox`: labelled `test`. `live`: the provider you name, key `GSTIN_PROVIDER_KEY`.
  Any missing key, error or timeout falls back to `offline` with the reason.
- **Synthetic guard**, before the live adapter: refused for a sample business, and for any GSTIN in
  a checked-in list of our synthetic ones. A test fails if a GSTIN in `data/synthetic` or the web
  mocks is missing from the list. `AGENT_KILL_SWITCH` is left alone: this is not a model call.
- **Cache:** append-only table `gstin_checks`, one row per lookup, reused only for the same GSTIN
  and source. Errors are not cached. Maximum age lives in a new `ops.gstin_verification` pack
  (DESIGN_CHOICE; 30 days, ASSUMED).
- **Onboarding:** returns legal name, state and status for the owner to confirm. Nothing is written
  to `clients` in this PR.
- **Supplier re-check:** after an uploaded bill is processed, if the supplier GSTIN fails its check
  or is not in `suppliers`. A failing check character is still sent (our algorithm is UNVERIFIED);
  a wrong length or character set is not.
- **Datasets:** `data/reference/<name>/v<N>/` with the data file and a `manifest.yaml` (source URL,
  fetched date, SHA-256, licence, status). The loader refuses a hash mismatch. Lookups only; no new
  rules use them yet.

### Conditions of the approval (these win over the design above)
- **9.0, its own PR first:** `POST /api/gstin/check`, models in `backend/app/api/models/gstin.py`.
  `story.py` and `types.ts` untouched; the frontend uses the generated `api-types.ts`.
- **No free lookup proxy:** a signed-in person only (the demo header for sample businesses), a
  per-person rate limit, cache first, and every live call counted against a daily cap from the
  environment. 9.0 answers offline only; cache and cap arrive with the providers in 9a.
- **Real GSTINs:** only with `GSTIN_PROVIDER=live`, and only the person's own GSTIN at onboarding
  or a supplier GSTIN on a bill they uploaded. A one-line consent is shown first and recorded with
  who and when. Stored: legal name, trade name, State, status, source, date (and the GSTIN they
  belong to); deleted with the business. No real GSTIN or real response in the repo.
- **Provider:** not chosen yet. Its specific code stays in one file; built against synthetic
  fixtures shaped like the real response.
- **Datasets:** originals in `C:\dev\datasets\`, never in git. Commit a trimmed, versioned copy
  (HSN code and description; pincode, district and State) with source URL, download date and the
  original's SHA-256. Used for HSN descriptions on bill lines, and to check that the State of an
  onboarding address matches the GSTIN's State code.
- E-invoice QR stays a follow-up.

### Steps (each with its tests)
1. Port, offline adapter, synthetic guard. `test_ns10_offline_check_has_no_legal_name`,
   `test_synthetic_gstin_never_reaches_live`.
2. Sandbox adapter on fixtures: found, cancelled, not found, 404, 422, 429, timeout.
3. Live adapter, once the provider is named and its docs read.
4. Dataset loader and the trimmed HSN and pincode files.
5. Done first, as 9.0: endpoint and models.
6. Supplier re-check hook in `pipeline.py` / `processing.py`.
7. `.env.example` (`GSTIN_PROVIDER` = offline | sandbox | live, `GSTIN_SANDBOX_API_KEY`,
   `GSTIN_SANDBOX_API_SECRET`, `GSTIN_PROVIDER_KEY`, `GSTIN_LIVE_SMOKE_GSTIN`) and
   `just gstin-live` (opt-in, skipped in CI, prints source and outcome only).
8. Last: migration and cache. Rebase on `origin/main` after PR 5 and 6, then set `down_revision`.

CI uses fixtures only, written from the documented response shape with synthetic values. No real
taxpayer's response is committed.

### Out of scope
Snapshot, actions, cases, supplier page, learning code. Showing results in the web app (lane C,
must show the live/test/offline label). GSTR-2B fetch. QR signature verification.

### Risks / open questions
- A live lookup sends and stores a **real** GSTIN and legal name, an exception to "synthetic data
  only". Proposed: off unless `GSTIN_PROVIDER=live`, and no addresses stored.
- The other session is editing `.env.example`, `main.py` and `ratelimit.py`, which PR 9 also needs;
  expect small conflicts at rebase.
- Sandbox pricing and its terms on storing results were not on the pages read.
- The deployed image must include `data/reference/` before anything uses it there (lane C).

### As built in 9a
- Port, offline, Sandbox (test host only) and live adapters in `backend/app/gstin_verify/`. The
  provider-specific part is `live_provider.py`; its request and response shape is ASSUMED until a
  provider is chosen, and it needs `GSTIN_PROVIDER_URL` as well as the key.
- No automatic re-check after processing a bill: a live lookup needs the person's consent first, so
  a supplier re-check is the person asking through the endpoint (`supplier_on_bill`).
- The demo header signs in sample businesses only, and sample data never goes live, so **no live
  lookup can happen through the API until real sign-in exists.** Tests and `just gstin-live` cover it.
- "Deleted with the business" is a cascading foreign key. The app has no way to delete a business yet.
- Datasets: `data/reference/hsn_sac/v1`, `data/reference/pincodes/v1`; lookups in
  `backend/app/reference.py`. Not copied into the Docker image until something calls them (lane C).

### Follow-ups
- **9b (approved 11 Dec 2026).** Done: optional `pincode` on `GstinCheckIn` with `addressMatches`
  on `GstinCheckOut`, `hsn_descriptions` on `ExtractionOut`, the datasets in the Docker image, and
  a live cap that defaults to 5 a day; and the providers: Sandbox first (`key_live` key: live,
  otherwise test), gstinapi.in as fallback (`GSTIN_FALLBACK_PROVIDER_KEY`), then offline. No call
  to either has been made with a real key. The consent line (`ops.gstin_verification` v2) names
  the services; a live lookup is only for the business's own GSTIN or a supplier's on an uploaded
  bill; each check is a `GSTIN_CHECKED` audit event naming the service that answered.
- E-invoice signed-QR verification, once NIC or GSTN publishes a production key.

