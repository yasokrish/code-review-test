import { useEffect, useState } from "react";
import { Brain, CheckCircle2, Loader2, Zap } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

interface ReviewLoadingOverlayProps {
  visible: boolean;
  phase?: "scanning" | "ready" | "enhancing";
}

const PHASES = {
  scanning: {
    icon: Zap,
    title: "Running real-time security scan...",
    detail: "Analyzing your PR diff instantly. Results appear in seconds.",
  },
  ready: {
    icon: CheckCircle2,
    title: "Results ready!",
    detail: "Opening findings. AI continues analyzing in the background.",
  },
  enhancing: {
    icon: Brain,
    title: "AI deepening the review...",
    detail: "Full 40-category production analysis running. Findings update automatically.",
  },
};

export function ReviewLoadingOverlay({ visible, phase = "scanning" }: ReviewLoadingOverlayProps) {
  const current = PHASES[phase];
  const Icon = current.icon;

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
          {phase === "scanning" && (
            <div className="absolute inset-0 animate-ping rounded-full bg-cyan-500/20" />
          )}
          <div className="relative flex h-16 w-16 items-center justify-center rounded-full bg-gradient-to-br from-cyan-500/30 to-violet-500/30">
            <Icon className="h-8 w-8 text-cyan-300" />
          </div>
        </div>
        {phase === "scanning" && (
          <Loader2 className="mx-auto mb-4 h-6 w-6 animate-spin text-cyan-400" />
        )}
        <AnimatePresence mode="wait">
          <motion.div
            key={phase}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
          >
            <h3 className="text-lg font-semibold text-slate-100">{current.title}</h3>
            <p className="mt-2 text-sm text-slate-400">{current.detail}</p>
          </motion.div>
        </AnimatePresence>
      </div>
    </motion.div>
  );
}
