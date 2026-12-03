import { LogOut, Menu, X } from 'lucide-react';
import { Suspense } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { api, useLogoutMutation } from '@/api/api';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { Logo } from '@/components/Logo';
import { PageLoader } from '@/components/PageLoader';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { NotificationBell } from '@/components/NotificationBell';
import { useAuth } from '@/hooks/useAuth';
import { PORTALS } from '@/portals/config';
import { useAppDispatch, useAppSelector } from '@/store/hooks';
import { setSidebarOpen } from '@/store';
import { cn } from '@/lib/utils';
import type { PortalKey } from '@/types/api';

export function PortalLayout({ portal }: { portal: PortalKey }) {
  const config = PORTALS[portal];
  const auth = useAuth();
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const open = useAppSelector((s) => s.ui.sidebarOpen);
  const [logout, { isLoading: loggingOut }] = useLogoutMutation();

  async function handleLogout() {
    await logout();
    dispatch(api.util.resetApiState()); // drop every cached response for this user
    dispatch(setSidebarOpen(false));
    navigate('/login', { replace: true });
  }

  const close = () => dispatch(setSidebarOpen(false));

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[16rem_1fr]">
      {open && (
        <div
          className="fixed inset-0 z-30 bg-black/40 lg:hidden"
          onClick={close}
          aria-hidden="true"
        />
      )}
      <aside
        id="portal-sidebar"
        aria-label={`${config.label} navigation`}
        className={cn(
          'fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r bg-card transition-transform lg:static lg:translate-x-0',
          open ? 'translate-x-0' : '-translate-x-full',
        )}
      >
        <div className="flex h-16 items-center justify-between border-b px-4">
          <Logo />
          <Button
            variant="ghost"
            size="icon"
            className="lg:hidden"
            onClick={close}
            aria-label="Close menu"
          >
            <X />
          </Button>
        </div>
        <nav className="flex-1 space-y-0.5 overflow-y-auto p-3">
          {config.nav.map((item) => {
            const Icon = item.icon;
            if (item.status === 'pending') {
              return (
                <div
                  key={item.label}
                  aria-disabled="true"
                  title={`Available in Phase ${item.phase}`}
                  className="flex cursor-not-allowed items-center gap-3 rounded-md px-3 py-2 text-sm text-muted-foreground/80"
                >
                  <Icon className="size-4" aria-hidden="true" />
                  <span className="flex-1 truncate">{item.label}</span>
                  <Badge variant="pending">Phase {item.phase}</Badge>
                </div>
              );
            }
            return (
              <NavLink
                key={item.label}
                to={`${config.basePath}${item.path ? `/${item.path}` : ''}`}
                end
                onClick={close}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium',
                    isActive ? 'bg-primary text-primary-foreground' : 'hover:bg-muted',
                  )
                }
              >
                <Icon className="size-4" aria-hidden="true" />
                {item.label}
              </NavLink>
            );
          })}
        </nav>
      </aside>

      <div className="flex min-w-0 flex-col">
        <header className="sticky top-0 z-20 flex h-16 items-center gap-3 border-b bg-card/95 px-4 backdrop-blur">
          <Button
            variant="ghost"
            size="icon"
            className="lg:hidden"
            onClick={() => dispatch(setSidebarOpen(true))}
            aria-label="Open menu"
            aria-controls="portal-sidebar"
            aria-expanded={open}
          >
            <Menu />
          </Button>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold">{config.label}</p>
            <p className="hidden truncate text-xs text-muted-foreground sm:block">
              {config.tagline}
            </p>
          </div>
          {auth.user && (
            <div className="hidden text-right text-sm sm:block">
              <p className="font-medium">{auth.user.full_name || auth.user.public_id}</p>
              <p className="text-xs text-muted-foreground">{auth.user.public_id}</p>
            </div>
          )}
          <NotificationBell />
          <Button variant="outline" size="sm" onClick={handleLogout} disabled={loggingOut}>
            <LogOut /> Sign out
          </Button>
        </header>
        <main className="flex-1 p-4 sm:p-6">
          <ErrorBoundary>
            <Suspense fallback={<PageLoader />}>
              <Outlet />
            </Suspense>
          </ErrorBoundary>
        </main>
      </div>
    </div>
  );
}
