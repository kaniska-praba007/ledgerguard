"""Kaaval's scheduler: which runs of the month are due, and running each exactly once.

Two things trigger a run: a date (`ops.agent_schedule`) and an event (a government list was
imported). Each run is one transaction and leaves one `agent_runs` row, whose unique key is what
makes running a date twice do nothing. The row's `trigger_ref` says what sort of row it is:

  ""                   the run happened
  "waiting"            the file it needs was not there. It runs again when the file arrives
  "paused"             the kill switch was on. It runs for real once the switch is off
  "import:<id>"        an event run (with "paused:import:<id>" while the switch is on)

Dates come from the data and `up_to`, never from today's clock: the caller passes it.
"""

import logging
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import date

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.agents.budget import AgentSettings, RunBudget
from app.agents.month_steps import RUNS, SCHEDULE_PACK, TIMING_PACK, Ctx, RunOutput
from app.agents.record import usage_today
from app.api.models.story import PlanItem
from app.db.enums import ImportKind, RunKind, RunStatus
from app.db.models import AgentRun, Client, ImportBatch
from app.passports.bills import invoice_bills
from app.rules.packs import PackRegistry
from app.rules.timing import day_after_period, first_day, next_period, period_of
from app.runtime.port import AgentRuntime
from app.runtime.select import runtime_for

log = logging.getLogger(__name__)

LISTS = (ImportKind.IMS_2A_VIEW.value, ImportKind.GSTR_2B.value)
WAITING, PAUSED = "waiting", "paused"
PLAN_STATUS = {
    RunStatus.DONE: "done",
    RunStatus.WAITING_DATA: "waiting_data",
    RunStatus.SKIPPED: "skipped",
    RunStatus.FAILED: "skipped",
}


@dataclass(frozen=True)
class Due:
    period: str
    kind: str
    due_on: date
    trigger_ref: str = ""  # "import:<id>" for an event run


@dataclass
class Result:
    ran: list[AgentRun] = field(default_factory=list)  # in the order they happened
    already_done: list[AgentRun] = field(default_factory=list)


def schedule(period: str, packs: PackRegistry) -> list[Due]:
    """The six dated runs of one tax period."""
    on = packs.settings_date()
    runs = packs.resolve(SCHEDULE_PACK, first_day(period), evaluated_on=on).value["runs"]
    windows = packs.resolve(TIMING_PACK, first_day(period), evaluated_on=on).value
    out = []
    for run in runs:
        day = run.get("day")
        if day is None:
            value = windows
            for part in run["timing_key"].split("."):
                value = value[part]
            day = value
        month = next_period(period, run["months_after"] - 1)
        out.append(Due(period, RunKind(run["kind"]).value, day_after_period(month, day)))
    return sorted(out, key=lambda d: d.due_on)


def periods_of(session: Session, client: Client, up_to: date, packs: PackRegistry) -> list[str]:
    """The tax periods the business has bills for."""
    bills, _ = invoice_bills(session, client.id, up_to, packs, packs.settings_date())
    return sorted({period_of(b.entry.day) for b in bills})


def due_runs(session: Session, client: Client, up_to: date, packs: PackRegistry) -> list[Due]:
    """Every dated and event run due by `up_to`, in the order they happen. On one day the dated
    run goes first, so the event run only reports what the dated one did not."""
    periods = periods_of(session, client, up_to, packs)
    due = [d for p in periods for d in schedule(p, packs) if d.due_on <= up_to]
    stmt = select(ImportBatch).where(
        ImportBatch.client_id == client.id,
        ImportBatch.kind.in_(LISTS),
        ImportBatch.period.in_(periods),
        ImportBatch.received_on <= up_to,
    )
    for batch in session.exec(stmt.order_by(ImportBatch.id)):
        # a list that arrived before the month's first check is that check's business
        if batch.received_on >= schedule(batch.period, packs)[0].due_on:
            due.append(
                Due(
                    batch.period,
                    RunKind.IMPORT_CHECK.value,
                    batch.received_on,
                    f"import:{batch.id}",
                )
            )
    return sorted(due, key=lambda d: (d.due_on, bool(d.trigger_ref), d.period))


def _row(session: Session, client_id: int, due: Due, ref: str) -> AgentRun | None:
    stmt = select(AgentRun).where(
        AgentRun.client_id == client_id,
        AgentRun.period == due.period,
        AgentRun.kind == due.kind,
        AgentRun.trigger_ref == ref,
    )
    return session.exec(stmt).first()


def has_run(session: Session, client_id: int, due: Due, up_to: date) -> bool:
    """True when running this step again would do nothing: it ran, or it is still waiting for a
    file that has not arrived."""
    if _row(session, client_id, due, due.trigger_ref) is not None:
        return True
    waiting = None if due.trigger_ref else _row(session, client_id, due, WAITING)
    return (
        waiting is not None and _arrival(session, client_id, waiting.result["needs"], up_to) is None
    )


def stored_runs(session: Session, client_id: int, up_to: date | None = None) -> list[AgentRun]:
    stmt = select(AgentRun).where(AgentRun.client_id == client_id)
    if up_to is not None:
        stmt = stmt.where(AgentRun.ran_on <= up_to)
    return list(session.exec(stmt.order_by(AgentRun.ran_on, AgentRun.id)))


def _reported(session: Session, client_id: int) -> set[str]:
    """Feed keys already written, so the same thing is not reported twice. Lines from a run that
    only waited or was paused don't count."""
    return {
        item["id"]
        for run in stored_runs(session, client_id)
        if run.status == RunStatus.DONE
        for item in run.result["feed"]
    }


def _arrival(session: Session, client_id: int, needs: dict, up_to: date) -> date | None:
    """When the newest file of the wanted sort arrived, if one has by `up_to`."""
    stmt = (
        select(ImportBatch)
        .where(
            ImportBatch.client_id == client_id,
            ImportBatch.period == needs["period"],
            ImportBatch.kind.in_(needs["kinds"]),
            ImportBatch.received_on <= up_to,
        )
        .order_by(ImportBatch.received_on.desc())
    )
    batch = session.exec(stmt).first()
    return batch.received_on if batch else None


class _Runner:
    def __init__(
        self,
        session: Session,
        client: Client,
        packs: PackRegistry,
        settings: AgentSettings,
        runtime: AgentRuntime,
    ) -> None:
        self.session, self.client_id = session, client.id
        self.runtime_name = runtime_for(runtime, client.is_sample).name
        self.packs, self.settings, self.runtime = packs, settings, runtime

    def _context(self, due: Due, day: date, tag: str) -> Ctx:
        client = self.session.get(Client, self.client_id)
        tokens, cost = usage_today(self.session)
        budget = RunBudget.from_packs(
            self.packs, self.packs.settings_date(), day_tokens=tokens, day_cost=cost
        )
        return Ctx(
            self.session,
            client,
            due.period,
            due.kind,
            day,
            packs=self.packs,
            settings=self.settings,
            budget=budget,
            runtime=self.runtime,
            tag=tag,
            reported=_reported(self.session, self.client_id),
        )

    def _execute(self, due: Due, day: date, tag: str) -> RunOutput:
        if due.trigger_ref:
            tag = f"{tag}-i{due.trigger_ref.split(':')[1]}"
        ctx = self._context(due, day, tag)
        if not self.settings.kill_switch:
            return RUNS[due.kind](ctx)
        # Paused: one card saying so. Nothing is matched, changed or proposed.
        outcome = ctx.note(
            "kaaval",
            "SEND_REMINDER",
            "This run is paused.",
            reason="The kill switch is on.",
            about=f"period:{due.period}",
        )
        ctx.out.summary = "Paused: the kill switch is on. Nothing was done."
        ctx.feed(
            f"paused-{due.kind.lower()}-{day.isoformat()}-{due.trigger_ref}",
            outcome,
            "reminder",
            ctx.out.summary,
        )
        return ctx.out

    def _store(self, due: Due, day: date, ref: str, status: RunStatus, out: RunOutput) -> AgentRun:
        row = AgentRun(
            client_id=self.client_id,
            period=due.period,
            kind=due.kind,
            trigger_ref=ref,
            due_on=due.due_on,
            ran_on=day,
            runtime=self.runtime_name,
            status=status.value,
            decision_ids=out.decision_ids,
            result={
                "summary": out.summary,
                "needs": asdict(out.needs) if out.needs else None,
                "feed": out.feed,
                "proposals": out.proposals,
            },
        )
        self.session.add(row)
        self.session.commit()
        return row

    def run(self, due: Due, up_to: date) -> tuple[AgentRun, bool]:
        """(the run's row, whether this call made it)."""
        # one run at a time per business (Postgres; SQLite ignores it)
        stmt = select(Client.id).where(Client.id == self.client_id)
        self.session.exec(stmt.with_for_update(key_share=True)).one()
        done = _row(self.session, self.client_id, due, due.trigger_ref)
        if done is not None:
            self.session.commit()
            return done, False

        if self.settings.kill_switch:
            ref = f"{PAUSED}:{due.trigger_ref}" if due.trigger_ref else PAUSED
            earlier = _row(self.session, self.client_id, due, ref)
            if earlier is not None:
                self.session.commit()
                return earlier, False
            out = self._execute(due, due.due_on, "-paused")
            return self._store(due, due.due_on, ref, RunStatus.SKIPPED, out), True

        waiting = None if due.trigger_ref else _row(self.session, self.client_id, due, WAITING)
        day, tag = due.due_on, ""
        if waiting is not None:
            arrived = _arrival(self.session, self.client_id, waiting.result["needs"], up_to)
            if arrived is None:
                self.session.commit()
                return waiting, False
            day, tag = max(arrived, due.due_on), "-late"

        out = self._execute(due, day, tag)
        if out.needs is None:
            return self._store(due, day, due.trigger_ref, RunStatus.DONE, out), True
        if waiting is not None:  # the file that arrived did not help (stale, say)
            self.session.rollback()
            return _row(self.session, self.client_id, due, WAITING), False
        return self._store(due, day, WAITING, RunStatus.WAITING_DATA, out), True


def run_up_to(
    session: Session,
    client: Client,
    up_to: date,
    packs: PackRegistry,
    settings: AgentSettings,
    runtime: AgentRuntime,
) -> Result:
    """Run everything due by `up_to` that has not run, in date order. Idempotent. Commits."""
    runner = _Runner(session, client, packs, settings, runtime)
    result = Result()
    for due in due_runs(session, client, up_to, packs):
        try:
            row, made = runner.run(due, up_to)
            if not made and row.status == RunStatus.WAITING_DATA:
                row, made = runner.run(due, up_to)  # its file may have arrived since
        except IntegrityError:  # another request got there first
            session.rollback()
            row, made = _row(session, runner.client_id, due, due.trigger_ref), False
            if row is None:
                raise
        (result.ran if made else result.already_done).append(row)
        if made and row.status == RunStatus.WAITING_DATA:
            late, again = runner.run(due, up_to)  # catching up: the file came after the date
            if again:
                result.ran.append(late)
    return result


def run_answer(
    session: Session,
    client: Client,
    period: str,
    day: date,
    ref: str,
    packs: PackRegistry,
    settings: AgentSettings,
    runtime: AgentRuntime,
    work: Callable[[Ctx], object],
) -> AgentRun:
    """An event run set off by a person's answer ("answer:<event id>"): `work` does the step.
    Commits, together with the answer that caused it."""
    runner = _Runner(session, client, packs, settings, runtime)
    due = Due(period, RunKind.IMPORT_CHECK.value, day, ref)
    ctx = runner._context(due, day, f"-a{ref.split(':')[1]}")
    work(ctx)
    ctx.out.summary = ctx.out.summary or "Followed up on an answer."
    return runner._store(due, day, ref, RunStatus.DONE, ctx.out)


def plan_item(run: AgentRun, business: str) -> PlanItem | None:
    """The contract's plan line for a dated run. An event run is not a plan item."""
    if run.kind == RunKind.IMPORT_CHECK:
        return None
    return PlanItem(
        id=plan_id(run, business),
        run_kind=run.kind.lower(),
        due_on=run.due_on.isoformat(),
        status=PLAN_STATUS[RunStatus(run.status)],
        ran_on=run.ran_on.isoformat(),
        summary=run.result["summary"],
        decision_ids=run.decision_ids,
    )


def plan_id(run: AgentRun, business: str) -> str:
    return f"run-{business}-{run.period}-{run.kind.lower()}"
