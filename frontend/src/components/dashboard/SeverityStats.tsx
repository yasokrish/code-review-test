import { motion } from "framer-motion";
import { Card, CardContent } from "@/components/ui/card";
import type { Severity } from "@/api/types";
import { cn } from "@/lib/utils";

interface SeverityStatsProps {
  counts: Record<Severity, number>;
}

const STAT_CONFIG: { key: Severity; label: string; color: string; bg: string }[] = [
  { key: "critical", label: "Critical", color: "text-red-400", bg: "bg-red-500/10 border-red-500/20" },
  { key: "high", label: "High", color: "text-orange-400", bg: "bg-orange-500/10 border-orange-500/20" },
  { key: "medium", label: "Medium", color: "text-yellow-400", bg: "bg-yellow-500/10 border-yellow-500/20" },
  { key: "low", label: "Low", color: "text-blue-400", bg: "bg-blue-500/10 border-blue-500/20" },
];

export function SeverityStats({ counts }: SeverityStatsProps) {
  return (
    <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      {STAT_CONFIG.map((stat, i) => (
        <motion.div
          key={stat.key}
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.2, delay: i * 0.05 }}
        >
          <Card className={cn("border", stat.bg)}>
            <CardContent className="p-4">
              <p className="text-xs font-medium uppercase tracking-wider text-slate-500">{stat.label}</p>
              <p className={cn("mt-1 text-3xl font-bold tabular-nums", stat.color)}>
                {counts[stat.key]}
              </p>
            </CardContent>
          </Card>
        </motion.div>
      ))}
    </div>
  );
}
