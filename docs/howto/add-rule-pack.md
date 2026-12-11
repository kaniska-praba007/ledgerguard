# Add a rule pack (or a new version)

Thresholds, rates, tolerances, state codes, timing windows and banned phrases live in `rulepacks/`, never in code. Format and loader rules: [rulepacks/README.md](../../rulepacks/README.md). Schema: `schemas/rule_pack.schema.json`.

1. Create `rulepacks/<gst|ops>/<pack>.v<N>.yaml`. For a change to an existing pack, copy the latest file, use `version: N+1` and `supersedes: N`. **Never edit a released file.**
2. Set the status:
   - `UNVERIFIED`: a regulatory value not yet checked. `source.citation` must name the official source that would settle it.
   - `VERIFIED`: needs `verified_by` (name and date).
   - `DESIGN_CHOICE`: our own setting. Label made-up numbers ASSUMED. Do not back-date `effective_from`.
3. Quote dates and decimals (`"0.80"`). Floats are rejected.
4. Add golden tests in `backend/tests/rulepacks/` and list them under `golden_tests`. They run every time the packs load.
5. Record the fingerprint and test:

```
just pack-manifest
just test
```

6. Commit the pack, its golden file and `rulepacks/manifest.sha256`.

A **new** pack id also needs code that calls `packs.resolve("<pack id>", on_date)`. A bad pack stops the app from starting.
