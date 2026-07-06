import { useCallback, useState } from "react";
import { reviewPullRequestWithConfig, getErrorMessage } from "@/api/client";
import { useRepositoryContext } from "@/context/RepositoryContext";
import type { ReviewResult } from "@/api/types";
import { saveReviewToHistory } from "@/lib/storage";

export function useReview() {
  const { credentials } = useRepositoryContext();
  const [result, setResult] = useState<ReviewResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runReview = useCallback(
    async (prNumber: number) => {
      if (!credentials) {
        setError("Not connected to a repository");
        return null;
      }

      setLoading(true);
      setError(null);
      try {
        const data = await reviewPullRequestWithConfig({
          ...credentials,
          pr_number: prNumber,
        });
        setResult(data);
        const entry = saveReviewToHistory(data, `${credentials.owner}/${credentials.repository}`);
        return { result: data, historyId: entry.id };
      } catch (err) {
        setError(getErrorMessage(err));
        return null;
      } finally {
        setLoading(false);
      }
    },
    [credentials],
  );

  const setReviewResult = useCallback((r: ReviewResult | null) => {
    setResult(r);
    setError(null);
  }, []);

  const clearError = useCallback(() => setError(null), []);

  return {
    result,
    loading,
    error,
    runReview,
    setReviewResult,
    clearError,
  };
}
