import { Loader2, Sparkles } from "lucide-react";
import { motion } from "framer-motion";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

interface ReviewInputProps {
  prNumber: string;
  onPrNumberChange: (value: string) => void;
  onReview: () => void;
  loading: boolean;
  error: string | null;
}

export function ReviewInput({
  prNumber,
  onPrNumberChange,
  onReview,
  loading,
  error,
}: ReviewInputProps) {
  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onReview();
  };

  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.3, delay: 0.1 }}>
      <Card id="reviews">
        <CardHeader>
          <CardTitle>Run AI Review</CardTitle>
          <CardDescription>Enter a pull request number to start an automated code review</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="flex flex-col gap-3 sm:flex-row">
            <Input
              type="number"
              min={1}
              placeholder="PR number (e.g. 42)"
              value={prNumber}
              onChange={(e) => onPrNumberChange(e.target.value)}
              disabled={loading}
              className="sm:max-w-[200px]"
            />
            <Button type="submit" disabled={loading || !prNumber.trim()}>
              {loading ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Reviewing...
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  Run AI Review
                </>
              )}
            </Button>
          </form>
          {error && (
            <p className="mt-3 rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-sm text-red-300">
              {error}
            </p>
          )}
        </CardContent>
      </Card>
    </motion.div>
  );
}
