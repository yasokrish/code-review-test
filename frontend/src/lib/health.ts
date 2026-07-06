export function isGitHubOperational(github?: string): boolean {
  return github === "ok" || github === "dynamic" || github === "ready";
}
