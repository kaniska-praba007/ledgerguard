# Add a prompt (or change one)

One file per prompt in `backend/app/agents/prompts/`, validated by `schemas/prompt.schema.json`. A released prompt is never edited: a change is a **new id** (`p-why-02` → `p-why-03`).

1. Create `backend/app/agents/prompts/<id>.yaml`. The number ending the id must equal `version`. Copy a close one, such as `p-chase-r1-01.yaml`.
2. Give a `fallback` for every language in `languages` (set `native_review: pending` for wording no native speaker has read), and `eval_cases`, including answers that must be rejected.
3. The model writes slot names such as `{bill_no}`, never values. If a slot must appear, add it to `REQUIRED` in `backend/app/agents/slots.py`.
4. List the id under its agent in a **new** registry file ([add-agent.md](add-agent.md)). The loader rejects a prompt that no agent lists.
5. Point the code that used the old id at the new one: search `backend/app` for it.
6. For an English drafting prompt, add it to `ACTIONS` in `backend/app/scripts/draft_live.py`.
7. `just test`. With model keys, `just draft-live` measures how often real answers fail the checks (it costs model calls and rewrites `docs/eval/draft-live.md`).
8. If you use Lyzr: `just lyzr-sync`.
