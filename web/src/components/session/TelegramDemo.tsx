"use client";

import { useEffect, useRef, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { ExternalLink, Languages, Send } from "lucide-react";
import { cn } from "cn";
import {
  BOT_NAME,
  BOT_URL,
  CHAT_LANGS,
  CHAT_TEXTS,
  SAMPLE_DAY,
  fill,
  type ChatLang,
} from "@/lib/telegram/demoTexts";

type Choice = { id: string; label: string };
type Msg = {
  id: number;
  from: "me" | "bot";
  text: string;
  draft?: string;
  choices?: Choice[][];
  done?: boolean;
};

const COMMANDS = ["/numbers", "/needs", "/lang", "/help"] as const;

function isChatLang(value: string): value is ChatLang {
  return CHAT_LANGS.some((l) => l.code === value);
}

/**
 * A simulated Telegram chat with Kaaval on the landing page. Everything happens in the
 * browser with sample data: nothing is sent, saved or fetched. The real bot is one link away.
 */
export function TelegramDemo() {
  const t = useTranslations("story.landing.telegram");
  const locale = useLocale();
  const [lang, setLang] = useState<ChatLang>(isChatLang(locale) ? locale : "en");
  const nextId = useRef(1);
  const scroller = useRef<HTMLDivElement>(null);

  const makeHelp = (l: ChatLang): Msg => ({ id: 0, from: "bot", text: CHAT_TEXTS[l].help });
  const [msgs, setMsgs] = useState<Msg[]>(() => [makeHelp(isChatLang(locale) ? locale : "en")]);

  useEffect(() => {
    const el = scroller.current;
    if (el) el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
  }, [msgs]);

  const id = () => nextId.current++;
  const heading = (l: ChatLang) =>
    fill(CHAT_TEXTS[l].header, { business: SAMPLE_DAY.business, date: SAMPLE_DAY.date });

  function reply(command: string, l: ChatLang): Msg[] {
    const x = CHAT_TEXTS[l];
    switch (command) {
      case "/numbers":
        return [
          {
            id: id(),
            from: "bot",
            text: `${heading(l)}\n\n${fill(x.numbers, {
              period: SAMPLE_DAY.period,
              collected: SAMPLE_DAY.collected,
              credit: SAMPLE_DAY.credit,
              stuck: SAMPLE_DAY.stuck,
              pay_by: SAMPLE_DAY.payBy,
              to_pay: SAMPLE_DAY.toPay,
              basis: x.basis_estimate,
            })}`,
          },
        ];
      case "/needs":
        return [
          { id: id(), from: "bot", text: heading(l) },
          {
            id: id(),
            from: "bot",
            text: `1. ${x.send_chase}\n${SAMPLE_DAY.supplier} · ${SAMPLE_DAY.billNo}`,
            draft: SAMPLE_DAY.draft,
            choices: [
              [
                { id: "approve", label: x.approve },
                { id: "skip", label: x.skip },
              ],
              [{ id: "why", label: x.why }],
            ],
          },
        ];
      case "/lang":
        return [
          {
            id: id(),
            from: "bot",
            text: x.choose_lang,
            choices: [
              CHAT_LANGS.slice(0, 2).map((c) => ({ id: `lang:${c.code}`, label: c.label })),
              CHAT_LANGS.slice(2).map((c) => ({ id: `lang:${c.code}`, label: c.label })),
            ],
          },
        ];
      default:
        return [{ ...makeHelp(l), id: id() }];
    }
  }

  function send(command: string) {
    setMsgs((m) => [...m, { id: id(), from: "me", text: command }, ...reply(command, lang)]);
  }

  function press(msgId: number, choice: Choice) {
    const x = CHAT_TEXTS[lang];
    let chosen = lang;
    let answer: Msg[] = [];
    if (choice.id.startsWith("lang:")) {
      const code = choice.id.slice(5);
      if (isChatLang(code)) chosen = code;
      answer = [{ id: id(), from: "bot", text: CHAT_TEXTS[chosen].lang_set }];
    } else if (choice.id === "approve") {
      answer = [
        {
          id: id(),
          from: "bot",
          text: fill(x.recorded, { name: SAMPLE_DAY.owner, date: SAMPLE_DAY.date, time: SAMPLE_DAY.time }),
        },
      ];
    } else if (choice.id === "skip") {
      answer = [{ id: id(), from: "bot", text: x.nothing_needed }];
    } else if (choice.id === "why") {
      const values = { billNo: SAMPLE_DAY.billNo, supplier: SAMPLE_DAY.supplier, amount: SAMPLE_DAY.stuck };
      answer = [{ id: id(), from: "bot", text: x.whyLines.map((line) => fill(line, values)).join("\n") }];
    }
    setLang(chosen);
    setMsgs((m) => [
      ...m.map((msg) => (msg.id === msgId && choice.id !== "why" ? { ...msg, done: true } : msg)),
      { id: id(), from: "me", text: choice.label },
      ...answer,
    ]);
  }

  return (
    <section aria-labelledby="telegram-demo-title" className="mt-10 grid items-center gap-8 lg:grid-cols-[1fr_400px]">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-bahi">{t("eyebrow")}</p>
        <h2 id="telegram-demo-title" className="mt-2 text-2xl font-semibold text-ink">
          {t("title")}
        </h2>
        <p className="mt-2 max-w-xl text-base leading-relaxed text-ink-soft">{t("body")}</p>
        <div className="mt-4 flex flex-wrap items-center gap-2" aria-label={t("langsLabel")}>
          <Languages className="size-4 text-ink-soft" aria-hidden="true" />
          {CHAT_LANGS.map((l) => (
            <button
              key={l.code}
              type="button"
              onClick={() => {
                setLang(l.code);
                setMsgs((m) => [...m, { id: id(), from: "bot", text: CHAT_TEXTS[l.code].lang_set }]);
              }}
              aria-pressed={lang === l.code}
              className={cn(
                "min-h-9 rounded-full border px-3 text-sm font-medium transition",
                lang === l.code
                  ? "border-ink bg-ink text-white"
                  : "border-paper-edge bg-surface text-ink hover:border-ink/50"
              )}
            >
              {l.label}
            </button>
          ))}
        </div>
        <div className="mt-5 flex flex-wrap items-center gap-3">
          <a
            href={BOT_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex min-h-11 items-center gap-2 rounded-full bg-[#2AABEE] px-5 text-sm font-semibold text-white shadow-xs hover:bg-[#229ED9] focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none"
          >
            <Send className="size-4" aria-hidden="true" />
            {t("openBot")}
            <ExternalLink className="size-3.5" aria-hidden="true" />
          </a>
          <span className="rounded-full border border-dashed border-ink/30 px-2.5 py-0.5 text-xs font-medium text-ink-soft">
            {t("simulated")}
          </span>
        </div>
        <p className="mt-3 max-w-xl text-sm leading-relaxed text-ink-soft">{t("linkNote")}</p>
      </div>

      <div
        role="region"
        aria-label={t("phoneLabel")}
        className="mx-auto flex h-[620px] w-full max-w-[360px] flex-col overflow-hidden rounded-[2.4rem] border-[10px] border-[#1d2330] bg-[#0f1a2b] shadow-[0_30px_60px_-30px_rgb(0_0_0/0.6)]"
      >
        <div className="flex items-center gap-3 bg-[#17233a] px-4 py-3">
          {/* eslint-disable-next-line @next/next/no-img-element -- small static mascot head */}
          <img src="/mascot/kaaval-head.svg" alt="" aria-hidden="true" className="size-9 rounded-full bg-white p-1" />
          <div className="leading-tight">
            <p className="text-sm font-semibold text-white">{BOT_NAME}</p>
            <p className="text-xs text-[#9AA6BD]">{`bot · ${t("simulatedShort")}`}</p>
          </div>
        </div>

        <div ref={scroller} aria-live="polite" className="flex flex-1 flex-col gap-2 overflow-y-auto px-3 py-3">
          {msgs.map((m) => (
            <div key={m.id} className={cn("flex flex-col gap-1.5", m.from === "me" ? "items-end" : "items-start")}>
              <p
                className={cn(
                  "max-w-[85%] whitespace-pre-line rounded-2xl px-3 py-2 text-[13px] leading-snug",
                  m.from === "me" ? "bg-[#8E5CF6] text-white" : "bg-[#22304a] text-[#EEF1F7]"
                )}
              >
                {m.text}
                {m.draft ? <span className="mt-2 block border-t border-white/15 pt-2">{m.draft}</span> : null}
              </p>
              {m.choices ? (
                <div className="flex w-[85%] flex-col gap-1.5">
                  {m.choices.map((row, i) => (
                    <div key={i} className="flex gap-1.5">
                      {row.map((c) => (
                        <button
                          key={c.id}
                          type="button"
                          disabled={m.done}
                          onClick={() => press(m.id, c)}
                          className="min-h-9 flex-1 rounded-lg bg-[#2b3a57] px-2 text-[13px] font-semibold text-white transition hover:bg-[#34466a] disabled:opacity-45"
                        >
                          {c.label}
                        </button>
                      ))}
                    </div>
                  ))}
                </div>
              ) : null}
            </div>
          ))}
        </div>

        <div className="border-t border-white/10 bg-[#17233a] px-3 pb-3 pt-2">
          <p className="mb-2 text-[11px] text-[#9AA6BD]">{t("inputHint")}</p>
          <div className="flex flex-wrap gap-1.5">
            {COMMANDS.map((c) => (
              <button
                key={c}
                type="button"
                onClick={() => send(c)}
                className="min-h-9 rounded-full bg-[#2AABEE]/15 px-3 text-[13px] font-semibold text-[#7cc8f2] hover:bg-[#2AABEE]/25"
              >
                {c}
              </button>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
