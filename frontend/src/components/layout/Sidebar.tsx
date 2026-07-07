import type { LucideIcon } from "lucide-react";
import {
  LayoutDashboard,
  FileSearch,
  History,
  Link2,
  Shield,
} from "lucide-react";
import { cn } from "@/lib/utils";

interface NavItem {
  path: string;
  label: string;
  icon: LucideIcon;
  hash?: string;
}

export const NAV_ITEMS: NavItem[] = [
  { path: "/", label: "Dashboard", icon: LayoutDashboard },
  { path: "/connect", label: "Connect", icon: Link2 },
  { path: "/", label: "History", icon: History, hash: "history" },
  { path: "/", label: "Findings", icon: FileSearch },
];

interface SidebarProps {
  activePath: string;
  onNavigate: (path: string, hash?: string) => void;
  className?: string;
}

export function Sidebar({ activePath, onNavigate, className }: SidebarProps) {
  return (
    <aside
      className={cn(
        "flex h-full w-60 flex-col border-r border-white/10 bg-slate-950/50 backdrop-blur-xl",
        className,
      )}
    >
      <div className="flex h-16 items-center gap-3 border-b border-white/10 px-6">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-cyan-400 to-violet-500">
          <Shield className="h-5 w-5 text-slate-950" />
        </div>
        <div>
          <p className="text-sm font-semibold text-slate-100">AI Review</p>
          <p className="text-xs text-slate-500">Agent</p>
        </div>
      </div>

      <nav className="flex-1 space-y-1 p-4">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = item.hash
            ? activePath === item.path
            : activePath === item.path || (item.label === "Findings" && activePath.startsWith("/findings"));
          return (
            <button
              key={item.label}
              type="button"
              onClick={() => {
                if (item.hash) {
                  onNavigate(item.path, item.hash);
                  document.getElementById(item.hash)?.scrollIntoView({ behavior: "smooth" });
                } else {
                  onNavigate(item.path);
                }
              }}
              className={cn(
                "flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all",
                active
                  ? "border border-cyan-500/20 bg-gradient-to-r from-cyan-500/20 to-violet-500/20 text-cyan-300"
                  : "text-slate-400 hover:bg-white/5 hover:text-slate-200",
              )}
            >
              <Icon className="h-4 w-4" />
              {item.label}
            </button>
          );
        })}
      </nav>

      <div className="border-t border-white/10 p-4">
        <p className="text-xs text-slate-500">Credentials stored in session only</p>
      </div>
    </aside>
  );
}
