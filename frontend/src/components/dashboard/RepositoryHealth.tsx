import { Activity, AlertTriangle, Brain, Server } from "lucide-react";
import { motion } from "framer-motion";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import type { HealthStatus } from "@/api/types";
import { getAverageRiskScore } from "@/lib/storage";
import type { ReviewHistoryEntry } from "@/api/types";

interface RepositoryHealthProps {
  health: HealthStatus | null;
  history: ReviewHistoryEntry[];
}

export function RepositoryHealth({ health, history }: RepositoryHealthProps) {
  const avgRisk = getAverageRiskScore(history);
  const totalFindings = history.reduce(
    (sum, h) => sum + Object.values(h.severityCounts).reduce((a, b) => a + b, 0),
    0,
  );

  const healthScore = health?.status === "ok" ? 100 : health?.status === "degraded" ? 60 : 0;

  return (
    <motion.div
      id="health"
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
    >
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle>Repository Health</CardTitle>
              <CardDescription>System status and review metrics</CardDescription>
            </div>
            {health?.status === "degraded" && (
              <Badge variant="high">
                <AlertTriangle className="mr-1 h-3 w-3" />
                Degraded
              </Badge>
            )}
          </div>
        </CardHeader>
        <CardContent className="space-y-5">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="flex items-center gap-3 rounded-lg border border-white/5 bg-white/[0.02] p-3">
              <Server className="h-5 w-5 text-cyan-400" />
              <div>
                <p className="text-xs text-slate-500">GitHub</p>
                <p className="text-sm font-medium capitalize text-slate-200">{health?.github ?? "—"}</p>
              </div>
            </div>
            <div className="flex items-center gap-3 rounded-lg border border-white/5 bg-white/[0.02] p-3">
              <Brain className="h-5 w-5 text-violet-400" />
              <div>
                <p className="text-xs text-slate-500">Ollama</p>
                <p className="text-sm font-medium capitalize text-slate-200">{health?.ollama ?? "—"}</p>
              </div>
            </div>
            <div className="flex items-center gap-3 rounded-lg border border-white/5 bg-white/[0.02] p-3">
              <Activity className="h-5 w-5 text-amber-400" />
              <div>
                <p className="text-xs text-slate-500">Avg Risk (10 reviews)</p>
                <p className="text-sm font-medium text-slate-200">{avgRisk || "—"}</p>
              </div>
            </div>
            <div className="flex items-center gap-3 rounded-lg border border-white/5 bg-white/[0.02] p-3">
              <AlertTriangle className="h-5 w-5 text-red-400" />
              <div>
                <p className="text-xs text-slate-500">Total Findings</p>
                <p className="text-sm font-medium text-slate-200">{totalFindings}</p>
              </div>
            </div>
          </div>

          <div>
            <div className="mb-2 flex justify-between text-sm">
              <span className="text-slate-400">System Health</span>
              <span className="font-medium text-slate-200">{healthScore}%</span>
            </div>
            <Progress value={healthScore} />
          </div>

          {health?.ollama_warning && (
            <p className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-sm text-amber-300">
              {health.ollama_warning}
            </p>
          )}
        </CardContent>
      </Card>
    </motion.div>
  );
}
