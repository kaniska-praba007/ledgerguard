# Creates labels and the build issues on the current GitHub repo.
# Usage (repo root, PowerShell 7): pwsh scripts/create-issues.ps1
# Requires: gh auth login. Safe to re-run for labels; issues will duplicate if re-run.

$labels = @(
  @{ n = "lane:A"; c = "1f77b4"; d = "Agents and runtime" },
  @{ n = "lane:B"; c = "2ca02c"; d = "Rules, data, eval" },
  @{ n = "lane:C"; c = "ff7f0e"; d = "Frontend and deploy" },
  @{ n = "contract"; c = "d62728"; d = "Schema/API contract change" }
)
0..10 | ForEach-Object { $labels += @{ n = "S$_"; c = "6f42c1"; d = "Slice S$_" } }
foreach ($l in $labels) { gh label create $l.n --color $l.c --description $l.d --force | Out-Null }

$issues = @(
  @("S0","C","Repo, CI, Vercel + backend deploy by noon Day 1","S0 exit: live URL, CI green"),
  @("S0","B","Backend scaffold, DB schema, migrations, contracts by 11:00 Day 1","contract; RQ-01, RQ-03"),
  @("S1","B","Rule-pack format, loader, starter packs (K1, K2 storage)","K1, K2; NS-30"),
  @("S1","B","Rules: GSTIN, arithmetic, tax type, duplicate, missing field","NS-10, NS-13; RQ-06"),
  @("S1","A","AgentRuntime port + LocalRuntime + Decision Card writer","K5; RQ-17"),
  @("S1","A","Document agent: classify + extract with confidence (Gemini)","NS-21; RQ-04, RQ-05"),
  @("S1","C","Upload, bill list, passport list (mock then real API)","RQ-01"),
  @("S2","B","2B snapshot importer with IMS field + tiered matcher","NS-02, NS-03, NS-04; RQ-07, RQ-08"),
  @("S2","B","Timing category + expected period","NS-06, NS-07; RQ-10"),
  @("S2","B","Write D2 hold-out set (owner: A or C) - freeze Day 2 18:00","Eval integrity"),
  @("S3","A","Resolution agent (template drafts) + verifier","NS-20, NS-32; RQ-12, RQ-13"),
  @("S3","B","Autonomy levels in tool layer + approver matrix + linter pack","NS-12; K7, RQ-11"),
  @("S3","C","Passport detail, evidence highlight, approvals, 'Why?' panel","RQ-11, K5"),
  @("S4","A","Re-extraction on new evidence + re-validation loop","NS-08, NS-17; RQ-14"),
  @("S4","B","Passport state machine, closure matrix, hash-chained audit, verify-audit","NS-23, NS-29; RQ-09, K6"),
  @("S4","C","Evidence diff view + sign-off","RQ-15"),
  @("S5","B","Eval harness D1-D3 + LLM-only baseline + agent metrics + eval page","RQ-19, RQ-20"),
  @("S6","A","Voice answer: STT, read-back, confirm (Sarvam)","NS-27; RQ-23"),
  @("S6","C","Owner view en/hi/kn + staleness banner + demo-mode reset","RQ-16, K8"),
  @("S7","A","Lyzr adapter behind AgentRuntime + parity test","RQ-17"),
  @("S8","A","Telegram channel adapter (text + voice)","RQ-02"),
  @("S9","B","Simulated watcher + impact scan + as-of replay","NS-26, NS-28; K2-K4"),
  @("S10","C","Day 4 field sessions: script, consent, notes as counts","docs/12 section 8")
)

foreach ($i in $issues) {
  $slice, $lane, $title, $refs = $i
  $body = "Slice: $slice - Lane: $lane`n`nRefs: $refs`n`nExit check: see docs/BUILD_PLAN.md ($slice).`nPlan file: docs/plans/$slice-<topic>.md"
  $lbls = "$slice,lane:$lane"
  if ($refs -like "contract*") { $lbls += ",contract" }
  gh issue create --title "[$slice/$lane] $title" --body $body --label $lbls | Out-Null
  Write-Host "Created: [$slice/$lane] $title"
}
