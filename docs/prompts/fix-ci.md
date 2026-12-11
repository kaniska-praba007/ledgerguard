# Fix CI

```
The CI check <backend | docker | web> failed on PR #<number>.
Read the log with `gh run view <run id> --log-failed`. Reproduce locally if you can
(backend: `just test`, `just lint`; web: `npm.cmd run lint` and `npm.cmd run build` in web/).
Fix the cause. Don't skip, delete or weaken a test or guardrail to get green; if the test is
wrong, tell me why first. Push to the same branch and report the cause in two lines.
```
