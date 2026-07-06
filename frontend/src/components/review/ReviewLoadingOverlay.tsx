import { Brain, Loader2 } from "lucide-react";
import { motion } from "framer-motion";

interface ReviewLoadingOverlayProps {
  visible: boolean;
}

export function ReviewLoadingOverlay({ visible }: ReviewLoadingOverlayProps) {
  if (!visible) return null;

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 backdrop-blur-sm"
    >
      <div className="glass-card mx-4 max-w-md p-8 text-center">
        <div className="relative mx-auto mb-6 flex h-20 w-20 items-center justify-center">
          <div className="absolute inset-0 animate-ping rounded-full bg-cyan-500/20" />
          <div className="relative flex h-16 w-16 items-center justify-center rounded-full bg-gradient-to-br from-cyan-500/30 to-violet-500/30">
            <Brain className="h-8 w-8 text-cyan-300" />
          </div>
        </div>
        <Loader2 className="mx-auto mb-4 h-6 w-6 animate-spin text-cyan-400" />
        <h3 className="text-lg font-semibold text-slate-100">AI is analyzing your code...</h3>
        <p className="mt-2 text-sm text-slate-400">
          Ollama is reviewing each file in the pull request. Large PRs may take several minutes —
          please keep this tab open.
        </p>
      </div>
    </motion.div>
  );
}
