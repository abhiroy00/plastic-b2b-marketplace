import { screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { apiError, DASHBOARD_HEADING, json, mockApi, renderApp, sessionAs } from './utils';
import type { PortalKey, Role } from '@/types/api';

const emptyList = () => json({ count: 0, next: null, previous: null, results: [] });
const STOREFRONT = {
  'GET /storefront/categories/': emptyList,
  'GET /storefront/grades/': emptyList,
  'GET /storefront/sellers/top/': () => json([]),
};

afterEach(() => vi.unstubAllGlobals());

const meAs = sessionAs;

describe('route protection', () => {
  it('redirects anonymous visitors from a portal to the login page', async () => {
    mockApi({ 'GET /auth/me/': () => apiError(401, 'not_authenticated', 'Sign in required') });
    const { router } = renderApp('/admin');
    expect(await screen.findByRole('heading', { name: 'Sign in' })).toBeInTheDocument();
    expect(router.state.location.pathname).toBe('/login');
  });

  it('shows a loading state while the session is being checked', async () => {
    mockApi({ 'GET /auth/me/': () => new Promise<Response>(() => {}) });
    renderApp('/customer');
    expect(await screen.findByText('Checking your session…')).toBeInTheDocument();
  });

  it('shows a retry prompt when the session check fails for non-auth reasons', async () => {
    mockApi({ 'GET /auth/me/': () => apiError(500, 'server_error', 'boom') });
    renderApp('/customer');
    expect(await screen.findByText(/could not verify your session/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Retry' })).toBeInTheDocument();
  });

  it.each([
    ['customer', 'customer', 'Customer Portal'],
    ['seller', 'seller', 'Seller Portal'],
    ['super_admin', 'admin', 'Super Admin Portal'],
  ] as [Role, PortalKey, string][])(
    'lets a %s into their own portal dashboard',
    async (role, portal, title) => {
      mockApi(meAs(role));
      renderApp(`/${portal}`);
      expect(
        await screen.findByRole('heading', { name: DASHBOARD_HEADING[portal] }),
      ).toBeInTheDocument();
      expect(screen.getByLabelText(`${title} navigation`)).toBeInTheDocument();
    },
  );

  it.each([
    ['customer', '/seller'],
    ['customer', '/admin'],
    ['seller', '/customer'],
    ['seller', '/admin'],
    ['super_admin', '/customer'],
    ['super_admin', '/seller'],
  ] as [Role, string][])(
    'sends a %s away from %s to the access-denied page',
    async (role, path) => {
      mockApi(meAs(role));
      const { router } = renderApp(path);
      expect(await screen.findByRole('heading', { name: 'Access denied' })).toBeInTheDocument();
      expect(router.state.location.pathname).toBe('/unauthorized');
    },
  );

  it('serves the public storefront at the root path without signing in', async () => {
    mockApi({ ...STOREFRONT, 'GET /auth/me/': () => apiError(401, 'not_authenticated', 'x') });
    const { router } = renderApp('/');
    expect(
      await screen.findByRole('heading', { name: /buy plastic raw material/i }),
    ).toBeInTheDocument();
    expect(router.state.location.pathname).toBe('/');
    expect(screen.getByRole('link', { name: /login \/ register/i })).toBeInTheDocument();
  });

  it('links a signed-in user from the storefront to their own dashboard', async () => {
    mockApi({ ...STOREFRONT, ...meAs('seller') });
    renderApp('/');
    expect(await screen.findByRole('link', { name: /my dashboard/i })).toHaveAttribute(
      'href',
      '/seller',
    );
  });

  it('redirects an already signed-in user away from the login page', async () => {
    mockApi(meAs('customer'));
    const { router } = renderApp('/login');
    await waitFor(() => expect(router.state.location.pathname).toBe('/customer'));
  });

  it('renders the not-found page for unknown routes', async () => {
    mockApi({ 'GET /auth/me/': () => apiError(401, 'not_authenticated', 'x') });
    renderApp('/definitely/not/a/route');
    expect(await screen.findByRole('heading', { name: 'Page not found' })).toBeInTheDocument();
  });

  it('renders not-found inside a portal for unknown sub-pages', async () => {
    mockApi(meAs('customer'));
    renderApp('/customer/nothing-here');
    expect(await screen.findByRole('heading', { name: 'Page not found' })).toBeInTheDocument();
  });
});

describe('role-based navigation and honesty about pending features', () => {
  it('shows only the admin portal navigation and marks future modules as pending phases', async () => {
    mockApi(meAs('super_admin'));
    renderApp('/admin');
    const nav = await screen.findByLabelText('Super Admin Portal navigation');
    expect(nav).toHaveTextContent('Dashboard');
    expect(nav).toHaveTextContent('Audit logs');
    expect(nav).not.toHaveTextContent('My RFQs'); // customer-only
    expect(nav).not.toHaveTextContent('Product listings'); // seller-only
    expect(nav.querySelectorAll('[aria-disabled="true"]').length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Phase \d+/).length).toBeGreaterThan(0);
  });

  it('shows the real account identity and empty states instead of invented data', async () => {
    mockApi(meAs('customer'));
    renderApp('/customer');
    expect((await screen.findAllByText(/CU00001/)).length).toBeGreaterThanOrEqual(2); // header + sidebar
    expect(
      await screen.findByText('No order in progress. Approve a quotation to place one.'),
    ).toBeInTheDocument();
    expect(screen.getByText('No quotations waiting for you.')).toBeInTheDocument();
  });

  it('shows real orders returned by the API on the buyer dashboard', async () => {
    mockApi({
      ...meAs('customer'),
      'GET /orders/mine/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [
            {
              id: 'o1',
              order_public_id: 'ORD-2026-00001',
              seller_organization_name: 'Synthetic Polymers Ltd',
              listing_grade: 'PP Raffia',
              quantity_kg: '25000.000',
              price_per_kg: '96.00',
              total_amount: '2832000.00',
              status: 'in_transit',
              payment_confirmed_at: '2026-01-02T00:00:00Z',
              cancelled_at: null,
              cancelled_reason: '',
              created_at: '2026-01-01T00:00:00Z',
              updated_at: '2026-01-02T00:00:00Z',
            },
          ],
        }),
    });
    renderApp('/customer');
    expect((await screen.findAllByText('ORD-2026-00001')).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/25 MT/).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText('In transit').length).toBeGreaterThanOrEqual(1);
  });

  it('shows an error state with retry when a dashboard request fails', async () => {
    mockApi({
      ...meAs('seller'),
      'GET /assignments/mine/': () =>
        apiError(500, 'server_error', 'An unexpected error occurred.'),
    });
    renderApp('/seller');
    expect(await screen.findByText("Couldn't load this section.")).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument();
  });

  it('shows a loading state while dashboard data loads', async () => {
    mockApi({ ...meAs('customer'), 'GET /orders/mine/': () => new Promise<Response>(() => {}) });
    const { container } = renderApp('/customer');
    await screen.findByRole('heading', { name: DASHBOARD_HEADING.customer });
    await waitFor(() => expect(container.querySelector('[aria-busy="true"]')).not.toBeNull());
  });
});
