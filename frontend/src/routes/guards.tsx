import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { PageLoader } from '@/components/PageLoader';
import { Alert } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/hooks/useAuth';
import { homePathFor } from '@/portals/config';
import type { PortalKey } from '@/types/api';

/** Requires an authenticated user holding access to `portal`. UI gating only; the API enforces it too. */
export function RequirePortal({ portal }: { portal: PortalKey }) {
  const auth = useAuth();
  const location = useLocation();

  if (auth.status === 'loading') return <PageLoader label="Checking your session…" />;
  if (auth.status === 'error') {
    return (
      <div className="mx-auto max-w-md p-8">
        <Alert variant="destructive">
          We could not verify your session. Check your connection and try again.
        </Alert>
        <Button className="mt-4" onClick={() => window.location.reload()}>
          Retry
        </Button>
      </div>
    );
  }
  if (auth.status === 'anonymous') {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }
  if (!auth.user.portals.includes(portal)) return <Navigate to="/unauthorized" replace />;
  return <Outlet />;
}

/** Sends visitors to the right place: login, or the portal their role belongs to. */
export function RootRedirect() {
  const auth = useAuth();
  if (auth.status === 'loading') return <PageLoader />;
  if (auth.status === 'authenticated') {
    return <Navigate to={homePathFor(auth.user.portals)} replace />;
  }
  return <Navigate to="/login" replace />;
}
