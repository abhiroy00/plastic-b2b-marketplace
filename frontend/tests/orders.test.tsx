import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type { AdminOrder, CustomerOrder, SellerOrder } from '@/types/api';
import { emptyOrgs, json, makeUser, mockApi, renderApp } from './utils';

afterEach(() => {
  document.cookie = 'pcm_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/';
});

beforeEach(() => {
  document.cookie = 'pcm_csrf=tok123; path=/';
});

const customerOrder: CustomerOrder = {
  id: 'order-1',
  order_public_id: 'ORD-2026-00001',
  seller_organization_name: 'Dev Seller organisation',
  listing_grade: 'PP H030SG',
  quantity_kg: '500.000',
  price_per_kg: '95.50',
  total_amount: '47750.00',
  status: 'payment_pending',
  payment_confirmed_at: null,
  cancelled_at: null,
  cancelled_reason: '',
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
};

const sellerOrder: SellerOrder = {
  id: 'order-1',
  order_public_id: 'ORD-2026-00001',
  customer_organization_name: 'Dev Customer organisation',
  listing_grade: 'PP H030SG',
  quantity_kg: '500.000',
  price_per_kg: '95.50',
  total_amount: '47750.00',
  status: 'payment_pending',
  payment_confirmed_at: null,
  cancelled_at: null,
  cancelled_reason: '',
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
};

const adminOrder: AdminOrder = {
  id: 'order-1',
  order_public_id: 'ORD-2026-00001',
  customer_organization_name: 'Dev Customer organisation',
  customer_public_id: 'CU00001',
  seller_organization_name: 'Dev Seller organisation',
  seller_public_id: 'SL0001',
  listing_grade: 'PP H030SG',
  quantity_kg: '500.000',
  price_per_kg: '95.50',
  total_amount: '47750.00',
  status: 'payment_pending',
  payment_confirmed_at: null,
  cancelled_at: null,
  cancelled_reason: '',
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
};

describe('customer My Orders page', () => {
  it('shows the seller organisation name, never contact details, and cancels an order', async () => {
    let cancelled = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('customer')),
      'GET /organizations/': emptyOrgs,
      'GET /orders/mine/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [{ ...customerOrder, status: cancelled ? 'cancelled' : 'payment_pending' }],
        }),
      'POST /orders/mine/order-1/cancel/': () => {
        cancelled = true;
        return json({
          ...customerOrder,
          status: 'cancelled',
          cancelled_reason: 'No longer needed',
        });
      },
    });
    renderApp('/customer/orders');
    expect(await screen.findByText('ORD-2026-00001')).toBeInTheDocument();
    expect(screen.getByText(/Dev Seller organisation/)).toBeInTheDocument();
    expect(screen.queryByText(/email|phone/i)).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /cancel order/i }));
    await userEvent.type(screen.getByLabelText('Reason for cancelling'), 'No longer needed');
    await userEvent.click(screen.getByRole('button', { name: /confirm cancel/i }));

    await waitFor(() => expect(screen.getByText('Cancelled')).toBeInTheDocument());
  });
});

describe('seller Orders page', () => {
  it('shows the customer organisation name, read-only', async () => {
    mockApi({
      'GET /auth/me/': () => json(makeUser('seller')),
      'GET /organizations/': emptyOrgs,
      'GET /orders/seller/': () =>
        json({ count: 1, next: null, previous: null, results: [sellerOrder] }),
    });
    renderApp('/seller/orders');
    expect(await screen.findByText('ORD-2026-00001')).toBeInTheDocument();
    expect(screen.getByText(/Dev Customer organisation/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /cancel/i })).not.toBeInTheDocument();
  });
});

describe('admin Orders page', () => {
  it('confirms payment, moving the order to processing', async () => {
    let confirmed = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('super_admin')),
      'GET /organizations/': emptyOrgs,
      'GET /orders/admin/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [{ ...adminOrder, status: confirmed ? 'processing' : 'payment_pending' }],
        }),
      'POST /orders/admin/order-1/confirm-payment/': () => {
        confirmed = true;
        return json({ ...adminOrder, status: 'processing' });
      },
    });
    renderApp('/admin/orders');
    expect(await screen.findByText('ORD-2026-00001')).toBeInTheDocument();
    expect(screen.getByText(/Dev Customer organisation \(CU00001\)/)).toBeInTheDocument();
    expect(screen.getByText(/Dev Seller organisation \(SL0001\)/)).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /confirm payment/i }));
    await waitFor(() =>
      expect(screen.getByText('Processing', { selector: 'span' })).toBeInTheDocument(),
    );
  });

  it('marks a pending payment as failed', async () => {
    let failed = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('super_admin')),
      'GET /organizations/': emptyOrgs,
      'GET /orders/admin/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [{ ...adminOrder, status: failed ? 'payment_failed' : 'payment_pending' }],
        }),
      'POST /orders/admin/order-1/fail-payment/': () => {
        failed = true;
        return json({ ...adminOrder, status: 'payment_failed' });
      },
    });
    renderApp('/admin/orders');
    expect(await screen.findByText('ORD-2026-00001')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /mark payment failed/i }));
    await userEvent.type(screen.getByLabelText('Reason payment failed'), 'Card declined');
    await userEvent.click(screen.getByRole('button', { name: /^confirm$/i }));
    expect(
      await screen.findByText('Payment failed', { selector: 'span' }, { timeout: 10000 }),
    ).toBeInTheDocument();
  }, 15000);

  it('retries a failed payment back to pending', async () => {
    let retried = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('super_admin')),
      'GET /organizations/': emptyOrgs,
      'GET /orders/admin/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [{ ...adminOrder, status: retried ? 'payment_pending' : 'payment_failed' }],
        }),
      'POST /orders/admin/order-1/retry-payment/': () => {
        retried = true;
        return json({ ...adminOrder, status: 'payment_pending' });
      },
    });
    renderApp('/admin/orders');
    expect(await screen.findByText('ORD-2026-00001')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /retry payment/i }));
    expect(
      await screen.findByText('Payment pending', { selector: 'span' }, { timeout: 10000 }),
    ).toBeInTheDocument();
  }, 15000);
});
