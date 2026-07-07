import axios from "axios";
import type {
  ConnectRepositoryResponse,
  HealthStatus,
  PullRequest,
  RepositoryConfig,
  RepositoryInfo,
  RepositoryReviewResponse,
  ReviewPRRequest,
  ReviewResult,
} from "./types";

const DEFAULT_TIMEOUT_MS = 30_000;
// Reviews run many sequential Ollama calls — no client-side timeout.
const REVIEW_TIMEOUT_MS = 0;

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? "/api",
  timeout: DEFAULT_TIMEOUT_MS,
});

const reviewApi = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? "/api",
  timeout: REVIEW_TIMEOUT_MS,
});

export const getHealth = () => api.get<HealthStatus>("/health").then((r) => r.data);

export const connectRepository = (config: RepositoryConfig) =>
  api.post<ConnectRepositoryResponse>("/connect-repository", config).then((r) => r.data);

export const listPullRequestsWithConfig = (config: RepositoryConfig) =>
  api.post<PullRequest[]>("/repository/pull-requests", config).then((r) => r.data);

export const reviewPullRequestWithConfig = (request: ReviewPRRequest) =>
  reviewApi.post<ReviewResult>("/review/pr", request).then((r) => r.data);

export const getReviewStatus = (request: ReviewPRRequest) =>
  api.post<ReviewResult>("/review/pr/status", request).then((r) => r.data);

// Legacy env-based endpoints (optional fallback)
export const getRepositoryInfo = () =>
  api.get<RepositoryInfo>("/repository/info").then((r) => r.data);

export const getPullRequests = () =>
  api.get<PullRequest[]>("/pull-requests").then((r) => r.data);

export const reviewPullRequest = (prNumber: number) =>
  reviewApi.post<ReviewResult>(`/review/pr/${prNumber}`).then((r) => r.data);

export const reviewRepository = () =>
  reviewApi.post<RepositoryReviewResponse>("/review/repository").then((r) => r.data);

export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (error.code === "ECONNABORTED") {
      return "Review request timed out. Large PRs can take several minutes — please try again or use a smaller PR.";
    }
    return error.message;
  }
  if (error instanceof Error) return error.message;
  return "An unexpected error occurred";
}

export default api;
