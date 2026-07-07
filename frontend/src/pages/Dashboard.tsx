import { useCallback, useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { useHealth } from "@/hooks/useHealth";
import { useRepository } from "@/hooks/useRepository";
import { usePullRequests } from "@/hooks/usePullRequests";
import { useReview } from "@/hooks/useReview";
import { useReviewHistory } from "@/hooks/useReviewHistory";
import { useRepositoryContext } from "@/context/RepositoryContext";
import { RepositoryCard } from "@/components/dashboard/RepositoryCard";
import { PullRequestList } from "@/components/dashboard/PullRequestList";
import { ReviewInput } from "@/components/dashboard/ReviewInput";
import { StatCards } from "@/components/dashboard/StatCards";
import { RepositoryHealth } from "@/components/dashboard/RepositoryHealth";
import { HistoryTable } from "@/components/dashboard/HistoryTable";
import { ReviewTrendsChart } from "@/components/charts/ReviewTrendsChart";
import { ReviewLoadingOverlay } from "@/components/review/ReviewLoadingOverlay";
import { countSecurityFindings } from "@/lib/storage";

export function Dashboard() {
  const navigate = useNavigate();
  const { repositorySlug } = useRepositoryContext();
  const { health } = useHealth();
  const { repo, loading: repoLoading, error: repoError } = useRepository();
  const {
    pullRequests,
    loading: prsLoading,
    error: prsError,
    refresh: refreshPrs,
  } = usePullRequests();
  const { result, loading: reviewLoading, loadingPhase, error: reviewError, runReview, clearError } =
    useReview();
  const { history, refresh: refreshHistory } = useReviewHistory();

  const [prNumber, setPrNumber] = useState("");

  const latestEntry = history[0];
  const findingsCount = result?.findings.length ?? latestEntry?.result.findings.length ?? 0;
  const criticalCount =
    result
      ? result.findings.filter((f) => f.severity === "critical").length
      : (latestEntry?.severityCounts.critical ?? 0);
  const securityCount = result
    ? countSecurityFindings(result)
    : latestEntry
      ? countSecurityFindings(latestEntry.result)
      : 0;

  const handleReview = useCallback(async () => {
    const num = parseInt(prNumber, 10);
    if (Number.isNaN(num) || num < 1) return;
    clearError();
    const response = await runReview(num);
    if (response) {
      refreshHistory();
      navigate(`/findings/${response.historyId}`);
    }
  }, [prNumber, runReview, clearError, refreshHistory, navigate]);

  const handleReviewPr = useCallback(
    async (num: number) => {
      setPrNumber(String(num));
      clearError();
      const response = await runReview(num);
      if (response) {
        refreshHistory();
        navigate(`/findings/${response.historyId}`);
      }
    },
    [runReview, clearError, refreshHistory, navigate],
  );

  return (
    <>
      <ReviewLoadingOverlay visible={reviewLoading} phase={loadingPhase} />

      <div className="mx-auto max-w-7xl space-y-6">
        {health?.status === "degraded" && (
          <motion.div
            initial={{ opacity: 0, y: -8 }}
            animate={{ opacity: 1, y: 0 }}
            className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-sm text-amber-200"
          >
            System is running in degraded mode. Some services may be unavailable.
          </motion.div>
        )}

        <StatCards
          repositorySlug={repositorySlug}
          openPrCount={pullRequests.length}
          findingsCount={findingsCount}
          criticalCount={criticalCount}
          securityCount={securityCount}
        />

        <div className="grid gap-4 lg:grid-cols-12">
          <div className="lg:col-span-4">
            <RepositoryCard
              repo={repo}
              health={health}
              loading={repoLoading}
              error={repoError}
              onRetry={() => {}}
            />
          </div>
          <div className="lg:col-span-8">
            <PullRequestList
              pullRequests={pullRequests}
              loading={prsLoading}
              error={prsError}
              reviewing={reviewLoading}
              onRefresh={refreshPrs}
              onReview={handleReviewPr}
            />
          </div>
        </div>

        <RepositoryHealth health={health} history={history} />

        <ReviewInput
          prNumber={prNumber}
          onPrNumberChange={setPrNumber}
          onReview={handleReview}
          loading={reviewLoading}
          error={reviewError}
        />

        <ReviewTrendsChart history={history} />
        <HistoryTable history={history} />
      </div>
    </>
  );
}
