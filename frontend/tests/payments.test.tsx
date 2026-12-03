import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type { AdminPayment, CustomerOrder, PlatformSettings, SellerPayout } from '@/types/api';
import { emptyOrgs, json, makeUser, mockApi, renderApp } from './utils';

afterEach(() => {
  document.cookie = 'pcm_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/';
});

beforeEach(() => {
  document.cookie = 'pcm_csrf=tok123; path=/';
});

const pendingOrder: CustomerOrder = {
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

const paidOrder: CustomerOrder = {
  ...pendingOrder,
  status: 'processing',
};

const adminPayment: AdminPayment = {
  id: 'payment-1',
  order_id: 'order-1',
  order_public_id: 'ORD-2026-00001',
  status: 'paid',
  razorpay_order_id: 'order_dev_ORD-2026-00001',
  razorpay_payment_id: 'pay_dev_1',
  amount: '47750.00',
  gst_percent: '18.00',
  gst_amount: '8595.00',
  commission_percent: '5.00',
  commission_amount: '2387.50',
  seller_net_amount: '45362.50',
  paid_at: '2026-01-01T00:00:00Z',
  failure_reason: '',
  created_at: '2026-01-01T00:00:00Z',
};

const pendingPayout: SellerPayout = {
  id: 'payout-1',
  order_public_id: 'ORD-2026-00001',
  seller_organization_name: 'Dev Seller organisation',
  amount: '45362.50',
  status: 'pending',
  paid_at: null,
  note: '',
  created_at: '2026-01-01T00:00:00Z',
};

const platformSettings: PlatformSettings = { gst_percent: '18.00', commission_percent: '5.00' };

describe('customer Payments & Invoices page', () => {
  it('pays for a pending order through the dev-stub checkout', async () => {
    let paid = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('customer')),
      'GET /organizations/': emptyOrgs,
      'GET /orders/mine/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [paid ? paidOrder : pendingOrder],
        }),
      'POST /payments/mine/orders/order-1/create/': () =>
        json({
          id: 'payment-1',
          status: 'created',
          razorpay_order_id: 'order_dev_ORD-2026-00001',
          amount: '47750.00',
          paid_at: null,
          failure_reason: '',
          created_at: '2026-01-01T00:00:00Z',
        }),
      'POST /payments/mine/orders/order-1/confirm/': () => {
        paid = true;
        return json({
          id: 'payment-1',
          status: 'paid',
          razorpay_order_id: 'order_dev_ORD-2026-00001',
          amount: '47750.00',
          paid_at: '2026-01-01T00:00:00Z',
          failure_reason: '',
          created_at: '2026-01-01T00:00:00Z',
        });
      },
    });
    renderApp('/customer/payments-invoices');
    expect(await screen.findByText('ORD-2026-00001')).toBeInTheDocument();
    expect(screen.getByText('Payment pending', { selector: 'span' })).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /pay now/i }));
    await waitFor(() =>
      expect(screen.getByText('Paid', { selector: 'span' })).toBeInTheDocument(),
    );
    expect(screen.getByRole('link', { name: /download invoice/i })).toBeInTheDocument();
  });

  it('shows an empty state when there is nothing to pay', async () => {
    mockApi({
      'GET /auth/me/': () => json(makeUser('customer')),
      'GET /organizations/': emptyOrgs,
      'GET /orders/mine/': () => json({ count: 0, next: null, previous: null, results: [] }),
    });
    renderApp('/customer/payments-invoices');
    expect(await screen.findByText('Nothing to pay')).toBeInTheDocument();
  });
});

describe('admin Payments & Commission page', () => {
  it('lists payments and payouts, and marks a payout paid', async () => {
    let payoutPaid = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('super_admin')),
      'GET /organizations/': emptyOrgs,
      'GET /payments/admin/': () =>
        json({ count: 1, next: null, previous: null, results: [adminPayment] }),
      'GET /payments/admin/payouts/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [{ ...pendingPayout, status: payoutPaid ? 'paid' : 'pending' }],
        }),
      'GET /payments/admin/settings/': () => json(platformSettings),
      'POST /payments/admin/payouts/payout-1/mark-paid/': () => {
        payoutPaid = true;
        return json({ ...pendingPayout, status: 'paid', note: 'Paid via NEFT' });
      },
    });
    renderApp('/admin/payments-commission');

    expect(await screen.findAllByText('ORD-2026-00001')).toHaveLength(2);
    expect(screen.getByText(/GST \(18.00%\)/)).toBeInTheDocument();
    expect(screen.getByText(/Commission \(5.00%\)/)).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText('Payout note'), 'Paid via NEFT');
    await userEvent.click(screen.getByRole('button', { name: /mark paid/i }));

    await waitFor(() =>
      expect(screen.getAllByText('paid', { selector: 'span' }).length).toBeGreaterThan(0),
    );
  });

  it('updates the GST and commission settings', async () => {
    let gst = '18.00';
    let commission = '5.00';
    mockApi({
      'GET /auth/me/': () => json(makeUser('super_admin')),
      'GET /organizations/': emptyOrgs,
      'GET /payments/admin/': () => json({ count: 0, next: null, previous: null, results: [] }),
      'GET /payments/admin/payouts/': () =>
        json({ count: 0, next: null, previous: null, results: [] }),
      'GET /payments/admin/settings/': () => json({ gst_percent: gst, commission_percent: commission }),
      'PUT /payments/admin/settings/': async (req) => {
        const body = (await req.json()) as PlatformSettings;
        gst = body.gst_percent;
        commission = body.commission_percent;
        return json({ gst_percent: gst, commission_percent: commission });
      },
    });
    renderApp('/admin/payments-commission');

    const gstInput = await screen.findByLabelText('GST %');
    await userEvent.clear(gstInput);
    await userEvent.type(gstInput, '12.00');
    await userEvent.click(screen.getByRole('button', { name: /save/i }));

    await waitFor(() => expect(screen.getByText('Settings updated.')).toBeInTheDocument());
  });
});
