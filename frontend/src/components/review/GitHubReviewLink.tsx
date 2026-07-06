import { ExternalLink } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

interface GitHubReviewLinkProps {
  url?: string | null;
}

export function GitHubReviewLink({ url }: GitHubReviewLinkProps) {
  if (!url) return null;

  return (
    <Card className="border-cyan-500/20 bg-cyan-500/5">
      <CardContent className="flex flex-wrap items-center justify-between gap-3 p-4">
        <div>
          <p className="text-sm font-medium text-slate-200">GitHub Review Posted</p>
          <p className="text-xs text-slate-500">View the full review comment on GitHub</p>
        </div>
        <Button asChild>
          <a href={url} target="_blank" rel="noopener noreferrer">
            <ExternalLink className="h-4 w-4" />
            Open on GitHub
          </a>
        </Button>
      </CardContent>
    </Card>
  );
}
