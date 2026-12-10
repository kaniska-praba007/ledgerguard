# Mock v3 snapshots (read-only fixtures)

`snapshot-<date>.json` is the mock's own `buildSnapshot(initialState, date)` output for each demo
date, exported from `web/src/lib/mock/story/snapshot.ts` at commit ab8e4b7 (P3; no taps recorded).
Exported with Node's built-in type stripping from a scratch copy; nothing in `web/` was changed.
SYNTHETIC: Sri Murugan Stores & Hardwares sample business.

`tests/test_s2_contract.py` checks that the API models round-trip these byte-for-byte. Re-export
them when `types.ts` or the mock story changes.
