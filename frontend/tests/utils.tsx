import { render } from '@testing-library/react';
import { Provider } from 'react-redux';
import { RouterProvider } from 'react-router-dom';
import { vi } from 'vitest';
import { createTestRouter } from '@/routes/router';
import { makeStore } from '@/store';
import type { PortalKey, Role, User } from '@/types/api';

export const PORTAL_FOR: Record<Role, PortalKey> = {
  customer: 'customer',
  seller: 'seller',
  super_admin: 'admin',
};

export function makeUser(role: Role): User {
  return {
    public_id: role === 'customer' ? 'CU00001' : role === 'seller' ? 'SL0001' : 'AD0001',
    email: `${role}@example.test`,
    full_name: `Test ${role}`,
    role,
    portals: [PORTAL_FOR[role]],
    email_verified: false,
  };
}

type Handler = (req: Request) => Response | Promise<Response>;
export const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
export const apiError = (status: number, code: string, message: string) =>
  json({ error: { code, message, details: null } }, status);

/** Every portal page polls this from the shared header's notification bell
 * (Phase 11) - defaulted here so pre-existing tests unrelated to
 * notifications don't all need to mock it individually; pass the same key in
 * a test's own handlers to override. */
const DEFAULT_HANDLERS: Record<string, Handler> = {
  'GET /notifications/mine/unread-count/': () => json({ unread_count: 0 }),
};

/** Stub fetch with `"METHOD /path"` handlers. Unhandled calls fail the test loudly. */
export function mockApi(handlers: Record<string, Handler>) {
  const merged = { ...DEFAULT_HANDLERS, ...handlers };
  const calls: Request[] = [];
  const fn = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const req =
      input instanceof Request
        ? input
        : new Request(new URL(String(input), 'http://localhost'), init);
    calls.push(req.clone());
    const path = new URL(req.url).pathname.replace('/api/v1', '');
    const handler = merged[`${req.method} ${path}`];
    if (!handler) throw new Error(`Unmocked request: ${req.method} ${path}`);
    return handler(req);
  });
  vi.stubGlobal('fetch', fn);
  return { calls, fn };
}

export function renderApp(path: string) {
  const store = makeStore();
  const router = createTestRouter([path]);
  const utils = render(
    <Provider store={store}>
      <RouterProvider router={router} />
    </Provider>,
  );
  return { ...utils, store, router };
}

export const emptyOrgs = () => json({ count: 0, next: null, previous: null, results: [] });

export const emptyPage = () => json({ count: 0, next: null, previous: null, results: [] });

/** Empty-but-valid responses for every API call a portal dashboard makes. */
export const DASHBOARD_HANDLERS: Record<PortalKey, Record<string, Handler>> = {
  customer: {
    'GET /requirements/mine/': () => json([]),
    'GET /quotations/customer/': emptyPage,
    'GET /orders/mine/': emptyPage,
  },
  seller: {
    'GET /sellers/me/': () =>
      json({
        status: 'approved',
        submitted_at: null,
        reviewed_at: null,
        rejection_reason: '',
        suspended_reason: '',
        documents: [],
        created_at: '2026-01-01T00:00:00Z',
        updated_at: '2026-01-01T00:00:00Z',
      }),
    'GET /assignments/mine/': emptyPage,
    'GET /quotations/mine/': emptyPage,
    'GET /orders/seller/': emptyPage,
    'GET /listings/mine/': emptyPage,
    'GET /reviews/seller/': emptyPage,
  },
  admin: {
    'GET /analytics/admin/kpis/': () =>
      json({
        total_orders: 0,
        total_revenue: '0.00',
        orders_by_status: {},
        monthly_revenue: [],
        active_sellers_count: 0,
        pending_rfqs_count: 0,
      }),
    'GET /requirements/admin/': emptyPage,
    'GET /quotations/admin/': emptyPage,
    'GET /sellers/admin/': emptyPage,
    'GET /listings/admin/': emptyPage,
    'GET /complaints/admin/': emptyPage,
    'GET /audit/admin/': emptyPage,
  },
};

/** The signed-in session plus the empty dashboard data for that role's portal. */
export function sessionAs(role: Role): Record<string, Handler> {
  return {
    'GET /auth/me/': () => json(makeUser(role)),
    ...DASHBOARD_HANDLERS[PORTAL_FOR[role]],
  };
}

export const DASHBOARD_HEADING: Record<PortalKey, RegExp> = {
  customer: /^Welcome back/,
  seller: /^Seller dashboard$/,
  admin: /^Marketplace overview$/,
};
