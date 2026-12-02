import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { apiError, emptyOrgs, json, makeUser, mockApi, renderApp } from './utils';

afterEach(() => {
  vi.unstubAllGlobals();
  document.cookie = 'pcm_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/';
});

describe('login form', () => {
  beforeEach(() => {
    document.cookie = 'pcm_csrf=tok123; path=/';
  });

  it('validates required fields client-side without calling the API', async () => {
    const { fn } = mockApi({ 'GET /auth/me/': () => apiError(401, 'not_authenticated', 'x') });
    renderApp('/login');
    await userEvent.click(await screen.findByRole('button', { name: /sign in/i }));
    expect(await screen.findByText('Enter your email address')).toBeInTheDocument();
    expect(screen.getByText('Enter your password')).toBeInTheDocument();
    expect(
      fn.mock.calls.every(([u]) => !String(u instanceof Request ? u.url : u).includes('login')),
    ).toBe(true);
  });

  it('rejects a malformed email', async () => {
    mockApi({ 'GET /auth/me/': () => apiError(401, 'not_authenticated', 'x') });
    renderApp('/login');
    await userEvent.type(await screen.findByLabelText('Email'), 'not-an-email');
    await userEvent.type(screen.getByLabelText('Password'), 'x');
    await userEvent.click(screen.getByRole('button', { name: /sign in/i }));
    expect(await screen.findByText('Enter a valid email address')).toBeInTheDocument();
  });

  it('signs in, sends the CSRF header, and lands in the right portal', async () => {
    let signedIn = false;
    const { calls } = mockApi({
      'GET /auth/me/': () =>
        signedIn ? json(makeUser('seller')) : apiError(401, 'not_authenticated', 'x'),
      'POST /auth/login/': () => {
        signedIn = true;
        return json(makeUser('seller'));
      },
      'GET /organizations/': emptyOrgs,
    });
    const { router } = renderApp('/login');
    await userEvent.type(await screen.findByLabelText('Email'), 'seller@example.test');
    await userEvent.type(screen.getByLabelText('Password'), 'Synthetic-Pass-1!');
    await userEvent.click(screen.getByRole('button', { name: /sign in/i }));
    await waitFor(() => expect(router.state.location.pathname).toBe('/seller'));
    const login = calls.find((c) => c.url.endsWith('/auth/login/'))!;
    expect(login.method).toBe('POST');
    expect(login.headers.get('X-CSRFToken')).toBe('tok123');
    expect(login.credentials).toBe('include');
  });

  it('shows the server error for bad credentials without revealing which field was wrong', async () => {
    mockApi({
      'GET /auth/me/': () => apiError(401, 'not_authenticated', 'x'),
      'POST /auth/login/': () => apiError(401, 'invalid_credentials', 'Invalid email or password.'),
    });
    renderApp('/login');
    await userEvent.type(await screen.findByLabelText('Email'), 'a@example.test');
    await userEvent.type(screen.getByLabelText('Password'), 'wrong');
    await userEvent.click(screen.getByRole('button', { name: /sign in/i }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid email or password.');
  });

  it('shows the lockout message on 429', async () => {
    mockApi({
      'GET /auth/me/': () => apiError(401, 'not_authenticated', 'x'),
      'POST /auth/login/': () =>
        apiError(429, 'too_many_attempts', 'Too many failed attempts. Try again later.'),
    });
    renderApp('/login');
    await userEvent.type(await screen.findByLabelText('Email'), 'a@example.test');
    await userEvent.type(screen.getByLabelText('Password'), 'x');
    await userEvent.click(screen.getByRole('button', { name: /sign in/i }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Too many failed attempts');
  });

  it('shows a friendly message when the server is unreachable', async () => {
    mockApi({
      'GET /auth/me/': () => apiError(401, 'not_authenticated', 'x'),
      'POST /auth/login/': () => {
        throw new TypeError('Failed to fetch');
      },
    });
    renderApp('/login');
    await userEvent.type(await screen.findByLabelText('Email'), 'a@example.test');
    await userEvent.type(screen.getByLabelText('Password'), 'x');
    await userEvent.click(screen.getByRole('button', { name: /sign in/i }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Cannot reach the server');
  });
});

describe('session handling', () => {
  it('refreshes an expired access token once and retries the request', async () => {
    document.cookie = 'pcm_csrf=tok123; path=/';
    let refreshed = false;
    const { calls } = mockApi({
      'GET /auth/me/': () =>
        refreshed ? json(makeUser('customer')) : apiError(401, 'not_authenticated', 'expired'),
      'POST /auth/refresh/': () => {
        refreshed = true;
        return json({ detail: 'Session refreshed.' });
      },
      'GET /organizations/': emptyOrgs,
    });
    renderApp('/customer');
    expect(await screen.findByRole('heading', { name: 'Customer Portal' })).toBeInTheDocument();
    expect(calls.filter((c) => c.url.endsWith('/auth/refresh/'))).toHaveLength(1);
  });

  it('falls back to login when the refresh token is also invalid', async () => {
    document.cookie = 'pcm_csrf=tok123; path=/';
    mockApi({
      'GET /auth/me/': () => apiError(401, 'not_authenticated', 'expired'),
      'POST /auth/refresh/': () => apiError(401, 'invalid_refresh', 'Session expired.'),
    });
    const { router } = renderApp('/customer');
    await waitFor(() => expect(router.state.location.pathname).toBe('/login'));
  });

  it('signs out: calls logout, clears cached data and returns to login', async () => {
    document.cookie = 'pcm_csrf=tok123; path=/';
    let loggedOut = false;
    const { calls } = mockApi({
      'GET /auth/me/': () =>
        loggedOut ? apiError(401, 'not_authenticated', 'x') : json(makeUser('customer')),
      'GET /organizations/': emptyOrgs,
      'POST /auth/logout/': () => {
        loggedOut = true;
        return new Response(null, { status: 204 });
      },
    });
    const { router } = renderApp('/customer');
    await userEvent.click(await screen.findByRole('button', { name: /sign out/i }));
    await waitFor(() => expect(router.state.location.pathname).toBe('/login'));
    expect(calls.some((c) => c.url.endsWith('/auth/logout/'))).toBe(true);
  });

  it('never writes auth data to web storage', async () => {
    document.cookie = 'pcm_csrf=tok123; path=/';
    mockApi({
      'GET /auth/me/': () => json(makeUser('customer')),
      'GET /organizations/': emptyOrgs,
    });
    renderApp('/customer');
    await screen.findByRole('heading', { name: 'Customer Portal' });
    /* eslint-disable no-restricted-properties -- asserting that nothing is stored */
    expect(window.localStorage.length).toBe(0);
    expect(window.sessionStorage.length).toBe(0);
    /* eslint-enable no-restricted-properties */
  });
});
