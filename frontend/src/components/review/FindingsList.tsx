import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/common/EmptyState";
import { FindingCard } from "./FindingCard";
import type { ReviewFinding } from "@/api/types";
import { SEVERITY_ORDER } from "@/api/types";

interface FindingsListProps {
  findings: ReviewFinding[];
}

export function FindingsList({ findings }: FindingsListProps) {
  const sorted = [...findings].sort(
    (a, b) => SEVERITY_ORDER[a.severity] - SEVERITY_ORDER[b.severity],
  );

  return (
    <Card>
      <CardHeader>
        <CardTitle>Findings</CardTitle>
        <CardDescription>
          {findings.length === 0
            ? "No issues found in this review"
            : `${findings.length} issue${findings.length !== 1 ? "s" : ""} detected`}
        </CardDescription>
      </CardHeader>
      <CardContent>
        {findings.length === 0 ? (
          <EmptyState
            title="Clean review"
            description="The AI found no issues in the reviewed files."
          />
        ) : (
          <div className="space-y-3">
            {sorted.map((finding, i) => (
              <FindingCard key={`${finding.file}-${i}`} finding={finding} index={i} />
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
