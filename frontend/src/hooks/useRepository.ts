import { useMemo } from "react";
import { useRepositoryContext } from "@/context/RepositoryContext";
import type { RepositoryInfo } from "@/api/types";

export function useRepository() {
  const { credentials, repositorySlug, isConnected } = useRepositoryContext();

  const repo: RepositoryInfo | null = useMemo(() => {
    if (!credentials || !repositorySlug) return null;
    return {
      owner: credentials.owner,
      repository: credentials.repository,
      html_url: `https://github.com/${repositorySlug}`,
    };
  }, [credentials, repositorySlug]);

  return {
    repo,
    loading: false,
    error: isConnected ? null : "Not connected",
    refresh: () => {},
  };
}
