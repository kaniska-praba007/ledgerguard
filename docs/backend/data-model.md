# Data model

From `backend/app/db/models.py`. Money is `Decimal` (Numeric 18,2). Main columns only.

```mermaid
erDiagram
    clients ||--o{ users : has
    clients ||--o{ suppliers : has
    clients ||--o{ documents : owns
    clients ||--o{ passports : has
    clients ||--o{ audit_events : "chain per case or period"
    clients ||--o{ import_batches : imports
    clients ||--o{ matches : has
    clients ||--o{ ca_flags : has
    clients ||--o{ agent_runs : has
    clients ||--o{ model_calls : "spends on"
    clients ||--o{ gstin_lookups : requests
    clients ||--o{ learned_rules : "agreed to"

    users |o--o{ documents : uploads
    users |o--o{ approvals : approves
    users |o--o{ passports : closes
    users ||--o{ gstin_lookups : "asked by"
    users |o--o{ import_batches : receives
    users |o--o{ ca_flags : raises
    users |o--o{ learned_rules : accepts

    documents ||--o{ extractions : "read into (versioned)"
    documents ||--o{ document_fingerprints : has
    documents ||--o{ passport_documents : ""
    passports ||--o{ passport_documents : "evidence"
    documents ||--o{ matches : ""
    documents |o--o{ ca_flags : about

    extractions ||--o{ rule_results : "checked by"
    extractions ||--o{ matches : used
    decision_cards |o--o{ extractions : explains
    passports |o--o{ rule_results : ""
    passports |o--o{ decision_cards : ""
    passports ||--o{ approvals : needs
    decision_cards |o--o{ approvals : "OK is for"

    import_batches ||--o{ return_records : contains
    import_batches ||--o{ sales_records : contains
    return_records ||--o{ matches : "paired in"

    clients {
        int id PK
        string slug
        bool is_sample
        string name
        string gstin
        string sample_of
        datetime retired_at
    }
    users {
        int id PK
        int client_id FK
        string role
        string slug
        string lang
    }
    suppliers {
        int id PK
        int client_id FK
        string gstin
        string name
    }
    documents {
        int id PK
        int client_id FK
        string sha256
        string mime
        bytes content
        string channel
        date received_on
    }
    originals {
        string sha256 PK
        bytes content
    }
    document_fingerprints {
        int id PK
        int document_id FK
        string kind
        string value
    }
    extractions {
        int id PK
        int document_id FK
        int version
        string doc_type
        json fields
        string decision_card_id FK
    }
    rule_results {
        int id PK
        int extraction_id FK
        int passport_id FK
        string rule_id
        string status
        string pack_id
        int pack_version
        date valid_date
        datetime learned_at
    }
    decision_cards {
        string decision_id PK
        int passport_id FK
        string agent
        json card
        bool verifier_ok
    }
    passports {
        int id PK
        string ref
        int client_id FK
        string type
        string state
        int version
        int closed_by FK
        datetime closed_at
    }
    passport_documents {
        int passport_id PK
        int document_id PK
        string role
    }
    approvals {
        int id PK
        int passport_id FK
        string decision_id FK
        string action_type
        string status
        int approved_by FK
        datetime approved_at
    }
    audit_events {
        int id PK
        string chain_id
        int seq
        int client_id FK
        string event_type
        json payload
        string prev_hash
        string hash
    }
    import_batches {
        int id PK
        int client_id FK
        string kind
        string period
        string sha256
    }
    return_records {
        int id PK
        int batch_id FK
        string supplier_gstin
        string invoice_no
        decimal taxable
    }
    sales_records {
        int id PK
        int batch_id FK
        string period
        decimal taxable
    }
    matches {
        int id PK
        int client_id FK
        int return_record_id FK
        int document_id FK
        int extraction_id FK
        string tier
    }
    ca_flags {
        int id PK
        int client_id FK
        int document_id FK
        string title
        decimal amount
    }
    agent_runs {
        int id PK
        int client_id FK
        string period
        string kind
        string trigger_ref
        string status
    }
    model_calls {
        int id PK
        int client_id FK
        string run_kind
        string agent_id
        string prompt_id
        string model
        int tokens_in
        int tokens_out
        decimal cost_usd
        string outcome
    }
    gstin_lookups {
        int id PK
        int client_id FK
        string gstin
        string source
        string consent_id
        int requested_by FK
    }
    learned_rules {
        int id PK
        int client_id FK
        string rule_key
        int version
        string status
        string decision_id
    }
```

## Chat channel tables

These have no foreign keys: people are named by slug, so a link survives a demo reset.

```mermaid
erDiagram
    channel_links {
        int id PK
        string channel
        string chat_id
        string business_id
        string person_id
        string event
    }
    link_codes {
        int id PK
        string code_sha256
        string business_id
        string person_id
        datetime expires_at
        datetime used_at
    }
    channel_chats {
        string channel PK
        string chat_id PK
        date demo_day
        json listed
    }
    channel_updates {
        string channel PK
        string update_id PK
    }
    channel_outbox {
        string channel PK
        string chat_id PK
        string dedupe_key PK
    }
    channel_buttons {
        string id PK
        string channel
        string chat_id
        json data
    }
```

## Rules the tables enforce

- **Append-only** (ORM refuses update and delete): `documents`, `document_fingerprints`, `extractions`, `decision_cards`, `audit_events`, `import_batches`, `return_records`, `sales_records`, `matches`, `originals`, `agent_runs`, `model_calls`, `channel_links`. Postgres triggers added by the migrations guard the original data as well. `learned_rules` adds a version instead of editing.
- A passport can be `CLOSED` only with a reason, a user and a time.
- An approval can be `APPROVED` only with a user and a time.
- A live GSTIN lookup needs a consent id.
