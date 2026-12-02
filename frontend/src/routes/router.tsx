import { lazy, Suspense } from 'react';
import { createBrowserRouter, createMemoryRouter, type RouteObject } from 'react-router-dom';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { PageLoader } from '@/components/PageLoader';
import { AuthLayout } from '@/layouts/AuthLayout';
import { PortalLayout } from '@/layouts/PortalLayout';
import { PORTAL_KEYS } from '@/portals/config';
import { RequirePortal, RootRedirect } from './guards';
import { NotFoundPage, UnauthorizedPage } from './StatusPages';

// Route-level code splitting: each page ships in its own chunk.
const LoginPage = lazy(() => import('@/features/auth/LoginPage'));
const PortalDashboard = lazy(() => import('@/features/portal/PortalDashboard'));

export const routes: RouteObject[] = [
  { path: '/', element: <RootRedirect /> },
  {
    path: '/login',
    element: (
      <AuthLayout>
        <ErrorBoundary>
          <Suspense fallback={<PageLoader />}>
            <LoginPage />
          </Suspense>
        </ErrorBoundary>
      </AuthLayout>
    ),
  },
  ...PORTAL_KEYS.map((portal): RouteObject => ({
    path: `/${portal}`,
    element: <RequirePortal portal={portal} />,
    children: [
      {
        element: <PortalLayout portal={portal} />,
        children: [
          { index: true, element: <PortalDashboard portal={portal} /> },
          { path: '*', element: <NotFoundPage /> },
        ],
      },
    ],
  })),
  { path: '/unauthorized', element: <UnauthorizedPage /> },
  { path: '*', element: <NotFoundPage /> },
];

export const createAppRouter = () => createBrowserRouter(routes);
export const createTestRouter = (initialEntries: string[]) =>
  createMemoryRouter(routes, { initialEntries });
