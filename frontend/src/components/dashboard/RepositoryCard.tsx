import { ExternalLink, Github, GitBranch, LogOut } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useRepositoryContext } from "@/context/RepositoryContext";
import { isGitHubOperational } from "@/lib/health";
import type { HealthStatus, RepositoryInfo } from "@/api/types";

interface RepositoryCardProps {
  repo: RepositoryInfo | null;
  health: HealthStatus | null;
  loading: boolean;
  error: string | null;
  onRetry: () => void;
}

export function RepositoryCard({ repo, health, loading, error }: RepositoryCardProps) {
  const navigate = useNavigate();
  const { disconnect } = useRepositoryContext();

  const handleDisconnect = () => {
    disconnect();
    navigate("/connect");
  };
  if (loading) {
    return (
      <Card>
        <CardHeader>
          <Skeleton className="h-5 w-36" />
          <Skeleton className="h-4 w-48" />
        </CardHeader>
        <CardContent className="space-y-3">
          <Skeleton className="h-4 w-full" />
          <Skeleton className="h-8 w-28" />
        </CardContent>
      </Card>
    );
  }

  if (error || !repo) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Repository</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-slate-400">Not connected. Go to Connect to link a repository.</p>
          <Button variant="secondary" size="sm" className="mt-3" onClick={() => navigate("/connect")}>
            Connect Repository
          </Button>
        </CardContent>
      </Card>
    );
  }

  const githubOk = isGitHubOperational(health?.github);

  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.3 }}>
      <Card className="gradient-border h-full">
        <CardHeader>
          <div className="flex items-start justify-between">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-white/10">
                <Github className="h-5 w-5 text-slate-300" />
              </div>
              <div>
                <CardTitle className="text-base">
                  {repo.owner}/{repo.repository}
                </CardTitle>
                <CardDescription>Connected repository</CardDescription>
              </div>
            </div>
            <Badge variant={githubOk ? "default" : "high"}>
              {githubOk ? "Connected" : "Disconnected"}
            </Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-2 text-sm text-slate-400">
            <GitBranch className="h-4 w-4" />
            <span>GitHub Integration Active</span>
          </div>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" asChild>
              <a href={repo.html_url} target="_blank" rel="noopener noreferrer">
                <ExternalLink className="h-3.5 w-3.5" />
                View on GitHub
              </a>
            </Button>
            <Button variant="ghost" size="sm" onClick={handleDisconnect}>
              <LogOut className="h-3.5 w-3.5" />
              Disconnect
            </Button>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}
