import { Navigate, Outlet, useLocation } from "react-router-dom";

import Loader from "../components/common/Loader";
import { useAuth } from "../context/AuthContext";

/** Pages that require login. Remembers where the user was going. */
export function RequireAuth() {
  const { user, initializing } = useAuth();
  const location = useLocation();

  if (initializing) return <Loader label="Checking your session..." />;
  if (!user) return <Navigate to="/login" replace state={{ from: location }} />;
  return <Outlet />;
}

/** Pages that require the ADMIN role. */
export function RequireAdmin() {
  const { isAdmin } = useAuth();
  return isAdmin ? <Outlet /> : <Navigate to="/" replace />;
}

/** Login / register: logged-in users are sent to the app instead. */
export function PublicOnly() {
  const { user, initializing } = useAuth();
  if (initializing) return <Loader label="Checking your session..." />;
  return user ? <Navigate to="/" replace /> : <Outlet />;
}
