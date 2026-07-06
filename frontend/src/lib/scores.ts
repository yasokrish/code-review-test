import type { ReviewFinding, ReviewResult, ReviewScores, Severity } from "@/api/types";

const WEIGHT: Record<Severity, number> = {
  critical: 25,
  high: 15,
  medium: 8,
  low: 3,
  info: 1,
};

const QUALITY_TYPES = new Set([
  "quality",
  "readability",
  "maintainability",
  "best_practice",
]);

function weightedSum(findings: ReviewFinding[]): number {
  return findings.reduce((sum, f) => sum + WEIGHT[f.severity], 0);
}

export function computeScores(result: ReviewResult): ReviewScores {
  const { findings, files_reviewed } = result;

  const risk = Math.min(100, weightedSum(findings));

  const securityFindings = findings.filter((f) => f.issue_type === "security");
  const security = Math.max(0, 100 - weightedSum(securityFindings) * 2);

  const qualityFindings = findings.filter((f) => QUALITY_TYPES.has(f.issue_type));
  const quality = Math.max(0, 100 - weightedSum(qualityFindings) * 1.5);

  const complexity = Math.min(100, files_reviewed.length * 4 + findings.length * 2);

  return {
    risk: Math.round(risk),
    security: Math.round(security),
    quality: Math.round(quality),
    complexity: Math.round(complexity),
  };
}

export function countBySeverity(findings: ReviewFinding[]): Record<Severity, number> {
  const counts: Record<Severity, number> = {
    critical: 0,
    high: 0,
    medium: 0,
    low: 0,
    info: 0,
  };
  for (const f of findings) {
    counts[f.severity]++;
  }
  return counts;
}

export function countByIssueType(findings: ReviewFinding[]): Record<string, number> {
  const counts: Record<string, number> = {};
  for (const f of findings) {
    counts[f.issue_type] = (counts[f.issue_type] ?? 0) + 1;
  }
  return counts;
}

export function getScoreColor(score: number, inverted = false): string {
  const value = inverted ? 100 - score : score;
  if (value >= 70) return "text-emerald-400";
  if (value >= 40) return "text-amber-400";
  return "text-red-400";
}

export function getScoreRingColor(score: number, inverted = false): string {
  const value = inverted ? 100 - score : score;
  if (value >= 70) return "#34d399";
  if (value >= 40) return "#fbbf24";
  return "#f87171";
}
