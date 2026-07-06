import { motion } from "framer-motion";
import {
  AlertTriangle,
  FileSearch,
  GitPullRequest,
  Shield,
} from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { cn } from "@/lib/utils";

interface StatCardsProps {
  repositorySlug: string | null;
  openPrCount: number;
  findingsCount: number;
  criticalCount: number;
  securityCount: number;
}

const CARDS = [
  {
    key: "repo",
    label: "Connected Repository",
    icon: GitPullRequest,
    color: "text-cyan-400",
    bg: "bg-cyan-500/10 border-cyan-500/20",
  },
  {
    key: "prs",
    label: "Open Pull Requests",
    icon: FileSearch,
    color: "text-violet-400",
    bg: "bg-violet-500/10 border-violet-500/20",
  },
  {
    key: "findings",
    label: "AI Findings",
    icon: AlertTriangle,
    color: "text-amber-400",
    bg: "bg-amber-500/10 border-amber-500/20",
  },
  {
    key: "critical",
    label: "Critical Issues",
    icon: AlertTriangle,
    color: "text-red-400",
    bg: "bg-red-500/10 border-red-500/20",
  },
  {
    key: "security",
    label: "Security Findings",
    icon: Shield,
    color: "text-orange-400",
    bg: "bg-orange-500/10 border-orange-500/20",
  },
] as const;

export function StatCards({
  repositorySlug,
  openPrCount,
  findingsCount,
  criticalCount,
  securityCount,
}: StatCardsProps) {
  const values: Record<string, string | number> = {
    repo: repositorySlug ?? "—",
    prs: openPrCount,
    findings: findingsCount,
    critical: criticalCount,
    security: securityCount,
  };

  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
      {CARDS.map((card, i) => {
        const Icon = card.icon;
        return (
          <motion.div
            key={card.key}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.2, delay: i * 0.04 }}
          >
            <Card className={cn("border", card.bg)}>
              <CardContent className="p-4">
                <div className="flex items-center justify-between">
                  <Icon className={cn("h-5 w-5", card.color)} />
                </div>
                <p className="mt-3 text-xs font-medium uppercase tracking-wider text-slate-500">
                  {card.label}
                </p>
                <p className={cn("mt-1 text-2xl font-bold tabular-nums", card.color)}>
                  {values[card.key]}
                </p>
              </CardContent>
            </Card>
          </motion.div>
        );
      })}
    </div>
  );
}
