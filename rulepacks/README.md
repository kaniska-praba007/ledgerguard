# Rule packs

Regulation is data. One file per pack version: `rulepacks/<domain>/<pack>.v<N>.yaml`. Released versions are never edited.

```yaml
pack: gst.tolerances          # unique pack ID
version: 1
supersedes: null
effective_from: "2017-07-01"  # valid time: from the source, or our choice for DESIGN_CHOICE (quote dates: YAML would parse them as date objects)
released_at: "2026-12-06"      # system time: date this version was released into the repo (= learned_at)
effective_to: null
status: DESIGN_CHOICE         # UNVERIFIED | VERIFIED | DESIGN_CHOICE
source:
  url: null
  citation: null
  fetched_at: null
  sha256: null
verified_by: null             # "Name, CA — YYYY-MM-DD" when VERIFIED
value: {}
golden_tests: []
```

Starter packs to create on Day 1 (lane B): `gst.tolerances` (DESIGN_CHOICE), `gst.state_codes` (UNVERIFIED), `gst.gstin_format` (UNVERIFIED), `gst.tax_rates_demo` (UNVERIFIED, demo HSN subset), `gst.timing_windows` (UNVERIFIED), `gst.banned_phrases` (DESIGN_CHOICE).

## Loader rules (`backend/app/rules/packs.py`)
The app validates every pack at startup and refuses to start on any problem.
- File name must be `<pack>.v<version>.yaml`. Versions run 1..N with no gap; v1 has `supersedes: null`, vN has `supersedes: N-1`.
- `effective_to` is inclusive; null means "until superseded". A new version must start after its predecessor starts, and after the predecessor's `effective_to` if set, so a released version is never edited when its successor is added.
- `released_at` (system time) is the pack's `learned_at`.
- **Which date picks the version** (`resolve(pack_id, on_date, evaluated_on=None)`): regulatory packs (`UNVERIFIED`, `VERIFIED`) resolve by the invoice or tax-period date (`on_date`). `DESIGN_CHOICE` packs are our own settings, not law, so they resolve by the evaluation date (`evaluated_on`, default today UTC) and ignore the invoice date. A pack never mixes `DESIGN_CHOICE` with regulatory versions. We do not back-date a new DESIGN_CHOICE version.
- Dates must be quoted strings. `value` may not contain floats: write decimals as quoted strings (`"0.80"`).
- `golden_tests` lists files in `backend/tests/rulepacks/`: `cases: [{name, get: "dotted.path", equals | contains | length}]`, run at load time. Use the source's own worked examples where they exist.
- `RULEPACKS_DIR` (optional env var) points the loader at another folder.

A released file is never edited: add the next version, then run `just pack-manifest` and commit `manifest.sha256`. The build fails otherwise.
