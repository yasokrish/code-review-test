import { motion } from "framer-motion";
import { Card, CardContent } from "@/components/ui/card";
import type { ReviewScores } from "@/api/types";
import { getScoreColor, getScoreRingColor } from "@/lib/scores";
import { cn } from "@/lib/utils";

interface ScoreCardsProps {
  scores: ReviewScores;
}

interface ScoreRingProps {
  label: string;
  value: number;
  inverted?: boolean;
  suffix?: string;
}

function ScoreRing({ label, value, inverted = false, suffix = "" }: ScoreRingProps) {
  const radius = 36;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (value / 100) * circumference;
  const ringColor = getScoreRingColor(value, inverted);

  return (
    <Card>
      <CardContent className="flex flex-col items-center p-4">
        <div className="relative h-24 w-24">
          <svg className="h-24 w-24 -rotate-90" viewBox="0 0 96 96">
            <circle
              cx="48"
              cy="48"
              r={radius}
              fill="none"
              stroke="rgba(255,255,255,0.08)"
              strokeWidth="6"
            />
            <circle
              cx="48"
              cy="48"
              r={radius}
              fill="none"
              stroke={ringColor}
              strokeWidth="6"
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={offset}
              className="transition-all duration-700 ease-out"
            />
          </svg>
          <div className="absolute inset-0 flex items-center justify-center">
            <span className={cn("text-xl font-bold tabular-nums", getScoreColor(value, inverted))}>
              {value}
              {suffix}
            </span>
          </div>
        </div>
        <p className="mt-2 text-center text-xs font-medium text-slate-400">{label}</p>
      </CardContent>
    </Card>
  );
}

export function ScoreCards({ scores }: ScoreCardsProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      className="grid grid-cols-2 gap-3 lg:grid-cols-4"
    >
      <ScoreRing label="AI Risk Score" value={scores.risk} inverted />
      <ScoreRing label="Security Score" value={scores.security} />
      <ScoreRing label="Code Quality" value={scores.quality} />
      <ScoreRing label="PR Complexity" value={scores.complexity} inverted />
    </motion.div>
  );
}
