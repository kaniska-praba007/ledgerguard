# Main flows

## Upload → read → rules → Decision Card

Code: `api/routes.py`, `uploads.py`, `processing.py`, `pipeline.py`, `agents/document.py`.

```mermaid
sequenceDiagram
    actor P as Person (web)
    participant A as API
    participant D as Database
    participant B as Background task
    participant R as AgentRuntime.run_document
    participant M as Gemini
    participant V as Rules + verifier

    P->>A: POST /documents?client_id=…
    A->>D: original + SHA-256, DOCUMENT_UPLOADED event
    A-->>P: 201
    P->>A: POST /documents/{id}/process?client_id=…
    alt kill switch on or daily limit reached
        A->>D: PROCESSING_WAITING
        A-->>P: 202 WAITING
    else
        A->>D: PROCESSING_STARTED
        A-->>P: 202 PROCESSING
        A->>B: start
        B->>D: read original (SHA-256 re-checked)
        B->>R: DocumentRequest (no database handle)
        R->>M: classify, extract, second pass if unsure
        R-->>B: extraction + Decision Card
        B->>V: re-run the rules, verify the card
        alt card fails
            B->>D: roll back, keep only CARD_REJECTED
        else card passes
            B->>D: card, extraction, rule results, audit events (one transaction)
        end
        B->>D: model_calls rows
    end
    P->>A: GET /documents/{id}/results?client_id=… (poll)
    A-->>P: status, fields, rule results, decision_id
```

## The monthly agent loop

Code: `agents/loop.py`, `agents/month_steps.py`, `agents/orchestrator.py`. Dates of the runs come from the `ops.agent_schedule` pack.

Runs start from `POST /api/agent-runs/tick` or `POST /api/businesses/{business_id}/runs` (both need `AGENT_RUN_TOKEN`), or, for sample businesses in `DEMO_MODE`, from reading the snapshot for a date. No workflow in this repository calls the tick on a schedule yet.

```mermaid
sequenceDiagram
    participant T as Trigger (token, or demo read)
    participant L as Loop (run_up_to)
    participant S as Month step (rules)
    participant O as Orchestrator
    participant R as AgentRuntime
    participant D as Database

    T->>L: run everything due by this date
    loop each due run, in date order
        L->>D: already in agent_runs?
        alt not yet run
            L->>S: IMS check, chase, cut-off, GSTR-2B, deposit, closure, or import check
            S->>S: rules decide what to do
            S->>O: StepTask (action already decided)
            O->>O: kill switch, language, budget
            opt a model may be asked (up to 2 attempts)
                O->>R: copy of the task + read-only tools
                R-->>O: card + words
                O->>O: verify against the original task
            end
            O->>O: not accepted: standard wording
            O-->>S: outcome (inform / apply / propose)
            S->>D: card, model_calls, audit events, pending approval for L2
            L->>D: one agent_runs row
        end
    end
```

A run that needs a file that has not arrived is stored as waiting and runs when the file is imported. With the kill switch on, the run writes one card saying it is paused.

## An L2 approval

Anything that leaves the app or changes the books is only ever a proposal. Code: `passports/actions.py`; who may do what comes from the `ops.approver_matrix` pack.

```mermaid
sequenceDiagram
    actor P as Owner / bookkeeper / CA
    participant A as API
    participant X as actions.perform
    participant D as Database

    Note over D: the loop stored a proposal with a PENDING approval
    P->>A: GET /api/businesses/{business_id}/snapshot
    A-->>P: proposals, each with approver roles
    P->>A: POST /api/businesses/{business_id}/actions (proposal_approved)
    A->>X: who, business date, time
    X->>D: lock the business
    alt role not allowed
        X-->>P: 403, nothing changed
    else state does not allow it
        X-->>P: 409, nothing changed
    else
        X->>D: approval = APPROVED, with user and time
        X->>D: ACTION_RECORDED audit event
        A-->>P: new snapshot + who and when
    end
    Note over P: LedgerGuard sends nothing. The person sends the message, then records message_sent
```

## Telegram

Code: `api/channel_routes.py`, `channels/telegram.py`, `channels/bot.py`.

```mermaid
sequenceDiagram
    actor P as Person
    participant W as Web app
    participant A as API
    participant T as Telegram
    participant B as Bot (background)
    participant D as Database

    P->>W: Connect Telegram
    W->>A: POST /api/me/channels/telegram/link
    A->>D: one-time code (only its SHA-256)
    A-->>W: deep link
    P->>T: open link: /start code
    T->>A: POST /api/channels/telegram/webhook + secret header
    A->>A: check the secret, parse
    A-->>T: 200 at once
    A->>B: handle_update
    B->>D: update id seen before? then stop
    B->>D: link chat to person

    P->>T: a command, a button press or a bill photo
    T->>A: webhook
    A->>B: handle_update
    alt chat not linked
        B->>T: "link first"
    else read: /numbers /needs /bills /why /ask
        B->>D: run due demo steps, build the snapshot
        B->>T: reply
    else button
        B->>D: actions.perform (same checks as the web)
        B->>T: confirmation
    else file
        B->>D: store_upload, then the same pipeline as the web
        B->>T: check results
    end
```

## Ask Kaaval

Code: `passports/ask.py`. L0: it never changes a case, a proposal or the books.

```mermaid
sequenceDiagram
    actor P as Person
    participant A as API or bot
    participant K as ask.answer
    participant O as Orchestrator
    participant R as AgentRuntime
    participant D as Database

    P->>A: POST /api/businesses/{business_id}/ask, or /ask in Telegram
    A->>K: question + this business's snapshot
    K->>K: eligibility, legal advice, filing? (ops.ask patterns)
    alt refused
        K-->>P: standard refusal, no model asked
    else
        K->>K: code gathers facts, each with a ref and a ready phrase
        K->>O: explainer step, prompt p-ask-02
        O->>R: question as untrusted data + slot names
        R-->>O: sentence with {slot} names, no figures
        O->>O: verify, then code fills the slots
        K->>D: Decision Card, model_calls
        alt accepted
            K-->>P: sentence + citations
        else
            K-->>P: standard line in the person's language + the facts
        end
    end
```
