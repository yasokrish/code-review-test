import { motion } from "framer-motion";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { FileText } from "lucide-react";

interface ReviewSummaryProps {
  summary: string;
  prNumber: number;
}

export function ReviewSummary({ summary, prNumber }: ReviewSummaryProps) {
  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}>
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center gap-2">
            <FileText className="h-4 w-4 text-cyan-400" />
            <CardTitle className="text-base">Review Summary — PR #{prNumber}</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          <p className="text-sm leading-relaxed text-slate-300">{summary}</p>
        </CardContent>
      </Card>
    </motion.div>
  );
}
