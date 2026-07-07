import { motion } from "framer-motion";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { EmptyState } from "@/components/common/EmptyState";
import type { ReviewHistoryEntry } from "@/api/types";

interface ReviewHistoryPanelProps {
  history: ReviewHistoryEntry[];
  onSelect: (entry: ReviewHistoryEntry) => void;
}

export function ReviewHistoryPanel({ history, onSelect }: ReviewHistoryPanelProps) {
  return (
    <motion.div
      id="history"
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
    >
      <Card>
        <CardHeader>
          <CardTitle>Review History</CardTitle>
          <CardDescription>Past reviews stored locally in your browser</CardDescription>
        </CardHeader>
        <CardContent>
          {history.length === 0 ? (
            <EmptyState
              title="No review history yet"
              description="Run your first AI review to start building history."
            />
          ) : (
            <ScrollArea className="h-[240px] pr-3">
              <div className="space-y-2">
                {history.map((entry) => (
                  <button
                    key={entry.id}
                    type="button"
                    onClick={() => onSelect(entry)}
                    className="flex w-full items-center justify-between gap-3 rounded-lg border border-white/5 bg-white/[0.02] p-3 text-left transition-colors hover:bg-white/5"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <Badge variant="outline">PR #{entry.pr_number}</Badge>
                        <span className="text-xs text-slate-500">
                          {new Date(entry.reviewedAt).toLocaleString()}
                        </span>
                      </div>
                      <p className="mt-1 truncate text-sm text-slate-300">{entry.summary}</p>
                    </div>
                    <Badge
                      variant={
                        entry.scores.risk >= 70 ? "critical" : entry.scores.risk >= 40 ? "high" : "low"
                      }
                    >
                      Risk {entry.scores.risk}
                    </Badge>
                  </button>
                ))}
              </div>
            </ScrollArea>
          )}
        </CardContent>
      </Card>
    </motion.div>
  );
}
