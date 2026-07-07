export interface RepositoryConfig {
  owner: string;
  repository: string;
  github_token: string;
}

export interface ReviewPRRequest extends RepositoryConfig {
  pr_number: number;
}

export interface ConnectRepositoryResponse {
  success: boolean;
  repository: string;
}

export type IssueType =
  | "bug"
  | "security"
  | "performance"
  | "quality"
  | "readability"
  | "maintainability"
  | "best_practice"
  | "refactor";

export type Severity = "critical" | "high" | "medium" | "low" | "info";

export interface ReviewFinding {
  issue_type: IssueType;
  severity: Severity;
  category?: string;
  file: string;
  line?: number | null;
  explanation: string;
  impact?: string;
  production_risk?: string;
  recommendation: string;
  suggested_fix: string;
  confidence?: string;
}

export interface ReviewResult {
  pr_number: number;
  summary: string;
  findings: ReviewFinding[];
  files_reviewed: string[];
  files_skipped: string[];
  overall_risk?: string;
  issue_counts?: Record<string, number>;
  categories_checked?: string[];
  ai_status?: "complete" | "enhancing" | "skipped" | "failed";
  github_review_id?: number | null;
  github_review_url?: string | null;
}

export interface RepositoryReviewResponse {
  reviewed_count: number;
  results: ReviewResult[];
}

export interface PullRequest {
  number: number;
  title: string;
  state: string;
  html_url: string;
  head_sha: string;
  user_login?: string | null;
}

export interface RepositoryInfo {
  owner: string;
  repository: string;
  html_url: string;
}

export interface HealthStatus {
  status: "ok" | "degraded";
  github: "ok" | "dynamic" | "ready" | "error" | "unknown" | string;
  ollama: string;
  github_error?: string;
  ollama_error?: string;
  ollama_warning?: string;
  ollama_models?: string[];
}

export interface ReviewScores {
  risk: number;
  security: number;
  quality: number;
  complexity: number;
}

export interface ReviewHistoryEntry {
  id: string;
  reviewedAt: string;
  pr_number: number;
  repository: string;
  summary: string;
  severityCounts: Record<string, number>;
  issueTypeCounts: Record<string, number>;
  scores: ReviewScores;
  github_review_url?: string;
  result: ReviewResult;
}

export const SEVERITY_ORDER: Record<Severity, number> = {
  critical: 0,
  high: 1,
  medium: 2,
  low: 3,
  info: 4,
};

export const ISSUE_TYPE_LABELS: Record<IssueType, string> = {
  bug: "Bug",
  security: "Security",
  performance: "Performance",
  quality: "Quality",
  readability: "Readability",
  maintainability: "Maintainability",
  best_practice: "Best Practice",
  refactor: "Refactor",
};
