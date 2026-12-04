import { screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { apiError, emptyOrgs, json, makeUser, mockApi, renderApp } from './utils';
import type { Role } from '@/types/api';

afterEach(() => vi.unstubAllGlobals());

const meAs = (role: Role) => ({
  'GET /auth/me/': () => json(makeUser(role)),
  'GET /organizations/': emptyOrgs,
});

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
    ['customer', '/customer', 'Customer Portal'],
    ['seller', '/seller', 'Seller Portal'],
    ['super_admin', '/admin', 'Super Admin Portal'],
  ] as [Role, string, string][])(
    'lets a %s into their own portal shell',
    async (role, path, title) => {
      mockApi(meAs(role));
      renderApp(path);
      expect(await screen.findByRole('heading', { name: title })).toBeInTheDocument();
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

  it('redirects the root path to the signed-in user’s own portal', async () => {
    mockApi(meAs('seller'));
    const { router } = renderApp('/');
    await waitFor(() => expect(router.state.location.pathname).toBe('/seller'));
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

  it('shows the real account identity and an empty state instead of invented data', async () => {
    mockApi(meAs('customer'));
    renderApp('/customer');
    expect((await screen.findAllByText('CU00001')).length).toBeGreaterThanOrEqual(2); // header + account card
    expect(await screen.findByText('No organisations yet')).toBeInTheDocument();
  });

  it('lists real organisations returned by the API', async () => {
    mockApi({
      ...meAs('seller'),
      'GET /organizations/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [
            {
              id: 'o1',
              name: 'Synthetic Polymers Ltd',
              org_type: 'seller',
              is_active: true,
              my_role: 'owner',
              created_at: '2026-01-01T00:00:00Z',
            },
          ],
        }),
    });
    renderApp('/seller');
    expect(await screen.findByText('Synthetic Polymers Ltd')).toBeInTheDocument();
    expect(screen.getByText('owner')).toBeInTheDocument();
  });

  it('shows an error state with retry when the organisations request fails', async () => {
    mockApi({
      ...meAs('seller'),
      'GET /organizations/': () => apiError(500, 'server_error', 'An unexpected error occurred.'),
    });
    renderApp('/seller');
    expect(await screen.findByText('An unexpected error occurred.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument();
  });

  it('shows a loading skeleton while organisations load', async () => {
    mockApi({ ...meAs('customer'), 'GET /organizations/': () => new Promise<Response>(() => {}) });
    const { container } = renderApp('/customer');
    await screen.findByRole('heading', { name: 'Customer Portal' });
    await waitFor(() => expect(container.querySelector('[aria-busy="true"]')).not.toBeNull());
  });
});
