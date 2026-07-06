import { useCallback, useEffect, useState } from "react";
import { listPullRequestsWithConfig, getErrorMessage } from "@/api/client";
import { useRepositoryContext } from "@/context/RepositoryContext";
import type { PullRequest } from "@/api/types";

export function usePullRequests() {
  const { credentials, isConnected } = useRepositoryContext();
  const [pullRequests, setPullRequests] = useState<PullRequest[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    if (!credentials || !isConnected) {
      setPullRequests([]);
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const data = await listPullRequestsWithConfig(credentials);
      setPullRequests(data);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [credentials, isConnected]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return { pullRequests, loading, error, refresh };
}
