import { Navigate, Outlet } from "react-router-dom";
import { useRepositoryContext } from "@/context/RepositoryContext";

export function ProtectedRoute() {
  const { isConnected } = useRepositoryContext();

  if (!isConnected) {
    return <Navigate to="/connect" replace />;
  }

  return <Outlet />;
}
