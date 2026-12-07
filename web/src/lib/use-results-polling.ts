import { useEffect, useState } from "react";
import { getDocumentResults, type ResultsOut } from "@/lib/api/documents";

export const POLL_INTERVAL_MS = 2_000;
export const POLL_LIMIT_MS = 120_000;

export type PollState = "idle" | "polling" | "finished" | "timed_out";

/**
 * Polls the results of one document until the run is DONE or FAILED, or the time limit passes.
 * `run` is null when there is nothing to wait for; a new number starts a new wait.
 * `onResults` must be stable (a state setter).
 */
export function useResultsPolling(
  documentId: number,
  run: number | null,
  onResults: (results: ResultsOut) => void
): PollState {
  const [ended, setEnded] = useState<{
    run: number;
    state: "finished" | "timed_out";
  } | null>(null);

  useEffect(() => {
    if (run === null) return;
    let active = true;
    let timer: number;

    const stop = () => {
      active = false;
      window.clearTimeout(timer);
      window.clearTimeout(limit);
    };
    const limit = window.setTimeout(() => {
      stop();
      setEnded({ run, state: "timed_out" });
    }, POLL_LIMIT_MS);

    const poll = async () => {
      try {
        const results = await getDocumentResults(documentId);
        if (!active) return;
        if (results) {
          onResults(results);
          if (results.status !== "PROCESSING") {
            stop();
            setEnded({ run, state: "finished" });
            return;
          }
        }
      } catch {
        // A dropped request is not the end of the run: try again until the limit.
        if (!active) return;
      }
      timer = window.setTimeout(() => void poll(), POLL_INTERVAL_MS);
    };
    timer = window.setTimeout(() => void poll(), POLL_INTERVAL_MS);

    return stop;
  }, [documentId, run, onResults]);

  if (run === null) return "idle";
  return ended?.run === run ? ended.state : "polling";
}
