"""Ask Kaaval: a question about one business, answered from that business's own facts.

1. Eligibility, legal advice and filing are refused here, by word patterns (`ops.ask`), before
   any model is asked.
2. Code gathers the facts from the business's snapshot, in the person's language. Each has a ref
   (the citation) and reads as a phrase with its own label.
3. The Explainer may word an answer around those phrases (named slots; it writes no figure),
   behind the same guardrails as every agent step: kill switch, language setting, token and cost
   cap, verifier, Decision Card. The question reaches it as delimited, untrusted data.
4. No accepted sentence, for whatever reason: the standard line in the person's language, with
   the facts under it. Never English on a Tamil, Kannada or Hindi screen.

It is L0. Nothing here changes a case, a proposal or a book.
"""

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from functools import cache
from pathlib import Path
from typing import Any
from uuid import uuid4

import yaml
from sqlmodel import Session

from app.agents.budget import AgentSettings, RunBudget
from app.agents.month_steps import inr
from app.agents.orchestrator import StepOutcome, run_agent_step
from app.agents.prompts import load_library
from app.agents.record import last_card_hash, record_step, usage_today
from app.api.models import story as m
from app.dates import day_text
from app.db.models import Client
from app.rules.packs import PackRegistry
from app.runtime.port import AgentRuntime, DraftFacts, StepTask

ASK_PACK = "ops.ask"
PROMPT = "p-ask-02"
RUN_KIND = "ASK"
OUT_OF_SCOPE = "out_of_scope"
RECENT_STEPS = 5


@cache
def texts() -> dict[str, Any]:
    return yaml.safe_load((Path(__file__).parent / "ask_texts.yaml").read_text("utf-8"))


@dataclass(frozen=True)
class Fact:
    slot: str  # what the model writes, in braces
    ref: str  # the citation
    label: str
    value: str
    phrase: str  # what the slot becomes: a whole clause that says what it is
    about: tuple[str, ...] = ()  # bill numbers and names a question might mention


def refusal_for(question: str, patterns: list[dict[str, Any]]) -> str | None:
    plain = unicodedata.normalize("NFKC", question)
    plain = "".join(c for c in plain if unicodedata.category(c) != "Cf" or c in "‌‍")
    plain = " ".join(plain.split()).lower()
    for rule in patterns:
        if any(re.search(unicodedata.normalize("NFKC", p), plain, re.I) for p in rule["patterns"]):
            return rule["reason"]
    return None


def gather(snapshot: m.StorySnapshot, lang: str, limit: int) -> tuple[list[Fact], DraftFacts]:
    """The month's figures, the cases, what waits for a person and the latest steps (each with
    its Decision Card), from one business's snapshot and nothing else."""
    t = texts()[lang]
    month = snapshot.month
    bills = {b.id: b for b in snapshot.bills}
    suppliers = {s.id: s.name for s in snapshot.suppliers}
    facts: list[Fact] = []
    phrases = t["phrases"]
    for name in ("to_pay", "pay_by", "tax_collected", "credit_confirmed", "stuck", "fix_by"):
        raw = getattr(month, name)
        value = day_text(raw) if name.endswith("_by") else inr(Decimal(raw))
        phrase = phrases[name].format(value=value)
        ref = f"figure:{month.period}:{name}"
        facts.append(Fact(name, ref, t["figures"][name], value, phrase))

    for i, case in enumerate(snapshot.cases, 1):
        about: tuple[str, ...] = ()
        if case.kind == "supplier_chase":
            bill, supplier = bills.get(case.bill_id), suppliers.get(case.supplier_id, "")
            number = bill.invoice_number if bill else case.id
            label = t["missing_bill"]
            at_stake, status = inr(Decimal(case.amount_at_stake)), t["status"][case.stage]
            value = f"{t['bill']} {number}, {supplier}, {t['at_stake']} {at_stake}, {status}"
            phrase = phrases["missing_bill"].format(
                number=number, supplier=supplier, amount=at_stake, status=status
            )
            about = (number, supplier)
        elif case.kind == "unknown_record":
            label = t["unknown_record"]
            tax, status = inr(Decimal(case.tax)), t["status"][case.status]
            value = f"{case.supplier_label}, {tax}, {status}"
            phrase = phrases["unknown_record"].format(
                supplier=case.supplier_label, amount=tax, status=status
            )
            about = (case.supplier_label,)
        else:
            bill = bills.get(case.bill_id)
            number = bill.invoice_number if bill else case.id
            label = t["rate_mismatch"]
            value = (
                f"{t['bill']} {number}, HSN {case.hsn}, {t['printed_rate']} {case.printed_rate}%, "
                f"{t['listed_rate']} {case.rule_rate}%, {t['status'][case.status]}"
            )
            phrase = phrases["rate_mismatch"].format(
                number=number,
                hsn=case.hsn,
                printed=case.printed_rate,
                listed=case.rule_rate,
                status=t["status"][case.status],
            )
            about = (number,)
        facts.append(Fact(f"case_{i}", f"case:{case.id}", label, value, phrase, about))

    pending = [p for p in snapshot.proposals or [] if p.status == "pending"]
    for i, p in enumerate(pending, 1):
        what, day = t["proposal"][p.kind], day_text(p.at)
        phrase = phrases["waiting"].format(what=what, date=day)
        facts.append(Fact(f"waiting_{i}", p.decision_id, t["waiting"], f"{what} ({day})", phrase))

    steps = [f for f in snapshot.feed or [] if f.decision_id]
    steps = sorted(steps, key=lambda f: (f.at, f.time or ""), reverse=True)[:RECENT_STEPS]
    seen = {f.ref for f in facts}
    for i, item in enumerate((s for s in steps if s.decision_id not in seen), 1):
        what, day = t["feed"][item.kind], day_text(item.at)
        phrase = phrases["step"].format(what=what, date=day)
        facts.append(Fact(f"step_{i}", item.decision_id, t["step"], f"{day}, {what}", phrase))

    names = (
        snapshot.business.name,
        snapshot.business.town,
        *(p.name for p in snapshot.people),
        *suppliers.values(),
        *(c.supplier_label for c in snapshot.cases if c.kind == "unknown_record"),
        "Kaaval",
    )
    known = DraftFacts(
        bill_numbers=tuple(b.invoice_number for b in snapshot.bills),
        names=tuple(n for n in names if n),
    )
    return facts[:limit], known


def _relevant(question: str, facts: list[Fact]) -> list[Fact]:
    """The facts about a bill or supplier the question names; all of them if it names none."""
    asked = question.casefold()
    named = [
        f
        for f in facts
        if any(
            re.search(rf"(?<![a-z0-9]){re.escape(a.casefold())}(?![a-z0-9])", asked)
            for a in f.about
            if a
        )
    ]
    return named or facts


def _ai(outcome: StepOutcome | None, facts: list[Fact]) -> m.AiWritten:
    prompt = load_library()[PROMPT]
    call = None
    if outcome is not None and outcome.fallback_reason is None:
        call = next((c for c in reversed(outcome.calls) if c.outcome == "OK"), None)
    return m.AiWritten(
        model=call.model if call else "template",
        provider=call.provider if call else "none",
        prompt_id=PROMPT,
        prompt_version=prompt.version,
        fallback=call is None,
        facts=[m.AiFact(ref=f.ref, label=f.label, value=f.value) for f in facts],
    )


def _refused(lang: str, reason: str, outcome: StepOutcome | None = None) -> m.Answer:
    return m.Answer(
        lang=lang,
        text=texts()[lang]["refusal"][reason],
        citations=[],
        refused=m.Refusal(reason=reason),
        ai_written=_ai(outcome, []),
    )


def answer(
    session: Session,
    client: Client,
    snapshot: m.StorySnapshot,
    question: str,
    lang: str,
    *,
    packs: PackRegistry,
    settings: AgentSettings,
    runtime: AgentRuntime,
    on_event: Callable[[dict[str, Any]], None] | None = None,
) -> m.Answer:
    """`client` and `snapshot` are the asking person's own business: the caller takes them from
    who is signed in, never from the question. Commits the Decision Card."""

    def emit_step(**fields: Any) -> None:
        if on_event is not None:
            step = m.AskTraceStep(**fields).model_dump(
                mode="json", by_alias=True, exclude_none=True
            )
            on_event({"event": "step", "data": step})

    today = packs.settings_date()
    pack = packs.resolve(ASK_PACK, today, evaluated_on=today)
    emit_step(id="scope_guard", status="running")
    if reason := refusal_for(question, pack.value["refuse"]):
        emit_step(id="scope_guard", status="done", reason=reason, passed=False)
        return _refused(lang, reason)
    emit_step(id="scope_guard", status="done", passed=True)

    emit_step(
        id="retrieve_snapshot",
        status="done",
        period=snapshot.month.period,
        bills=len(snapshot.bills),
        cases=len(snapshot.cases),
        proposals=len(snapshot.proposals or ()),
    )

    facts, known = gather(snapshot, lang, pack.value["max_facts"])
    relevant = _relevant(question, facts)
    emit_step(
        id="facts_retrieved",
        status="done",
        total_facts=len(facts),
        facts=[
            m.AskTraceFact(ref=f.ref, label=f.label, value=f.value) for f in relevant[:6]
        ],
    )

    slots = {f.slot: f.phrase for f in facts}
    slots[OUT_OF_SCOPE] = texts()[lang]["refusal"][OUT_OF_SCOPE]
    period = snapshot.month.period
    task = StepTask(
        agent_id="explainer",
        prompt_id=PROMPT,
        lang=lang,
        action="NO_ACTION",
        evidence={f.ref: (f.label, f.value) for f in facts},
        sources={"read_figures": slots},
        claims=(("Someone asked about this business's records.", (facts[0].ref,)),),
        facts=known,
        untrusted={"question": question},
        pack_versions={pack.pack: pack.version},
        slots=slots,
    )
    tokens, cost = usage_today(session)
    decision_id = f"dc-{client.id}-{period}-ask-{uuid4().hex[:12]}"
    runtime_name = getattr(runtime, "name", "local")
    emit_step(id="draft_model", status="running", runtime=runtime_name)
    outcome = run_agent_step(
        runtime,
        task,
        decision_id=decision_id,
        client_id=client.id,
        period=period,
        run_kind=RUN_KIND,
        as_of=today,
        packs=packs,
        settings=settings,
        budget=RunBudget.from_packs(packs, today, day_tokens=tokens, day_cost=cost),
        prev_card_hash=last_card_hash(session, client.id, period),
        is_sample=client.is_sample,
    )
    record_step(
        session, outcome, client_id=client.id, period=period, run_kind=RUN_KIND,
        settings=settings, extra={"lang": lang},
    )  # fmt: skip
    session.commit()

    written = outcome.status == "done" and outcome.fallback_reason is None
    if written:
        text = outcome.output["text"]
        if text.strip().rstrip(".।") == slots[OUT_OF_SCOPE].rstrip(".।"):
            ai_refusal = _ai(outcome, [])
            emit_step(
                id="draft_model",
                status="done",
                runtime=runtime_name,
                model=ai_refusal.model,
                provider=ai_refusal.provider,
                fallback=ai_refusal.fallback,
            )
            emit_step(
                id="verifier",
                status="done",
                decision_id=decision_id,
                card_hash=str((outcome.card or {}).get("hash") or "")[:12] or None,
                passed=False,
                reason=OUT_OF_SCOPE,
                checks={
                    k: bool(v)
                    for k, v in ((outcome.card or {}).get("verifier") or {}).items()
                },
            )
            return _refused(lang, OUT_OF_SCOPE, outcome)
        # the facts the sentence used: their phrases are in it, put there by code
        said = text.casefold()  # a phrase that opens a sentence gets a capital
        shown = [f for f in facts if f.phrase.casefold() in said]
    else:
        text = load_library()[PROMPT].fallback[lang]["text"]
        shown = _relevant(question, facts)

    ai_meta = _ai(outcome, shown)
    emit_step(
        id="draft_model",
        status="done",
        runtime=runtime_name,
        model=ai_meta.model,
        provider=ai_meta.provider,
        fallback=ai_meta.fallback,
    )
    emit_step(
        id="verifier",
        status="done",
        decision_id=decision_id,
        card_hash=str((outcome.card or {}).get("hash") or "")[:12] or None,
        passed=bool((outcome.card or {}).get("verifier", {}).get("schema_ok", True)),
        checks={
            k: bool(v)
            for k, v in ((outcome.card or {}).get("verifier") or {}).items()
        },
    )
    return m.Answer(
        lang=lang,
        text=text,
        citations=[f.ref for f in shown],
        ai_written=ai_meta,
    )
