import { useNavigate } from "react-router-dom";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { EmptyState } from "@/components/common/EmptyState";
import type { ReviewHistoryEntry } from "@/api/types";

interface HistoryTableProps {
  history: ReviewHistoryEntry[];
}

export function HistoryTable({ history }: HistoryTableProps) {
  const navigate = useNavigate();

  return (
    <Card id="history">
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
          <ScrollArea className="w-full">
            <div className="overflow-x-auto">
              <table className="w-full min-w-[720px] text-sm">
                <thead>
                  <tr className="border-b border-white/10 text-left text-xs uppercase tracking-wider text-slate-500">
                    <th className="pb-3 pr-4 font-medium">PR Number</th>
                    <th className="pb-3 pr-4 font-medium">Repository</th>
                    <th className="pb-3 pr-4 font-medium">Files Reviewed</th>
                    <th className="pb-3 pr-4 font-medium">Critical</th>
                    <th className="pb-3 pr-4 font-medium">High</th>
                    <th className="pb-3 pr-4 font-medium">Medium</th>
                    <th className="pb-3 font-medium">Review Date</th>
                  </tr>
                </thead>
                <tbody>
                  {history.map((entry) => (
                    <tr
                      key={entry.id}
                      onClick={() => navigate(`/findings/${entry.id}`)}
                      className="cursor-pointer border-b border-white/5 transition-colors hover:bg-white/5"
                    >
                      <td className="py-3 pr-4">
                        <Badge variant="outline">#{entry.pr_number}</Badge>
                      </td>
                      <td className="py-3 pr-4 text-slate-300">{entry.repository}</td>
                      <td className="py-3 pr-4 tabular-nums text-slate-400">
                        {entry.result.files_reviewed.length}
                      </td>
                      <td className="py-3 pr-4">
                        <Badge variant="critical">{entry.severityCounts.critical ?? 0}</Badge>
                      </td>
                      <td className="py-3 pr-4">
                        <Badge variant="high">{entry.severityCounts.high ?? 0}</Badge>
                      </td>
                      <td className="py-3 pr-4">
                        <Badge variant="medium">{entry.severityCounts.medium ?? 0}</Badge>
                      </td>
                      <td className="py-3 text-slate-400">
                        {new Date(entry.reviewedAt).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </ScrollArea>
        )}
      </CardContent>
    </Card>
  );
}
