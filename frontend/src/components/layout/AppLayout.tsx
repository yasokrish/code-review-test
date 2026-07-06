import { Outlet, useLocation, useNavigate } from "react-router-dom";
import { Sidebar } from "./Sidebar";
import { Header } from "./Header";
import { useHealth } from "@/hooks/useHealth";

export function AppLayout() {
  const location = useLocation();
  const navigate = useNavigate();
  const { health, loading, refresh } = useHealth();

  const handleNavigate = (path: string, hash?: string) => {
    navigate(path);
    if (hash) {
      setTimeout(() => {
        document.getElementById(hash)?.scrollIntoView({ behavior: "smooth" });
      }, 100);
    }
  };

  return (
    <div className="flex min-h-screen">
      <div className="hidden lg:block">
        <Sidebar activePath={location.pathname} onNavigate={handleNavigate} />
      </div>

      <div className="flex flex-1 flex-col">
        <Header
          onNavigate={handleNavigate}
          health={health}
          onRefresh={refresh}
          refreshing={loading}
        />
        <main className="flex-1 overflow-auto p-4 lg:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
