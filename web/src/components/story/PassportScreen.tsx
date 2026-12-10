"use client";

import { useMemo, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Download, Printer } from "lucide-react";
import { buildPassport, type PassportFlag } from "@/lib/mock/story/passport";
import { act, billById, personById, rateCases, useStory } from "@/lib/story/repo";
import { calendarDate } from "@/lib/story/calendar";
import { formatStoryDate, pct, rupees } from "@/lib/story/format";
import { cn } from "cn";
import { BillImage } from "./BillImage";
import { CaseNotFound } from "./CaseNotFound";

/**
 * C2: the CA's Exception Passport. Desktop, dense, English evidence: every flag with its
 * original, extracted line, government record, rule, arithmetic and decision card; accountant
 * decisions; the case log; sign-off; export. The owner never sees this screen or its name.
 */
export function PassportScreen({ passportId }: { passportId?: string }) {
  const t = useTranslations("story.passport");
  const tApp = useTranslations("app");
  const tCommon = useTranslations("story.common");
  const locale = useLocale();
  const { story, state } = useStory();
  const { flags, log } = useMemo(() => buildPassport(story, state), [story, state]);
  const [selectedId, setSelectedId] = useState(flags[0].id);
  const selected = flags.find((f) => f.id === selectedId) ?? flags[0];
  const d = (iso: string) => formatStoryDate(iso, locale, "day");
  const personName = (id?: string) => story.people.find((p) => p.id === id)?.name ?? id ?? "";
  const { month } = story;
  const after2b = story.asOf >= calendarDate(story, "gov_list");
  const monthLabel = formatStoryDate(`${month.period}-01`, locale, "month");
  const needsDecision = flags.filter((f) => f.options);
  const allDecided = needsDecision.every((f) => state.caDecisions[f.id]);
  const storySigned = !state.signedOff && !!story.close;
  const signed = !!state.signedOff || storySigned;
  if (passportId !== undefined && passportId !== story.passportId) return <CaseNotFound />;

  const exportJson = () => {
    const pack = {
      sample: true,
      synthetic: true,
      notice: "Synthetic data · simulated filing · not advice",
      passportId: story.passportId,
      asOf: story.asOf,
      business: story.business,
      period: month.period,
      figures: month,
      flags,
      caseLog: log,
      decisions: state.caDecisions,
      signedOff: state.signedOff ?? null,
    };
    const url = URL.createObjectURL(new Blob([JSON.stringify(pack, null, 2)], { type: "application/json" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = `exception-passport-${story.passportId}.sample.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="text-sm">
      <p className="mb-3 hidden border border-ink px-2 py-1 font-semibold print:block">
        {tCommon("sampleData")} · {tApp("complianceBadge")}
      </p>

      {/* Header: whose month, and where it stands. */}
      <header className="flex flex-wrap items-end justify-between gap-3 border-b border-ink/15 pb-3">
        <div>
          <h1 className="text-xl font-semibold">
            {t("title")} · {story.business.name}
          </h1>
          <p className="text-ink-soft">
            <span className="font-mono">{story.business.gstin}</span> · {t("period", { month: monthLabel })} · {t("profile")}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="rounded-sm border border-brass px-1.5 text-xs font-semibold text-brass">{tCommon("sample")}</span>
          <span
            className={cn(
              "rounded-sm px-2 py-0.5 text-xs font-semibold",
              signed ? "bg-settled text-white" : "bg-ink/8 text-ink"
            )}
          >
            {signed ? t("statusSigned") : t("statusOpen")}
          </span>
        </div>
      </header>

      {/* The month in figures, as the CA reads them. */}
      <dl className="grid grid-cols-2 gap-px border-b border-ink/15 bg-ink/10 sm:grid-cols-5">
        {[
          { label: t("sum.output"), value: month.taxCollected },
          { label: t("sum.itc"), value: month.creditConfirmed },
          { label: t("sum.carried"), value: month.stuck, red: true },
          { label: t("sum.cash"), value: month.toPay, strong: true },
          { label: t("sum.held"), value: rateCases(story)[0]?.printedTax ?? "0.00" },
        ].map((s) => (
          <div key={s.label} className="bg-[#fbfcfa] px-3 py-2">
            <dt className="text-xs text-ink-soft">{s.label}</dt>
            <dd className={cn("text-lg tabular-nums", s.strong && "font-semibold", s.red && "text-red-ink")}>{rupees(s.value)}</dd>
          </div>
        ))}
      </dl>
      <p className="py-1.5 text-xs text-ink-soft">
        {after2b ? t("sum.final", { date: d(calendarDate(story, "gov_list")) }) : t("sum.provisional", { date: d(calendarDate(story, "kaaval_check")) })} ·{" "}
        {t("sum.ifFixed", { amount: rupees(month.toPayIfFixed) })} · {t("sum.source")}: {month.source}
      </p>

      <div className="mt-3 grid gap-4 lg:grid-cols-[17rem_minmax(0,1fr)_19rem]">
        {/* Flags */}
        <nav aria-labelledby="flags-title" className="no-print self-start border border-ink/15 bg-white">
          <h2 id="flags-title" className="border-b border-ink/10 px-3 py-2 font-semibold">
            {t("flagsTitle", { count: flags.length })}
          </h2>
          <ul>
            {flags.map((f) => (
              <li key={f.id}>
                <button
                  type="button"
                  onClick={() => setSelectedId(f.id)}
                  aria-current={f.id === selected.id ? "true" : undefined}
                  className={cn(
                    "w-full border-l-[3px] px-3 py-2 text-left hover:bg-ink/4",
                    f.id === selected.id ? "border-ink bg-ink/5" : "border-transparent"
                  )}
                >
                  <span className="flex items-baseline justify-between gap-2">
                    <span className="text-xs text-ink-soft">{t(`kinds.${f.kind}`)}</span>
                    <span className="tabular-nums">{rupees(f.amount)}</span>
                  </span>
                  <span className="block leading-snug">{f.title}</span>
                  <StatusChip status={f.status} label={t(`status.${f.status}`)} />
                </button>
              </li>
            ))}
          </ul>
        </nav>

        {/* Evidence for the selected flag */}
        <section aria-labelledby="evidence-title" className="min-w-0 border border-ink/15 bg-white">
          <h2 id="evidence-title" className="flex items-baseline justify-between border-b border-ink/10 px-4 py-2">
            <span className="font-semibold">{t("ev.title")}</span>
            <span className="text-xs text-ink-soft">{selected.title}</span>
          </h2>
          <Evidence flag={selected} />
        </section>

        {/* Decisions, log, sign-off */}
        <aside className="space-y-4 self-start">
          <section className="border border-ink/15 bg-white" aria-labelledby="decision-title">
            <h2 id="decision-title" className="border-b border-ink/10 px-3 py-2 font-semibold">{t("decision.title")}</h2>
            <DecisionPanel key={selected.id} flag={selected} />
          </section>

          <section className="border border-ink/15 bg-white" aria-labelledby="signoff-title">
            <h2 id="signoff-title" className="border-b border-ink/10 px-3 py-2 font-semibold">{t("signoff.title")}</h2>
            <SignOff allDecided={allDecided} storySigned={storySigned} after2b={after2b} monthLabel={monthLabel} />
          </section>

          <section className="border border-ink/15 bg-white" aria-labelledby="log-title">
            <h2 id="log-title" className="border-b border-ink/10 px-3 py-2 font-semibold">{t("log.title")}</h2>
            <ol className="max-h-80 divide-y divide-ink/8 overflow-y-auto">
              {log.map((e, i) => (
                <li key={i} className="grid grid-cols-[4.5rem_1fr] gap-2 px-3 py-1.5">
                  <span className="tabular-nums text-ink-soft">
                    {d(e.at)}
                    {e.time && <span className="block text-xs">{e.time}</span>}
                  </span>
                  <span lang="en">
                    {e.text}
                    {e.by && <span className="text-ink-soft"> · {personName(e.by)}</span>}
                  </span>
                </li>
              ))}
            </ol>
          </section>

          <div className="no-print flex flex-col gap-2">
            <button type="button" onClick={exportJson} className="inline-flex items-center justify-center gap-1.5 rounded border border-ink/30 bg-white px-3 py-1.5 hover:bg-ink/5">
              <Download className="size-4" />
              {t("export.json")}
            </button>
            <button type="button" onClick={() => window.print()} className="inline-flex items-center justify-center gap-1.5 rounded border border-ink/30 bg-white px-3 py-1.5 hover:bg-ink/5">
              <Printer className="size-4" />
              {t("export.print")}
            </button>
          </div>
        </aside>
      </div>
    </div>
  );
}

/** Shared formatting for the passport's parts. */
function usePassportHelpers() {
  const t = useTranslations("story.passport");
  const locale = useLocale();
  const { story, state } = useStory();
  const d = (iso: string) => formatStoryDate(iso, locale, "day");
  const personName = (id?: string) => personById(story, id)?.name ?? id ?? "";
  return { t, d, personName, story, state };
}

function Evidence({ flag }: { flag: PassportFlag }) {
  const { t, story } = usePassportHelpers();
  const bill = flag.billId ? billById(story, flag.billId) : null;
  const rows: { label: string; body: React.ReactNode }[] = [];
  if (bill) {
    rows.push({
      label: t("ev.original"),
      body: (
        <div className="grid gap-3 sm:grid-cols-[14rem_1fr]">
          <a href={bill.imageUrl} target="_blank" rel="noopener noreferrer">
            <BillImage src={bill.imageUrl} title={`Invoice ${bill.invoiceNumber}`} height={170} />
          </a>
          <div className="space-y-1 text-xs">
            <p>
              {bill.source} · {bill.badge}
            </p>
            <p>
              {t("ev.sha")}: <span className="font-mono break-all">{bill.sha256}</span>
            </p>
            <p>
              {bill.invoiceNumber} · {bill.invoiceDate} · POS {bill.placeOfSupply}
            </p>
          </div>
        </div>
      ),
    });
    rows.push({
      label: t("ev.extracted"),
      body: (
        <table className="w-full tabular-nums">
          <thead className="text-xs text-ink-soft">
            <tr className="text-left">
              <th className="font-normal">{t("ev.hsn")}</th>
              <th className="font-normal">{t("ev.desc")}</th>
              <th className="text-right font-normal">{t("ev.qty")}</th>
              <th className="text-right font-normal">{t("ev.rate")}</th>
              <th className="text-right font-normal">{t("ev.taxable")}</th>
              <th className="text-right font-normal">{t("ev.tax")}</th>
            </tr>
          </thead>
          <tbody>
            {bill.lines.map((l) => (
              <tr key={l.hsn + l.description}>
                <td className="font-mono">{l.hsn}</td>
                <td>{l.description}</td>
                <td className="text-right">
                  {l.quantity} {l.unit}
                </td>
                <td className="text-right">IGST {pct(l.igstRate)}</td>
                <td className="text-right">{rupees(l.taxable)}</td>
                <td className="text-right">{rupees(l.igst)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ),
    });
  }
  rows.push({ label: t("ev.gov"), body: <p>{flag.govRecord}</p> });
  rows.push({
    label: t("ev.rule"),
    body: (
      <p>
        <span className="font-medium">{flag.rule.id}</span> · {flag.rule.text}
        {flag.rule.pack && (
          <span className="ml-1 rounded-sm border border-red-ink/40 px-1 text-xs text-red-ink">{flag.rule.pack}</span>
        )}
      </p>
    ),
  });
  rows.push({
    label: t("ev.arithmetic"),
    body: (
      <ul className="tabular-nums">
        {flag.arithmetic.map((a) => (
          <li key={a}>{a}</li>
        ))}
      </ul>
    ),
  });
  rows.push({
    label: t("ev.card"),
    body: (
      <dl className="grid grid-cols-[7rem_1fr] gap-x-2 text-xs">
        <dt className="text-ink-soft">{t("ev.agent")}</dt>
        <dd className="font-mono">{flag.card.agent}</dd>
        <dt className="text-ink-soft">{t("ev.autonomy")}</dt>
        <dd className="font-mono">{flag.card.autonomy}</dd>
        <dt className="text-ink-soft">{t("ev.action")}</dt>
        <dd className="font-mono">{flag.card.action}</dd>
        <dt className="text-ink-soft">{t("ev.approval")}</dt>
        <dd>{flag.card.approval ?? t("ev.noApproval")}</dd>
      </dl>
    ),
  });
  rows.push({
    label: t("ev.notes"),
    body: (
      <ul className="list-disc space-y-0.5 pl-4">
        {flag.notes.map((n) => (
          <li key={n}>{n}</li>
        ))}
      </ul>
    ),
  });

  return (
    <dl lang="en" className="divide-y divide-ink/8">
      {rows.map((r) => (
        <div key={r.label} className="grid gap-1 px-4 py-2.5 md:grid-cols-[8rem_minmax(0,1fr)]">
          <dt className="text-xs font-medium text-ink-soft">{r.label}</dt>
          <dd className="min-w-0">{r.body}</dd>
        </div>
      ))}
    </dl>
  );
}

function DecisionPanel({ flag }: { flag: PassportFlag }) {
  const { t, d, personName, state } = usePassportHelpers();
  const recorded = state.caDecisions[flag.id];
  const [option, setOption] = useState(flag.options?.[0]?.id ?? "");
  const [note, setNote] = useState("");
  if (!flag.options) return <p className="px-3 py-2 text-ink-soft">{t("decision.none")}</p>;
  if (recorded) {
    const label = flag.options.find((o) => o.id === recorded.option)?.label ?? recorded.option;
    return (
      <div className="space-y-1 px-3 py-2">
        <p lang="en" className="font-medium">{label}</p>
        {recorded.note && <p className="text-ink-soft">“{recorded.note}”</p>}
        <p className="text-xs text-settled">
          {t("decision.recorded", { name: personName(recorded.by), date: d(recorded.on), time: recorded.time })}
        </p>
      </div>
    );
  }
  return (
    <form
      className="space-y-2 px-3 py-2"
      onSubmit={(e) => {
        e.preventDefault();
        act({ type: "ca_decided", flagId: flag.id, option, note: note.trim() });
      }}
    >
      <fieldset className="space-y-1" lang="en">
        {flag.options.map((o) => (
          <label key={o.id} className="flex items-start gap-2">
            <input type="radio" name={`decision-${flag.id}`} value={o.id} checked={option === o.id} onChange={() => setOption(o.id)} className="mt-1" />
            <span>{o.label}</span>
          </label>
        ))}
      </fieldset>
      <label className="block">
        <span className="text-xs text-ink-soft">{t("decision.note")}</span>
        <textarea value={note} onChange={(e) => setNote(e.target.value)} rows={2} className="mt-0.5 w-full rounded border border-ink/25 p-1.5" />
      </label>
      <button type="submit" className="rounded bg-ink px-3 py-1.5 text-white hover:bg-ink/90">
        {t("decision.record")}
      </button>
    </form>
  );
}

function SignOff({
  allDecided,
  storySigned,
  after2b,
  monthLabel,
}: {
  allDecided: boolean;
  storySigned: boolean;
  after2b: boolean;
  monthLabel: string;
}) {
  const { t, d, personName, state, story } = usePassportHelpers();
  const [note, setNote] = useState("");
  if (state.signedOff) {
    return (
      <p className="px-3 py-2 text-settled">
        {t("signoff.done", { name: personName(state.signedOff.by), date: d(state.signedOff.on), time: state.signedOff.time })}
        {state.signedOff.note && <span className="block text-ink-soft">“{state.signedOff.note}”</span>}
      </p>
    );
  }
  const storySignOff = story.close?.caSignedOff;
  if (storySigned && storySignOff) {
    return (
      <p className="px-3 py-2 text-settled">
        {t("signoff.done", { name: personName(storySignOff.by), date: d(storySignOff.on), time: "" })} ({t("signoff.story")})
      </p>
    );
  }
  if (!after2b) return <p className="px-3 py-2 text-ink-soft">{t("signoff.before2b", { date: d(calendarDate(story, "gov_list")) })}</p>;
  return (
    <form
      className="space-y-2 px-3 py-2"
      onSubmit={(e) => {
        e.preventDefault();
        act({ type: "signed_off", period: story.month.period, note: note.trim() });
      }}
    >
      {!allDecided && <p className="text-red-ink">{t("signoff.needs")}</p>}
      <label className="block">
        <span className="text-xs text-ink-soft">{t("signoff.note")}</span>
        <textarea value={note} onChange={(e) => setNote(e.target.value)} rows={2} className="mt-0.5 w-full rounded border border-ink/25 p-1.5" />
      </label>
      <button type="submit" disabled={!allDecided} className="rounded bg-ink px-3 py-1.5 text-white hover:bg-ink/90 disabled:opacity-40">
        {t("signoff.button", { month: monthLabel })}
      </button>
    </form>
  );
}

function StatusChip({ status, label }: { status: string; label: string }) {
  const tone =
    status === "closed" || status === "decided" || status === "portalDone"
      ? "border-settled/50 text-settled"
      : status === "chase" || status === "awaiting" || status === "open" || status === "deemed"
        ? "border-red-ink/50 text-red-ink"
        : "border-ink/25 text-ink-soft";
  return <span className={cn("mt-1 inline-block rounded-sm border px-1 text-xs", tone)}>{label}</span>;
}
