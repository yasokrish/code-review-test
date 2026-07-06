import { useState } from "react";
import { ChevronDown, ChevronUp } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

interface FilesListProps {
  reviewed: string[];
  skipped: string[];
}

export function FilesList({ reviewed, skipped }: FilesListProps) {
  const [expanded, setExpanded] = useState(false);

  if (reviewed.length === 0 && skipped.length === 0) return null;

  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="text-base">
            Files ({reviewed.length} reviewed{skipped.length > 0 ? `, ${skipped.length} skipped` : ""})
          </CardTitle>
          <Button variant="ghost" size="sm" onClick={() => setExpanded(!expanded)}>
            {expanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
          </Button>
        </div>
      </CardHeader>
      {expanded && (
        <CardContent className="space-y-3">
          {reviewed.length > 0 && (
            <div>
              <p className="mb-2 text-xs font-medium uppercase text-slate-500">Reviewed</p>
              <ul className="space-y-1">
                {reviewed.map((f) => (
                  <li key={f} className="font-mono text-xs text-slate-400">
                    {f}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {skipped.length > 0 && (
            <div>
              <p className="mb-2 text-xs font-medium uppercase text-slate-500">Skipped</p>
              <ul className="space-y-1">
                {skipped.map((f) => (
                  <li key={f} className="font-mono text-xs text-slate-500">
                    {f}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </CardContent>
      )}
    </Card>
  );
}
