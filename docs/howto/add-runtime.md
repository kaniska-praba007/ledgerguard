# Add a runtime

A runtime only writes words. The port is `AgentRuntime` in `backend/app/runtime/port.py`: a `name` and `run_document`, `run_exception`, `run_resolution`, `run_watcher`.

If it is just a different model provider, you don't need a runtime: add a `TextModel` in `backend/app/agents/textmodel.py`, or set the three `OPENAI_COMPAT_*` variables.

1. The runtime name is part of the Decision Card contract: `model.runtime` in `schemas/decision_card.schema.json` allows only `local` and `lyzr`. Add yours in a separate contract PR first.
2. Create `backend/app/runtime/<name>.py`. Subclass `LocalRuntime` and change only where the model call goes, as `lyzr.py` does.
3. If its data handling is unknown, set `sample_only = True` and an `elsewhere` runtime. It then never sees a real business.
4. Select it in `backend/app/runtime/select.py` (`AGENT_RUNTIME=<name>`), and report it in `_runtime_name()` in `backend/app/api/health_routes.py`.
5. Pass the contract tests (`backend/tests/test_rq17_runtime_contract.py`) and compare the sample month:

```
just test
just conformance-report
```

Do not move any check into the runtime. The verifier, policy, budget, kill switch, fallback wording and audit log stay in `agents/orchestrator.py`.
