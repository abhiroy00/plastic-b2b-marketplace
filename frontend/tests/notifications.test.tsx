import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type { Notification } from '@/types/api';
import { emptyOrgs, json, makeUser, mockApi, renderApp } from './utils';

afterEach(() => {
  document.cookie = 'pcm_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/';
});

beforeEach(() => {
  document.cookie = 'pcm_csrf=tok123; path=/';
});

const notification: Notification = {
  id: 'notif-1',
  notif_type: 'order_dispatched',
  title: 'Order dispatched',
  body: 'Order ORD-2026-00001 has been dispatched.',
  link: '',
  is_read: false,
  read_at: null,
  created_at: '2026-01-01T00:00:00Z',
};

describe('notification bell (shared portal header)', () => {
  it('shows an unread badge and lists notifications when opened', async () => {
    mockApi({
      'GET /auth/me/': () => json(makeUser('customer')),
      'GET /organizations/': emptyOrgs,
      'GET /notifications/mine/unread-count/': () => json({ unread_count: 1 }),
      'GET /notifications/mine/': () =>
        json({ count: 1, next: null, previous: null, results: [notification] }),
    });
    renderApp('/customer');

    expect(await screen.findByText('1')).toBeInTheDocument();

    await userEvent.click(await screen.findByRole('button', { name: /notifications/i }));
    expect(await screen.findByText('Order dispatched')).toBeInTheDocument();
    expect(screen.getByText(/has been dispatched/)).toBeInTheDocument();
  });

  it('marks a single notification read', async () => {
    let read = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('seller')),
      'GET /organizations/': emptyOrgs,
      'GET /notifications/mine/unread-count/': () => json({ unread_count: read ? 0 : 1 }),
      'GET /notifications/mine/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [{ ...notification, is_read: read }],
        }),
      'POST /notifications/mine/notif-1/read/': () => {
        read = true;
        return json({ ...notification, is_read: true });
      },
    });
    renderApp('/seller');

    await userEvent.click(await screen.findByRole('button', { name: /notifications/i }));
    const menu = await screen.findByRole('menu', { name: /notifications/i });
    await userEvent.click(await within(menu).findByRole('button', { name: /mark as read/i }));

    await waitFor(() => expect(screen.queryByText('1')).not.toBeInTheDocument());
  });

  it('marks every notification read', async () => {
    let markedAll = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('customer')),
      'GET /organizations/': emptyOrgs,
      'GET /notifications/mine/unread-count/': () => json({ unread_count: markedAll ? 0 : 2 }),
      'GET /notifications/mine/': () =>
        json({ count: 1, next: null, previous: null, results: [notification] }),
      'POST /notifications/mine/read-all/': () => {
        markedAll = true;
        return json({ marked: 2 });
      },
    });
    renderApp('/customer');

    await userEvent.click(await screen.findByRole('button', { name: /notifications/i }));
    const menu = await screen.findByRole('menu', { name: /notifications/i });
    await userEvent.click(within(menu).getByRole('button', { name: /mark all read/i }));

    await waitFor(() => expect(screen.queryByText('2')).not.toBeInTheDocument());
  });

  it('shows an empty state when there are no notifications', async () => {
    mockApi({
      'GET /auth/me/': () => json(makeUser('customer')),
      'GET /organizations/': emptyOrgs,
      'GET /notifications/mine/unread-count/': () => json({ unread_count: 0 }),
      'GET /notifications/mine/': () => json({ count: 0, next: null, previous: null, results: [] }),
    });
    renderApp('/customer');

    await userEvent.click(await screen.findByRole('button', { name: /notifications/i }));
    expect(await screen.findByText('No notifications yet')).toBeInTheDocument();
  });
});
