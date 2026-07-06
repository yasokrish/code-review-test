import { useEffect, useState } from "react";
import { Brain, Loader2, Zap } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

interface ReviewLoadingOverlayProps {
  visible: boolean;
}

const STEPS = [
  {
    icon: Zap,
    title: "Running instant security scan...",
    detail: "Checking diffs for command injection, secrets, and common vulnerabilities.",
  },
  {
    icon: Brain,
    title: "Enhancing with local AI...",
    detail: "One quick Ollama pass to catch additional issues. Static results are already ready.",
  },
];

export function ReviewLoadingOverlay({ visible }: ReviewLoadingOverlayProps) {
  const [step, setStep] = useState(0);

  useEffect(() => {
    if (!visible) {
      setStep(0);
      return;
    }
    const timer = window.setTimeout(() => setStep(1), 2500);
    return () => window.clearTimeout(timer);
  }, [visible]);

  if (!visible) return null;

  const current = STEPS[step];
  const Icon = current.icon;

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
            <Icon className="h-8 w-8 text-cyan-300" />
          </div>
        </div>
        <Loader2 className="mx-auto mb-4 h-6 w-6 animate-spin text-cyan-400" />
        <AnimatePresence mode="wait">
          <motion.div
            key={step}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
          >
            <h3 className="text-lg font-semibold text-slate-100">{current.title}</h3>
            <p className="mt-2 text-sm text-slate-400">{current.detail}</p>
          </motion.div>
        </AnimatePresence>
        <div className="mt-6 flex justify-center gap-2">
          {STEPS.map((_, i) => (
            <span
              key={i}
              className={`h-1.5 w-8 rounded-full transition-colors ${
                i <= step ? "bg-cyan-400" : "bg-white/10"
              }`}
            />
          ))}
        </div>
      </div>
    </motion.div>
  );
}
