import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import {
  clearCredentials,
  getCredentials,
  setCredentials,
  type StoredCredentials,
} from "@/lib/credentials";

interface RepositoryContextValue {
  credentials: StoredCredentials | null;
  repositorySlug: string | null;
  isConnected: boolean;
  connect: (credentials: StoredCredentials) => void;
  disconnect: () => void;
  refresh: () => void;
}

const RepositoryContext = createContext<RepositoryContextValue | null>(null);

export function RepositoryProvider({ children }: { children: ReactNode }) {
  const [credentials, setCredentialsState] = useState<StoredCredentials | null>(() =>
    getCredentials(),
  );

  const refresh = useCallback(() => {
    setCredentialsState(getCredentials());
  }, []);

  const connect = useCallback((creds: StoredCredentials) => {
    setCredentials(creds);
    setCredentialsState(creds);
  }, []);

  const disconnect = useCallback(() => {
    clearCredentials();
    setCredentialsState(null);
  }, []);

  const value = useMemo(
    () => ({
      credentials,
      repositorySlug: credentials
        ? `${credentials.owner}/${credentials.repository}`
        : null,
      isConnected: Boolean(
        credentials?.owner && credentials?.repository && credentials?.github_token,
      ),
      connect,
      disconnect,
      refresh,
    }),
    [credentials, connect, disconnect, refresh],
  );

  return <RepositoryContext.Provider value={value}>{children}</RepositoryContext.Provider>;
}

export function useRepositoryContext() {
  const ctx = useContext(RepositoryContext);
  if (!ctx) {
    throw new Error("useRepositoryContext must be used within RepositoryProvider");
  }
  return ctx;
}
