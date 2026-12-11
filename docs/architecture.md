# LedgerGuard architecture

The one idea: **rules decide, agents only write the words, and every guardrail sits outside the agent runtime.** So the runtime can be swapped, or can misbehave, without changing what gets decided.

Solid boxes are built. Dashed boxes are planned and not on `main` yet.

```mermaid
flowchart TB
    subgraph channels["Channels"]
        web["Web app<br/>owner, bookkeeper, CA"]
        supplier["Supplier reply API<br/>signed link"]
        telegram["Telegram"]:::planned
        whatsapp["WhatsApp simulator"]:::planned
    end

    api["API (FastAPI)"]

    subgraph core["Decisions: plain code, no model"]
        rules["Rules engine<br/>GST checks, matching, money math"]
        cases["Exception passports<br/>states, approvals, human sign-off"]
    end

    subgraph guard["Guardrails, outside the runtime"]
        gate["Before a call<br/>kill switch, language, budget"]
        orch["Orchestrator<br/>passes copies of the task<br/>and read-only tools"]
        verify["Verifier<br/>schema, allowed action, citations,<br/>numbers, banned wording"]
        policy["Autonomy policy<br/>L2 needs a person; L3 impossible"]
        template["Standard wording<br/>used if the answer fails"]
    end

    subgraph port["AgentRuntime port: writes words only"]
        local["LocalRuntime<br/>(default)"]
        lyzr["LyzrRuntime<br/>sample businesses only"]
    end

    subgraph models["Models"]
        gemini["Gemini"]
        groq["Groq"]
        compat["Any OpenAI-compatible<br/>endpoint"]
        lyzrapi["Lyzr agents"]
    end

    subgraph sources["Data sources"]
        bills["Bills<br/>uploaded originals"]
        gov["GSTR-2B, IMS view, GSTR-1,<br/>sales register (imported files)"]
        packs["Rule packs<br/>versioned, with source and status"]
        gstin["GSTIN lookup<br/>Sandbox, then gstinapi.in,<br/>then offline"]
        ref["HSN/SAC and pincode data<br/>shown to people, no rule uses it"]
    end

    subgraph store["Records"]
        db[("Postgres<br/>originals with SHA-256")]
        audit[("Audit log<br/>hash chain")]
    end

    web --> api
    supplier --> api
    telegram -.-> api
    whatsapp -.-> api

    bills --> api
    gov --> api
    api --> rules
    packs --> rules
    gstin --> api
    ref --> api
    rules --> cases
    cases --> gate
    gate --> orch
    orch -->|task| local
    orch -->|task| lyzr
    local --> gemini
    local --> groq
    local --> compat
    lyzr --> lyzrapi
    local -->|answer| verify
    lyzr -->|answer| verify
    gate -->|not allowed| template
    verify -->|rejected twice| template
    verify -->|passed| policy
    template --> policy
    policy --> cases
    cases --> db
    cases --> audit

    classDef planned stroke-dasharray: 5 5;
```

## One agent step

1. The rules have already decided what to do, for example "ask this supplier about this bill".
2. The orchestrator checks the kill switch, the language setting and the budget.
3. The runtime gets a copy of the task and read-only tools. It has no database and no way to write.
4. The verifier checks the answer against the original task. The card that is stored is built from that task, not taken from the runtime.
5. A rejected or failed answer is replaced by our standard wording, and a rejection is written to the audit log.
6. Anything sent or changed in the books waits for a person, whose name and time are recorded.

Code: `backend/app/agents/orchestrator.py` (the guardrails), `backend/app/runtime/port.py` (the port).

## Channels

The web app is built, and so is the API behind a supplier's signed reply link. Messages to suppliers are drafted by LedgerGuard and sent by the owner, never automatically. Telegram and a WhatsApp simulator are planned behind the same API.

## Data sources

| Source | How it arrives | Note |
|---|---|---|
| Bills | Uploaded; stored unchanged with a SHA-256 | Read by Gemini, then checked by rules |
| GSTR-2B, IMS view, GSTR-1, sales register | Files imported by a person | No connection to the GST portal. Layouts UNVERIFIED |
| Rule packs | `rulepacks/` | Each has a version, dates, source and status |
| GSTIN lookup | Offline checks by default | When on: Sandbox, then gstinapi.in. A real lookup needs consent and has a daily cap |
| HSN/SAC and pincode directories | `data/reference/`, trimmed from official downloads | UNVERIFIED. Shown with bill lines and the GSTIN check; no rule uses it |

All data in this repository is synthetic, apart from the public reference directories.

## Does swapping the runtime change anything?

No decision, approval or audit event: the same month was run on Local, on Lyzr and on a deliberately hostile runtime. See [the conformance report](eval/conformance.md).
