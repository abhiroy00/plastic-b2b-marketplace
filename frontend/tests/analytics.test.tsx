import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type { AdminKpis, AuditLogEntry, OrderKpis, PlatformSetting } from '@/types/api';
import { emptyOrgs, json, makeUser, mockApi, renderApp } from './utils';

afterEach(() => {
  document.cookie = 'pcm_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/';
});

beforeEach(() => {
  document.cookie = 'pcm_csrf=tok123; path=/';
});

const adminKpis: AdminKpis = {
  total_orders: 4,
  total_revenue: '12345.00',
  orders_by_status: {
    confirmed: 1,
    payment_pending: 0,
    payment_failed: 0,
    processing: 1,
    dispatched: 0,
    in_transit: 0,
    delivered: 0,
    delivery_failed: 0,
    completed: 2,
    cancelled: 0,
  },
  monthly_revenue: [{ month: '2026-11', revenue: '12345.00' }],
  active_sellers_count: 3,
  pending_rfqs_count: 2,
};

const sellerKpis: OrderKpis = {
  total_orders: 2,
  total_revenue: '5000.00',
  orders_by_status: { ...adminKpis.orders_by_status, completed: 1, processing: 1 },
  monthly_revenue: [{ month: '2026-11', revenue: '5000.00' }],
};

describe('admin Analytics page', () => {
  it('shows KPI tiles and an export link', async () => {
    mockApi({
      'GET /auth/me/': () => json(makeUser('super_admin')),
      'GET /organizations/': emptyOrgs,
      'GET /analytics/admin/kpis/': () => json(adminKpis),
    });
    renderApp('/admin/analytics');
    expect(await screen.findByText('4')).toBeInTheDocument();
    expect(screen.getByText('₹12345.00')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /export orders csv/i })).toHaveAttribute(
      'href',
      expect.stringContaining('/analytics/admin/reports/orders/export/'),
    );
  });
});

describe('admin Audit logs page', () => {
  it('lists entries and filters by action', async () => {
    const entry: AuditLogEntry = {
      id: 'log-1',
      created_at: '2026-01-01T00:00:00Z',
      actor_public_id: 'AD0001',
      action: 'order.confirmed',
      target_type: 'order',
      target_id: 'order-1',
      metadata: {},
      ip_address: null,
    };
    let lastAction: string | null = null;
    mockApi({
      'GET /auth/me/': () => json(makeUser('super_admin')),
      'GET /organizations/': emptyOrgs,
      'GET /audit/admin/': (req) => {
        lastAction = new URL(req.url).searchParams.get('action');
        return json({ count: 1, next: null, previous: null, results: [entry] });
      },
    });
    renderApp('/admin/audit-logs');
    expect(await screen.findByText('order.confirmed')).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText('Filter by action'), 'order.confirmed');
    await waitFor(() => expect(lastAction).toBe('order.confirmed'));
  });
});

describe('admin Platform settings page', () => {
  it('lists, edits and adds a setting', async () => {
    const user = userEvent.setup();
    let settings: PlatformSetting[] = [
      {
        key: 'support_email',
        value: 'support@example.test',
        description: 'Support inbox',
        is_public: true,
        created_at: '2026-01-01T00:00:00Z',
        updated_at: '2026-01-01T00:00:00Z',
      },
    ];
    mockApi({
      'GET /auth/me/': () => json(makeUser('super_admin')),
      'GET /organizations/': emptyOrgs,
      'GET /admin/settings/': () => json(settings),
      'PUT /admin/settings/banner_message/': (req) =>
        req.json().then((body) => {
          const created: PlatformSetting = {
            key: 'banner_message',
            value: body.value,
            description: body.description ?? '',
            is_public: false,
            created_at: '2026-01-02T00:00:00Z',
            updated_at: '2026-01-02T00:00:00Z',
          };
          settings = [...settings, created];
          return json(created);
        }),
    });
    renderApp('/admin/platform-settings');
    expect(await screen.findByText('support_email')).toBeInTheDocument();

    await user.type(screen.getByLabelText('New setting key'), 'banner_message');
    await user.type(screen.getByLabelText('New setting value'), 'Scheduled maintenance');
    await user.click(screen.getByRole('button', { name: /add setting/i }));
    await waitFor(() => expect(settings.some((s) => s.key === 'banner_message')).toBe(true));
  });
});

describe('seller Sales reports page', () => {
  it('shows the seller-scoped KPI tiles', async () => {
    mockApi({
      'GET /auth/me/': () => json(makeUser('seller')),
      'GET /organizations/': emptyOrgs,
      'GET /analytics/seller/kpis/': () => json(sellerKpis),
    });
    renderApp('/seller/sales-reports');
    expect(await screen.findByText('2')).toBeInTheDocument();
    expect(screen.getByText('₹5000.00')).toBeInTheDocument();
  });
});
