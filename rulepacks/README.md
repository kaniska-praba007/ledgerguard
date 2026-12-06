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
