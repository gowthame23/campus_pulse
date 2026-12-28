import { Navigate, useLocation } from "react-router-dom";
import Loader from "../components/Loader.jsx";
import MainLayout from "../layouts/MainLayout.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { ROLES } from "../utils/constants.js";

// blockSuperAdmin: campus pages the API refuses for the platform super admin.
export default function ProtectedRoute({ children, roles, blockSuperAdmin }) {
  const { initializing, isAuthenticated, user } = useAuth();
  const location = useLocation();

  if (initializing)
    return (
      <main className="grid min-h-screen place-items-center">
        <Loader label="Restoring session" />
      </main>
    );
  if (!isAuthenticated)
    return <Navigate to="/login" state={{ from: location }} replace />;
  if (user?.first_login && location.pathname !== "/change-password")
    return <Navigate to="/change-password" replace />;
  if (roles?.length && !roles.includes(user?.role))
    return <Navigate to="/403" replace />;
  if (blockSuperAdmin && user?.role === ROLES.SUPER_ADMIN)
    return <Navigate to="/403" replace />;

  return <MainLayout>{children}</MainLayout>;
}
