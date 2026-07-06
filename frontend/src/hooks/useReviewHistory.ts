import { useCallback, useEffect, useState } from "react";
import type { ReviewHistoryEntry } from "@/api/types";
import { loadReviewHistory } from "@/lib/storage";

export function useReviewHistory() {
  const [history, setHistory] = useState<ReviewHistoryEntry[]>([]);

  const refresh = useCallback(() => {
    setHistory(loadReviewHistory());
  }, []);

  useEffect(() => {
    refresh();
    const onStorage = (e: StorageEvent) => {
      if (e.key === "ai-review-history") refresh();
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, [refresh]);

  return { history, refresh };
}
