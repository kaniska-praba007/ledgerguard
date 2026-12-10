"use client";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Check, FileUp } from "lucide-react";
import { Link } from "@/i18n/navigation";
import { PASSPORT_ID, UPLOADS } from "@/lib/mock/story/fixtures";
import { stampNow, updateStoryState } from "@/lib/mock/story/store";
import type { DataBadge, UploadRecord } from "@/lib/story/types";
import { billById, supplierById, useStory } from "@/lib/story/use-story";
import { formatStoryDate, rupees } from "@/lib/story/format";
import { cn } from "cn";

type FindingKey =
  | "billsSet"
  | "billsRate"
  | "imsMissing"
  | "imsUnknown"
  | "nov2bCredit"
  | "nov2bMissing"
  | "dec2bPresent";

/** Which translated findings belong to which sample upload (figures from the fixtures). */
const FINDINGS: Record<string, { key: FindingKey; amount?: string }[]> = {
  "upload-bills-nov": [{ key: "billsSet" }, { key: "billsRate" }],
  "upload-ims-nov": [
    { key: "imsMissing", amount: "9000.00" },
    { key: "imsUnknown", amount: "7200.00" },
  ],
  "upload-2b-nov": [
    { key: "nov2bCredit", amount: "59000.00" },
    { key: "nov2bMissing", amount: "9000.00" },
  ],
  "upload-2b-dec": [{ key: "dec2bPresent", amount: "9000.00" }],
};

interface LocalFile {
  name: string;
  size: number;
  sha256: string;
}

async function sha256Hex(file: File): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", await file.arrayBuffer());
  return Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, "0")).join("");
}

/** M1: Lakshmi's upload centre for one client. Every row says where its data came from. */
export function UploadsScreen() {
  const t = useTranslations("story.munim");
  const locale = useLocale();
  const { story, state } = useStory();
  const [files, setFiles] = useState<LocalFile[]>([]);
  const d = (iso: string, style: "weekday" | "day" = "day") => formatStoryDate(iso, locale, style);
  const month = (period: string) => formatStoryDate(`${period}-01`, locale, "month");
  const personName = (id?: string) => story.people.find((p) => p.id === id)?.name ?? "";

  const onFiles = async (list: FileList | null) => {
    if (!list) return;
    const added = await Promise.all(
      Array.from(list).map(async (f) => ({ name: f.name, size: f.size, sha256: await sha256Hex(f) }))
    );
    setFiles((prev) => [...prev, ...added]);
  };

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_22rem]">
      <section aria-labelledby="uploads-title">
        <h1 id="uploads-title" className="text-xl font-semibold">
          {t("title", { client: story.business.name })}
        </h1>
        <p className="text-sm text-ink-soft">{t("period", { month: month(story.month.period) })}</p>

        <ul className="mt-4 divide-y divide-ink/10 border-y border-ink/10 bg-white">
          {UPLOADS.map((u) => renderRow(u))}
          {files.map((f) => (
            <li key={f.sha256 + f.name} className="grid gap-1 px-4 py-3 sm:grid-cols-[1fr_auto]">
              <div>
                <p className="font-medium">{f.name}</p>
                <p className="text-sm text-ink-soft">{t("addedNote")}</p>
                <p className="mt-1 text-xs text-ink-soft">
                  {t("fingerprint")}: <span className="font-mono break-all">{f.sha256}</span>
                </p>
              </div>
              <Badge badge="USER_UPLOADED" />
            </li>
          ))}
        </ul>

        <label className="mt-4 flex cursor-pointer flex-col items-start gap-2 border border-dashed border-ink/30 bg-white/60 px-4 py-4 hover:bg-white focus-within:ring-2 focus-within:ring-brass">
          <span className="flex items-center gap-2 font-medium">
            <FileUp className="size-4" />
            {t("addTitle")}
          </span>
          <span className="text-sm text-ink-soft">{t("addHint")}</span>
          <input type="file" multiple className="sr-only" onChange={(e) => onFiles(e.target.files)} />
          <span className="rounded border border-ink/30 bg-white px-3 py-1 text-sm">{t("addButton")}</span>
        </label>
      </section>

      {renderTodo()}
    </div>
  );

  function renderRow(u: UploadRecord) {
    const done = !!u.at && story.asOf >= u.at;
    if (u.roadmap) {
      return (
        <li key={u.id} className="grid gap-1 px-4 py-3 text-ink-soft sm:grid-cols-[1fr_auto]">
          <div>
            <p className="font-medium">{t(`kinds.${u.kind}`)}</p>
            <p className="text-sm">{t("comingSoonBody")}</p>
          </div>
          <span className="self-start rounded-sm border border-ink/25 px-1.5 text-xs">{t("comingSoon")}</span>
        </li>
      );
    }
    return (
      <li key={u.id} className={cn("grid gap-1 px-4 py-3 sm:grid-cols-[1fr_auto]", !done && "text-ink-soft")}>
        <div>
          <p className="font-medium">
            {t(`kinds.${u.kind}`)}{" "}
            {u.period && <span className="font-normal text-ink-soft">{t("forMonth", { month: month(u.period) })}</span>}
          </p>
          <p className="text-sm text-ink-soft">
            {done ? t("uploadedBy", { date: d(u.at!), name: personName(u.by) }) : t("expected", { date: d(u.at!, "weekday") })}
            {done && u.fileName && <span className="ml-2 font-mono text-xs">{u.fileName}</span>}
          </p>
          {done && (
            <ul className="mt-1 list-disc space-y-0.5 pl-5 text-sm">
              {(FINDINGS[u.id] ?? []).map((f) => (
                <li key={f.key}>{t(`findings.${f.key}`, { amount: f.amount ? rupees(f.amount) : "" })}</li>
              ))}
            </ul>
          )}
        </div>
        {done && u.badge && <Badge badge={u.badge} />}
      </li>
    );
  }

  function renderTodo() {
    const { chase, unknownRecord: rec } = story;
    const bill = billById(story, chase.billId);
    const supplier = supplierById(story, chase.supplierId);
    const chaseStatus =
      chase.stage === "closed"
        ? t("chaseClosed", { date: d(chase.verifiedOn!) })
        : chase.stage === "missed"
          ? t("chaseMissed", { date: d("2026-12-11") })
          : state.chaseOpened
            ? t("chaseOpened", { date: d(state.chaseOpened.on) })
            : t("chaseNotYet", { date: d(chase.fixBy, "weekday") });

    return (
      <aside aria-labelledby="todo-title" className="self-start border border-ink/15 bg-white">
        <h2 id="todo-title" className="border-b border-ink/10 px-4 py-2 font-semibold">
          {t("todoTitle")}
        </h2>
        <ul className="divide-y divide-ink/10 text-sm">
          <li className="px-4 py-3">
            <p>{t("chaseItem", { billNo: bill.invoiceNumber, supplier: supplier.name, amount: rupees(chase.amountAtStake) })}</p>
            <p className={cn("mt-1", chase.stage === "closed" ? "text-settled" : "text-ink-soft")}>{chaseStatus}</p>
          </li>
          {rec && (
            <li className="px-4 py-3">
              <p>{t("imsItem", { amount: rupees(rec.tax) })}</p>
              {state.unknownChoice ? (
                <>
                  <p className="mt-1 font-medium">{t("imsOwnerSaid", { choice: state.unknownChoice.choice })}</p>
                  {state.imsActedOnPortal ? (
                    <p className="mt-1 flex items-center gap-1 text-settled">
                      <Check className="size-4" />
                      {t("imsDoneNote", {
                        name: personName("lakshmi"),
                        date: d(state.imsActedOnPortal.on),
                        time: state.imsActedOnPortal.time,
                      })}
                    </p>
                  ) : (
                    <div className="mt-1">
                      <p className="text-ink-soft">{t("imsPortal")}</p>
                      <button
                        type="button"
                        onClick={() => updateStoryState((s) => ({ imsActedOnPortal: stampNow("lakshmi", s.date) }))}
                        className="mt-1.5 rounded border border-ink/30 px-3 py-1 hover:bg-ink/5"
                      >
                        {t("imsDone")}
                      </button>
                    </div>
                  )}
                </>
              ) : (
                <p className="mt-1 text-red-ink">
                  {rec.status === "deemed_accepted"
                    ? t("imsDeemed", { date: d(rec.deemedAcceptOn) })
                    : t("imsAwaiting", { date: d(rec.deemedAcceptOn, "weekday") })}
                </p>
              )}
            </li>
          )}
          <li className="px-4 py-3">
            <p>{t("rateItem")}</p>
          </li>
        </ul>
        <p className="border-t border-ink/10 px-4 py-2 text-sm">
          <Link href={`/ca/passport/${PASSPORT_ID}`} locale="en" className="underline decoration-ink/30 underline-offset-4">
            {t("openPassport")}
          </Link>
        </p>
      </aside>
    );
  }
}

function Badge({ badge }: { badge: DataBadge }) {
  return (
    <span
      className={cn(
        "self-start rounded-sm border px-1.5 text-xs font-semibold tracking-wide",
        badge === "SAMPLE" ? "border-brass text-brass" : "border-stamp text-stamp"
      )}
    >
      {badge === "SAMPLE" ? "SAMPLE" : "USER-UPLOADED"}
    </span>
  );
}
