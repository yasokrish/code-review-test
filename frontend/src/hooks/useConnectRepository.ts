import { useCallback, useState } from "react";
import { connectRepository, getErrorMessage } from "@/api/client";
import { useRepositoryContext } from "@/context/RepositoryContext";
import type { RepositoryConfig } from "@/api/types";

export function useConnectRepository() {
  const { connect } = useRepositoryContext();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const connectRepo = useCallback(
    async (config: RepositoryConfig) => {
      setLoading(true);
      setError(null);
      try {
        const response = await connectRepository(config);
        if (response.success) {
          connect(config);
        }
        return response;
      } catch (err) {
        const message = getErrorMessage(err);
        setError(message);
        return null;
      } finally {
        setLoading(false);
      }
    },
    [connect],
  );

  return { connectRepo, loading, error, clearError: () => setError(null) };
}
