# Contract change with types.ts

```
Read AGENTS.md and CONTRIBUTING.md (contract-drift rule).
Change needed: <field or endpoint, and why>.
Make a PR that contains only the contract:
- Pydantic models in backend/app/api/models/ (or the schema in schemas/)
- the matching change in web/src/lib/story/types.ts, field for field
- a stub or minimal route if needed, with its row in docs/permissions.md
- docs/backend/openapi.json re-exported (command in docs/backend/api.md)
Add optional fields rather than changing existing ones. Run `just test` and `just lint`.
In the PR description give a short summary the frontend can build against: new fields,
types, which are optional, an example response. No behaviour change in this PR.
```
