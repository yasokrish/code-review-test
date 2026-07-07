import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/common/EmptyState";
import type { ReviewHistoryEntry } from "@/api/types";

interface ReviewTrendsChartProps {
  history: ReviewHistoryEntry[];
}

export function ReviewTrendsChart({ history }: ReviewTrendsChartProps) {
  const chartData = [...history]
    .reverse()
    .slice(-10)
    .map((entry) => ({
      name: `PR ${entry.pr_number}`,
      risk: entry.scores.risk,
      security: entry.scores.security,
      quality: entry.scores.quality,
    }));

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Review Trends</CardTitle>
        <CardDescription>Risk and security scores over recent reviews</CardDescription>
      </CardHeader>
      <CardContent>
        {chartData.length < 2 ? (
          <EmptyState
            title="Not enough data"
            description="Complete at least 2 reviews to see trends."
            className="py-8"
          />
        ) : (
          <ResponsiveContainer width="100%" height={240}>
            <LineChart data={chartData} margin={{ top: 5, right: 10, left: -10, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
              <XAxis dataKey="name" tick={{ fill: "#94a3b8", fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis domain={[0, 100]} tick={{ fill: "#94a3b8", fontSize: 12 }} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{
                  background: "rgba(15, 23, 42, 0.95)",
                  border: "1px solid rgba(255,255,255,0.1)",
                  borderRadius: "8px",
                  color: "#e2e8f0",
                }}
              />
              <Legend wrapperStyle={{ fontSize: "12px", color: "#94a3b8" }} />
              <Line
                type="monotone"
                dataKey="risk"
                name="Risk Score"
                stroke="#f87171"
                strokeWidth={2}
                dot={{ fill: "#f87171", r: 4 }}
              />
              <Line
                type="monotone"
                dataKey="security"
                name="Security Score"
                stroke="#22d3ee"
                strokeWidth={2}
                dot={{ fill: "#22d3ee", r: 4 }}
              />
              <Line
                type="monotone"
                dataKey="quality"
                name="Quality Score"
                stroke="#a78bfa"
                strokeWidth={2}
                dot={{ fill: "#a78bfa", r: 4 }}
              />
            </LineChart>
          </ResponsiveContainer>
        )}
      </CardContent>
    </Card>
  );
}
