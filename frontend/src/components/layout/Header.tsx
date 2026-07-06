import { useNavigate } from "react-router-dom";
import { RefreshCw, Shield, LogOut } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { MobileNav } from "./MobileNav";
import { useRepositoryContext } from "@/context/RepositoryContext";
import type { HealthStatus } from "@/api/types";
import { isGitHubOperational } from "@/lib/health";
import { cn } from "@/lib/utils";

interface HeaderProps {
  onNavigate: (path: string, hash?: string) => void;
  health: HealthStatus | null;
  onRefresh: () => void;
  refreshing?: boolean;
}

function StatusDot({ ok }: { ok: boolean }) {
  return (
    <span
      className={cn(
        "inline-block h-2 w-2 rounded-full",
        ok
          ? "bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.6)]"
          : "bg-red-400 shadow-[0_0_8px_rgba(248,113,113,0.6)]",
      )}
    />
  );
}

export function Header({
  onNavigate,
  health,
  onRefresh,
  refreshing,
}: HeaderProps) {
  const navigate = useNavigate();
  const { disconnect, repositorySlug } = useRepositoryContext();

  const githubOk = isGitHubOperational(health?.github);
  const ollamaOk = health?.ollama === "ok";

  const handleDisconnect = () => {
    disconnect();
    navigate("/connect");
  };

  return (
    <header className="sticky top-0 z-40 flex h-16 items-center justify-between border-b border-white/10 bg-slate-950/70 px-4 backdrop-blur-xl lg:px-6">
      <div className="flex items-center gap-3">
        <MobileNav onNavigate={onNavigate} />
        <div className="flex items-center gap-3">
          <div className="hidden h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-cyan-400 to-violet-500 lg:flex">
            <Shield className="h-5 w-5 text-slate-950" />
          </div>
          <div>
            <h1 className="text-base font-semibold text-slate-100 lg:text-lg">
              <span className="gradient-text">AI Code Review</span> Agent
            </h1>
            <p className="hidden text-xs text-slate-500 sm:block">
              {repositorySlug ?? "No repository connected"}
            </p>
          </div>
        </div>
      </div>

      <div className="flex items-center gap-2">
        <div className="hidden items-center gap-2 sm:flex">
          <Badge variant="outline" className="gap-1.5">
            <StatusDot ok={githubOk} />
            GitHub
          </Badge>
          <Badge variant="outline" className="gap-1.5">
            <StatusDot ok={ollamaOk} />
            Ollama
          </Badge>
        </div>
        <Button variant="ghost" size="icon" onClick={onRefresh} disabled={refreshing} aria-label="Refresh">
          <RefreshCw className={cn("h-4 w-4", refreshing && "animate-spin")} />
        </Button>
        <Button variant="ghost" size="sm" onClick={handleDisconnect} className="hidden sm:flex">
          <LogOut className="h-4 w-4" />
          Disconnect
        </Button>
        <Button variant="ghost" size="icon" onClick={handleDisconnect} className="sm:hidden" aria-label="Disconnect">
          <LogOut className="h-4 w-4" />
        </Button>
      </div>
    </header>
  );
}
