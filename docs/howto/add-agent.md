# Add an agent

Agents are config: `backend/app/agents/registry/agents.v<N>.yaml`, validated by `schemas/agent_registry.schema.json`. The highest version is in force.

1. Copy the latest file to `agents.v<N+1>.yaml`; set `version`, `supersedes` and `released_at`. Never edit a released file.
2. Add the agent:

| Field | Meaning |
|---|---|
| `id`, `name`, `job` | Who it is |
| `card_agent` | `DOCUMENT`, `EXCEPTION`, `RESOLUTION` or `WATCHER`. Picks the runtime method |
| `max_level` | `L0`, `L1` or `L2`. L3 cannot be written |
| `tools` | Names from `backend/app/agents/tools.py`, none above `max_level` |
| `actions` | From `backend/app/agents/policy.py`, none above `max_level`. Must include `NO_ACTION` |
| `prompts` | Prompt ids whose `agent` field is this id |

3. Write its prompts ([add-prompt.md](add-prompt.md)).
4. If it takes part in the monthly loop, add its read tool to `READ_TOOL` in `backend/app/agents/month_steps.py` and call `ctx.step(...)` there. Rules decide the action before the agent is called.
5. A new tool or action type changes the autonomy policy, and an action type is also part of the Decision Card contract in `schemas/`: send that as its own PR.
6. `just test`; if you use Lyzr, `just lyzr-sync` and set the printed `LYZR_AGENT_ID_<ID>`.
