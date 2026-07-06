import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold transition-colors",
  {
    variants: {
      variant: {
        default: "border-transparent bg-cyan-500/20 text-cyan-300",
        secondary: "border-transparent bg-white/10 text-slate-300",
        outline: "border-white/20 text-slate-300",
        critical: "border-red-500/30 bg-red-500/20 text-red-300",
        high: "border-orange-500/30 bg-orange-500/20 text-orange-300",
        medium: "border-yellow-500/30 bg-yellow-500/20 text-yellow-300",
        low: "border-blue-500/30 bg-blue-500/20 text-blue-300",
        info: "border-slate-500/30 bg-slate-500/20 text-slate-300",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  },
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return <div className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export { Badge, badgeVariants };
