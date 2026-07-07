import { useCallback, useRef, useState } from "react";
import {
  getReviewStatus,
  getErrorMessage,
  reviewPullRequestWithConfig,
} from "@/api/client";
import { useRepositoryContext } from "@/context/RepositoryContext";
import type { ReviewResult } from "@/api/types";
import { saveReviewToHistory, updateReviewInHistory } from "@/lib/storage";

const POLL_INTERVAL_MS = 3000;
const MAX_POLLS = 60;

export function useReview() {
  const { credentials } = useRepositoryContext();
  const [result, setResult] = useState<ReviewResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [loadingPhase, setLoadingPhase] = useState<"scanning" | "ready" | "enhancing">("scanning");
  const [error, setError] = useState<string | null>(null);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const stopPolling = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
  }, []);

  const pollForEnhancement = useCallback(
    (historyId: string, prNumber: number) => {
      if (!credentials) return;
      stopPolling();

      let polls = 0;
      pollRef.current = setInterval(async () => {
        polls += 1;
        if (polls > MAX_POLLS) {
          stopPolling();
          return;
        }
        try {
          const enhanced = await getReviewStatus({
            ...credentials,
            pr_number: prNumber,
          });
          if (enhanced.ai_status === "complete") {
            setResult(enhanced);
            updateReviewInHistory(historyId, enhanced);
            stopPolling();
          }
        } catch {
          // Keep polling until complete or max attempts
        }
      }, POLL_INTERVAL_MS);
    },
    [credentials, stopPolling],
  );

  const runReview = useCallback(
    async (prNumber: number) => {
      if (!credentials) {
        setError("Not connected to a repository");
        return null;
      }

      stopPolling();
      setLoading(true);
      setLoadingPhase("scanning");
      setError(null);

      try {
        const data = await reviewPullRequestWithConfig({
          ...credentials,
          pr_number: prNumber,
        });

        setResult(data);
        const entry = saveReviewToHistory(
          data,
          `${credentials.owner}/${credentials.repository}`,
        );

        if (data.ai_status === "enhancing") {
          setLoadingPhase("ready");
          setTimeout(() => setLoading(false), 600);
          pollForEnhancement(entry.id, prNumber);
        } else {
          setLoading(false);
        }

        return { result: data, historyId: entry.id };
      } catch (err) {
        setError(getErrorMessage(err));
        setLoading(false);
        return null;
      }
    },
    [credentials, pollForEnhancement, stopPolling],
  );

  const setReviewResult = useCallback((r: ReviewResult | null) => {
    setResult(r);
    setError(null);
  }, []);

  const clearError = useCallback(() => setError(null), []);

  return {
    result,
    loading,
    loadingPhase,
    error,
    runReview,
    setReviewResult,
    clearError,
  };
}
