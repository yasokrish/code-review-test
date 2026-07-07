import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { ArrowLeft, Loader2 } from "lucide-react";
import { motion } from "framer-motion";
import { getReviewById, updateReviewInHistory } from "@/lib/storage";
import { computeScores, countBySeverity, countByIssueType } from "@/lib/scores";
import { useRepositoryContext } from "@/context/RepositoryContext";
import { getReviewStatus } from "@/api/client";
import { Button } from "@/components/ui/button";
import { ReviewSummary } from "@/components/review/ReviewSummary";
import { FindingsList } from "@/components/review/FindingsList";
import { GitHubReviewLink } from "@/components/review/GitHubReviewLink";
import { FilesList } from "@/components/review/FilesList";
import { ScoreCards } from "@/components/dashboard/ScoreCards";
import { SeverityStats } from "@/components/dashboard/SeverityStats";
import { SeverityPieChart } from "@/components/charts/SeverityPieChart";
import { SeverityBarChart } from "@/components/charts/SeverityBarChart";
import { EmptyState } from "@/components/common/EmptyState";
import type { ReviewHistoryEntry } from "@/api/types";

export function Findings() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { credentials } = useRepositoryContext();
  const [entry, setEntry] = useState<ReviewHistoryEntry | null>(id ? getReviewById(id) : null);

  useEffect(() => {
    if (!id) return;
    setEntry(getReviewById(id));
  }, [id]);

  useEffect(() => {
    if (!id || !credentials || !entry || entry.result.ai_status !== "enhancing") return;

    const timer = window.setInterval(async () => {
      try {
        const enhanced = await getReviewStatus({
          ...credentials,
          pr_number: entry.result.pr_number,
        });
        if (enhanced.ai_status === "complete") {
          const updated = updateReviewInHistory(id, enhanced);
          if (updated) setEntry(updated);
        }
      } catch {
        // Static results remain visible while AI runs
      }
    }, 3000);

    return () => window.clearInterval(timer);
  }, [id, credentials, entry]);

  if (!entry) {
    return (
      <div className="mx-auto max-w-3xl py-12">
        <EmptyState
          title="Review not found"
          description="This review may have been cleared from your local history."
          action={{ label: "Back to Dashboard", onClick: () => navigate("/") }}
        />
      </div>
    );
  }

  const { result } = entry;
  const scores = computeScores(result);
  const severityCounts = countBySeverity(result.findings);
  const issueTypeCounts = countByIssueType(result.findings);
  const aiEnhancing = result.ai_status === "enhancing";

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="mx-auto max-w-7xl space-y-6"
    >
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="sm" onClick={() => navigate("/")}>
          <ArrowLeft className="h-4 w-4" />
          Back to Dashboard
        </Button>
        <div>
          <h2 className="text-lg font-semibold text-slate-100">
            Findings — PR #{result.pr_number}
          </h2>
          <p className="text-sm text-slate-500">{entry.repository}</p>
        </div>
      </div>

      {aiEnhancing && (
        <div className="flex items-center gap-3 rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-4 py-3 text-sm text-cyan-100">
          <Loader2 className="h-4 w-4 animate-spin shrink-0" />
          AI production review running — findings update automatically when complete.
        </div>
      )}

      <GitHubReviewLink url={result.github_review_url} />
      <ReviewSummary summary={result.summary} prNumber={result.pr_number} />
      <SeverityStats counts={severityCounts} />
      <ScoreCards scores={scores} />

      <div className="grid gap-4 lg:grid-cols-2">
        <SeverityPieChart data={issueTypeCounts} />
        <SeverityBarChart counts={severityCounts} />
      </div>

      <FilesList reviewed={result.files_reviewed} skipped={result.files_skipped} />
      <FindingsList findings={result.findings} />
    </motion.div>
  );
}
