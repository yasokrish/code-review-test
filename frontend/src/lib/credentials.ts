const CREDENTIALS_KEY = "ai-review-credentials";

export interface StoredCredentials {
  owner: string;
  repository: string;
  github_token: string;
}

export function getCredentials(): StoredCredentials | null {
  try {
    const raw = sessionStorage.getItem(CREDENTIALS_KEY);
    if (!raw) return null;
    return JSON.parse(raw) as StoredCredentials;
  } catch {
    return null;
  }
}

export function setCredentials(credentials: StoredCredentials): void {
  sessionStorage.setItem(CREDENTIALS_KEY, JSON.stringify(credentials));
}

export function clearCredentials(): void {
  sessionStorage.removeItem(CREDENTIALS_KEY);
}

export function hasCredentials(): boolean {
  const creds = getCredentials();
  return Boolean(creds?.owner && creds?.repository && creds?.github_token);
}

export function getRepositorySlug(): string | null {
  const creds = getCredentials();
  if (!creds) return null;
  return `${creds.owner}/${creds.repository}`;
}
