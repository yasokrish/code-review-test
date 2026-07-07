import type { ReviewHistoryEntry, ReviewResult } from "@/api/types";
import { computeScores, countByIssueType, countBySeverity } from "@/lib/scores";

const STORAGE_KEY = "ai-review-history";
const MAX_ENTRIES = 50;

export function loadReviewHistory(): ReviewHistoryEntry[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const entries = JSON.parse(raw) as ReviewHistoryEntry[];
    return entries.map((entry) => ({
      ...entry,
      repository: entry.repository ?? "unknown/unknown",
    }));
  } catch {
    return [];
  }
}

export function saveReviewToHistory(result: ReviewResult, repository: string): ReviewHistoryEntry {
  const entry: ReviewHistoryEntry = {
    id: crypto.randomUUID(),
    reviewedAt: new Date().toISOString(),
    pr_number: result.pr_number,
    repository,
    summary: result.summary,
    severityCounts: countBySeverity(result.findings),
    issueTypeCounts: countByIssueType(result.findings),
    scores: computeScores(result),
    github_review_url: result.github_review_url ?? undefined,
    result,
  };

  const history = loadReviewHistory();
  const updated = [entry, ...history.filter((h) => h.id !== entry.id)].slice(0, MAX_ENTRIES);
  localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
  return entry;
}

export function updateReviewInHistory(id: string, result: ReviewResult): ReviewHistoryEntry | null {
  const history = loadReviewHistory();
  const index = history.findIndex((h) => h.id === id);
  if (index < 0) return null;

  const existing = history[index];
  const updated: ReviewHistoryEntry = {
    ...existing,
    summary: result.summary,
    severityCounts: countBySeverity(result.findings),
    issueTypeCounts: countByIssueType(result.findings),
    scores: computeScores(result),
    github_review_url: result.github_review_url ?? existing.github_review_url,
    result,
  };
  history[index] = updated;
  localStorage.setItem(STORAGE_KEY, JSON.stringify(history));
  return updated;
}

export function getReviewById(id: string): ReviewHistoryEntry | null {
  return loadReviewHistory().find((h) => h.id === id) ?? null;
}

export function clearReviewHistory(): void {
  localStorage.removeItem(STORAGE_KEY);
}

export function getAverageRiskScore(history: ReviewHistoryEntry[], limit = 10): number {
  const recent = history.slice(0, limit);
  if (recent.length === 0) return 0;
  const sum = recent.reduce((acc, h) => acc + h.scores.risk, 0);
  return Math.round(sum / recent.length);
}

export function countSecurityFindings(result: ReviewResult): number {
  return result.findings.filter((f) => f.issue_type === "security").length;
}
