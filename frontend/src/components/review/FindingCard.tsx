import { motion } from "framer-motion";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import type { ReviewFinding, Severity } from "@/api/types";
import { ISSUE_TYPE_LABELS } from "@/api/types";
import { cn } from "@/lib/utils";

interface FindingCardProps {
  finding: ReviewFinding;
  index: number;
}

const SEVERITY_VARIANT: Record<Severity, "critical" | "high" | "medium" | "low" | "info"> = {
  critical: "critical",
  high: "high",
  medium: "medium",
  low: "low",
  info: "info",
};

export function FindingCard({ finding, index }: FindingCardProps) {
  return (
    <motion.div
      initial={{ opacity: 0, x: -8 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ duration: 0.2, delay: index * 0.03 }}
    >
      <Card className="border-white/5">
        <CardContent className="space-y-3 p-4">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant={SEVERITY_VARIANT[finding.severity]} className="capitalize">
              {finding.severity}
            </Badge>
            <Badge variant="secondary">
              {ISSUE_TYPE_LABELS[finding.issue_type] ?? finding.issue_type}
            </Badge>
            {finding.file && (
              <code className="rounded bg-white/5 px-2 py-0.5 text-xs text-cyan-300">
                {finding.file}
              </code>
            )}
          </div>

          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-slate-500">Explanation</p>
            <p className="mt-1 text-sm text-slate-300">{finding.explanation}</p>
          </div>

          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-slate-500">Recommendation</p>
            <p className="mt-1 text-sm text-slate-300">{finding.recommendation}</p>
          </div>

          {finding.suggested_fix && (
            <div>
              <p className="text-xs font-medium uppercase tracking-wider text-slate-500">Suggested Fix</p>
              <pre
                className={cn(
                  "mt-1 overflow-x-auto rounded-lg border border-white/10 bg-slate-950/50 p-3 text-xs text-emerald-300",
                )}
              >
                <code>{finding.suggested_fix}</code>
              </pre>
            </div>
          )}
        </CardContent>
      </Card>
    </motion.div>
  );
}
