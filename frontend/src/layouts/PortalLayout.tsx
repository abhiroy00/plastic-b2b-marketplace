import { LogOut, Menu, Plus, Store, X } from 'lucide-react';
import { Suspense } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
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

const THEME: Record<PortalKey, { tone: 'blue' | 'teal' | 'purple'; caption: string }> = {
  customer: { tone: 'blue', caption: 'Buyer portal' },
  seller: { tone: 'teal', caption: 'Seller Central' },
  admin: { tone: 'purple', caption: 'Super Admin' },
};

export function PortalLayout({ portal }: { portal: PortalKey }) {
  const theme = THEME[portal];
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
    <div
      data-portal={portal}
      className="min-h-screen bg-background lg:grid lg:grid-cols-[16rem_1fr]"
    >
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
          'fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-black/5 bg-sidebar text-sidebar-foreground transition-transform lg:sticky lg:top-0 lg:h-screen lg:translate-x-0',
          open ? 'translate-x-0' : '-translate-x-full',
        )}
      >
        <div className="flex h-16 items-center justify-between border-b border-current/10 px-4">
          <Link to="/" aria-label="Marketplace home" className="flex flex-col">
            <Logo tone={theme.tone} />
          </Link>
          <Button
            variant="ghost"
            size="icon"
            className="hover:bg-sidebar-active lg:hidden"
            onClick={close}
            aria-label="Close menu"
          >
            <X />
          </Button>
        </div>
        <p className="px-5 pt-4 pb-1 text-[11px] font-semibold tracking-widest text-sidebar-muted uppercase">
          {theme.caption}
        </p>
        <nav className="flex-1 space-y-0.5 overflow-y-auto p-3 pt-1">
          {config.nav.map((item) => {
            const Icon = item.icon;
            if (item.status === 'pending') {
              return (
                <div
                  key={item.label}
                  aria-disabled="true"
                  title={`Available in Phase ${item.phase}`}
                  className="flex cursor-not-allowed items-center gap-3 rounded-md px-3 py-2 text-sm opacity-60"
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
                    isActive
                      ? 'bg-sidebar-active text-sidebar-active-foreground'
                      : 'hover:bg-sidebar-active/60 hover:text-sidebar-active-foreground',
                  )
                }
              >
                <Icon className="size-4" aria-hidden="true" />
                {item.label}
              </NavLink>
            );
          })}
        </nav>
        {portal === 'customer' && (
          <div className="m-3 rounded-xl bg-linear-to-br from-blue-600 to-blue-800 p-4 text-white">
            <p className="text-sm font-semibold">Need a new grade?</p>
            <p className="mt-0.5 text-xs text-white/80">Post a requirement and get quotes.</p>
            <Button asChild size="sm" variant="cta" className="mt-3 w-full">
              <Link to="/post-requirement" onClick={close}>
                <Plus /> Post requirement
              </Link>
            </Button>
          </div>
        )}
        {auth.user && (
          <div className="flex items-center gap-3 border-t border-current/10 p-4">
            <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-sidebar-active text-xs font-bold text-sidebar-active-foreground">
              {auth.user.public_id.slice(0, 2)}
            </span>
            <div className="min-w-0 text-sm">
              <p className="truncate font-medium">{auth.user.full_name || auth.user.public_id}</p>
              <p className="truncate text-xs opacity-75">{auth.user.public_id}</p>
            </div>
          </div>
        )}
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
          <Button asChild variant="ghost" size="sm" className="hidden md:inline-flex">
            <Link to="/">
              <Store /> Marketplace
            </Link>
          </Button>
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
