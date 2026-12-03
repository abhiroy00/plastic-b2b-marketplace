import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { apiError, emptyOrgs, json, makeUser, mockApi, renderApp } from './utils';

afterEach(() => {
  document.cookie = 'pcm_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/';
});

describe('registration', () => {
  beforeEach(() => {
    document.cookie = 'pcm_csrf=tok123; path=/';
  });

  it('validates required fields client-side without calling the API', async () => {
    const { fn } = mockApi({ 'GET /auth/me/': () => apiError(401, 'not_authenticated', 'x') });
    renderApp('/register');
    await userEvent.click(await screen.findByRole('button', { name: /create account/i }));
    expect(await screen.findByText('Enter your full name')).toBeInTheDocument();
    expect(
      fn.mock.calls.every(([u]) => !String(u instanceof Request ? u.url : u).includes('register')),
    ).toBe(true);
  });

  it('registers, signs in and lands in the right portal', async () => {
    let registered = false;
    mockApi({
      'GET /auth/me/': () =>
        registered ? json(makeUser('customer')) : apiError(401, 'not_authenticated', 'x'),
      'POST /auth/register/': () => {
        registered = true;
        return json(makeUser('customer'), 201);
      },
      'GET /organizations/': emptyOrgs,
    });
    const { router } = renderApp('/register');
    await userEvent.type(await screen.findByLabelText('Full name'), 'Priya Sharma');
    await userEvent.type(screen.getByLabelText('Company / business name'), 'Sharma Polymers');
    await userEvent.type(screen.getByLabelText('Email'), 'priya@example.test');
    await userEvent.type(screen.getByLabelText('Password'), 'Correct-Horse-Battery-99!');
    await userEvent.click(screen.getByRole('button', { name: /create account/i }));
    await waitFor(() => expect(router.state.location.pathname).toBe('/customer'));
  });

  it('shows a server validation error, e.g. a duplicate email', async () => {
    mockApi({
      'GET /auth/me/': () => apiError(401, 'not_authenticated', 'x'),
      'POST /auth/register/': () =>
        json(
          {
            error: {
              code: 'validation_error',
              message: 'Request validation failed.',
              details: { email: ['An account with this email already exists.'] },
            },
          },
          400,
        ),
    });
    renderApp('/register');
    await userEvent.type(await screen.findByLabelText('Full name'), 'Priya Sharma');
    await userEvent.type(screen.getByLabelText('Company / business name'), 'Sharma Polymers');
    await userEvent.type(screen.getByLabelText('Email'), 'priya@example.test');
    await userEvent.type(screen.getByLabelText('Password'), 'Correct-Horse-Battery-99!');
    await userEvent.click(screen.getByRole('button', { name: /create account/i }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Request validation failed.');
  });
});

describe('forgot / reset password', () => {
  beforeEach(() => {
    document.cookie = 'pcm_csrf=tok123; path=/';
  });

  it('always shows the generic confirmation, never revealing whether the email exists', async () => {
    mockApi({
      'GET /auth/me/': () => apiError(401, 'not_authenticated', 'x'),
      'POST /auth/password/reset/request/': () =>
        json({ detail: 'If an account exists for this email, a reset code has been sent.' }),
    });
    renderApp('/forgot-password');
    await userEvent.type(await screen.findByLabelText('Email'), 'ghost@example.test');
    await userEvent.click(screen.getByRole('button', { name: /send reset code/i }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/sent a 6-digit reset code/i);
  });

  it('resets the password with the emailed code and returns to login', async () => {
    mockApi({
      'GET /auth/me/': () => apiError(401, 'not_authenticated', 'x'),
      'POST /auth/password/reset/confirm/': () => json({ detail: 'Password reset.' }),
    });
    const { router } = renderApp('/reset-password');
    await userEvent.type(await screen.findByLabelText('Email'), 'a@example.test');
    await userEvent.type(screen.getByLabelText('Reset code'), '123456');
    await userEvent.type(screen.getByLabelText('New password'), 'Correct-Horse-Battery-99!');
    await userEvent.click(screen.getByRole('button', { name: /reset password/i }));
    await waitFor(() => expect(router.state.location.pathname).toBe('/login'));
  });

  it('shows an error for an invalid or expired code', async () => {
    mockApi({
      'GET /auth/me/': () => apiError(401, 'not_authenticated', 'x'),
      'POST /auth/password/reset/confirm/': () =>
        apiError(400, 'invalid_otp', 'Invalid or expired code.'),
    });
    renderApp('/reset-password');
    await userEvent.type(await screen.findByLabelText('Email'), 'a@example.test');
    await userEvent.type(screen.getByLabelText('Reset code'), '000000');
    await userEvent.type(screen.getByLabelText('New password'), 'Correct-Horse-Battery-99!');
    await userEvent.click(screen.getByRole('button', { name: /reset password/i }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid or expired code.');
  });
});
