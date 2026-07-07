import { ExternalLink, RefreshCw } from "lucide-react";
import { motion } from "framer-motion";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState } from "@/components/common/EmptyState";
import type { PullRequest } from "@/api/types";

interface PullRequestListProps {
  pullRequests: PullRequest[];
  loading: boolean;
  error: string | null;
  reviewing: boolean;
  onRefresh: () => void;
  onReview: (prNumber: number) => void;
}

export function PullRequestList({
  pullRequests,
  loading,
  error,
  reviewing,
  onRefresh,
  onReview,
}: PullRequestListProps) {
  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.3, delay: 0.05 }}>
      <Card className="h-full">
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <CardTitle>Open Pull Requests</CardTitle>
              <CardDescription>
                {loading ? "Loading..." : `${pullRequests.length} open PR${pullRequests.length !== 1 ? "s" : ""}`}
              </CardDescription>
            </div>
            <div className="flex gap-2">
              <Button variant="ghost" size="icon" onClick={onRefresh} disabled={loading}>
                <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
              </Button>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="space-y-2">
              {Array.from({ length: 3 }).map((_, i) => (
                <Skeleton key={i} className="h-14 w-full" />
              ))}
            </div>
          ) : error ? (
            <EmptyState
              variant="error"
              title="Failed to load pull requests"
              description={error}
              action={{ label: "Retry", onClick: onRefresh }}
            />
          ) : pullRequests.length === 0 ? (
            <EmptyState
              title="No open pull requests"
              description="There are no open PRs to review in this repository."
            />
          ) : (
            <ScrollArea className="h-[280px] pr-3">
              <div className="space-y-2">
                {pullRequests.map((pr) => (
                  <div
                    key={pr.number}
                    className="flex items-center justify-between gap-3 rounded-lg border border-white/5 bg-white/[0.02] p-3 transition-colors hover:bg-white/5"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2">
                        <Badge variant="outline" className="shrink-0">
                          #{pr.number}
                        </Badge>
                        <span className="truncate text-sm font-medium text-slate-200">{pr.title}</span>
                      </div>
                      {pr.user_login && (
                        <p className="mt-1 text-xs text-slate-500">by {pr.user_login}</p>
                      )}
                    </div>
                    <div className="flex shrink-0 gap-1">
                      <Button variant="ghost" size="icon" asChild>
                        <a href={pr.html_url} target="_blank" rel="noopener noreferrer" aria-label="Open PR">
                          <ExternalLink className="h-3.5 w-3.5" />
                        </a>
                      </Button>
                      <Button
                        variant="secondary"
                        size="sm"
                        onClick={() => onReview(pr.number)}
                        disabled={reviewing}
                      >
                        Review
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            </ScrollArea>
          )}
        </CardContent>
      </Card>
    </motion.div>
  );
}
