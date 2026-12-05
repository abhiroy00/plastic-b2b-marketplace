import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type { AdminOrder, CustomerOrder, SellerOrder, Shipment } from '@/types/api';
import { emptyOrgs, json, makeUser, mockApi, renderApp } from './utils';

afterEach(() => {
  document.cookie = 'pcm_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/';
});

beforeEach(() => {
  document.cookie = 'pcm_csrf=tok123; path=/';
});

const sellerOrder: SellerOrder = {
  id: 'order-1',
  order_public_id: 'ORD-2026-00001',
  customer_organization_name: 'Dev Customer organisation',
  listing_grade: 'PP H030SG',
  quantity_kg: '500.000',
  price_per_kg: '95.50',
  total_amount: '47750.00',
  status: 'processing',
  payment_confirmed_at: '2026-01-01T00:00:00Z',
  cancelled_at: null,
  cancelled_reason: '',
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
};

const customerOrder: CustomerOrder = {
  id: 'order-1',
  order_public_id: 'ORD-2026-00001',
  seller_organization_name: 'Dev Seller organisation',
  listing_grade: 'PP H030SG',
  quantity_kg: '500.000',
  price_per_kg: '95.50',
  total_amount: '47750.00',
  status: 'delivered',
  payment_confirmed_at: '2026-01-01T00:00:00Z',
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
  status: 'delivered',
  payment_confirmed_at: '2026-01-01T00:00:00Z',
  cancelled_at: null,
  cancelled_reason: '',
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
};

const shipment: Shipment = {
  id: 'shipment-1',
  order: 'order-1',
  status: 'dispatched',
  carrier_name: 'BlueDart',
  tracking_reference: 'BD123',
  dispatched_at: '2026-01-02T00:00:00Z',
  delivered_at: null,
  failure_reason: '',
  delivery_records: [],
  created_at: '2026-01-02T00:00:00Z',
};

describe('seller Orders page - dispatch and delivery', () => {
  it('dispatches a processing order', async () => {
    let dispatched = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('seller')),
      'GET /organizations/': emptyOrgs,
      'GET /orders/seller/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [{ ...sellerOrder, status: dispatched ? 'dispatched' : 'processing' }],
        }),
      'GET /logistics/seller/orders/order-1/shipments/': () => json(dispatched ? [shipment] : []),
      'POST /logistics/seller/orders/order-1/dispatch/': () => {
        dispatched = true;
        return json(shipment, 201);
      },
    });
    renderApp('/seller/orders');
    expect(await screen.findByText('ORD-2026-00001')).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText('Carrier name'), 'BlueDart');
    await userEvent.type(screen.getByLabelText('Tracking reference'), 'BD123');
    await userEvent.click(screen.getByRole('button', { name: /^dispatch$/i }));

    await waitFor(() =>
      expect(screen.getByText('Dispatched', { selector: 'span' })).toBeInTheDocument(),
    );
    expect(await screen.findByText(/BlueDart/)).toBeInTheDocument();
  });

  it('marks a dispatched order in transit, then delivered', async () => {
    let status: 'dispatched' | 'in_transit' | 'delivered' = 'dispatched';
    mockApi({
      'GET /auth/me/': () => json(makeUser('seller')),
      'GET /organizations/': emptyOrgs,
      'GET /orders/seller/': () =>
        json({ count: 1, next: null, previous: null, results: [{ ...sellerOrder, status }] }),
      'GET /logistics/seller/orders/order-1/shipments/': () => json([{ ...shipment, status }]),
      'POST /logistics/seller/orders/order-1/mark-in-transit/': () => {
        status = 'in_transit';
        return json({ ...shipment, status });
      },
      'POST /logistics/seller/orders/order-1/mark-delivered/': () => {
        status = 'delivered';
        return json({ ...shipment, status });
      },
    });
    renderApp('/seller/orders');
    expect(await screen.findByText('ORD-2026-00001')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /mark in transit/i }));
    await waitFor(() =>
      expect(screen.getByText('In transit', { selector: 'span' })).toBeInTheDocument(),
    );

    await userEvent.click(screen.getByRole('button', { name: /mark delivered/i }));
    await waitFor(() =>
      expect(screen.getByText('Delivered', { selector: 'span' })).toBeInTheDocument(),
    );
  });

  it('marks a delivery failed and redispatches', async () => {
    let status: 'dispatched' | 'delivery_failed' = 'dispatched';
    mockApi({
      'GET /auth/me/': () => json(makeUser('seller')),
      'GET /organizations/': emptyOrgs,
      'GET /orders/seller/': () =>
        json({ count: 1, next: null, previous: null, results: [{ ...sellerOrder, status }] }),
      'GET /logistics/seller/orders/order-1/shipments/': () =>
        json([
          {
            ...shipment,
            status,
            failure_reason: status === 'delivery_failed' ? 'No one home' : '',
          },
        ]),
      'POST /logistics/seller/orders/order-1/mark-delivery-failed/': () => {
        status = 'delivery_failed';
        return json({ ...shipment, status, failure_reason: 'No one home' });
      },
      'POST /logistics/seller/orders/order-1/redispatch/': () => {
        status = 'dispatched';
        return json({ ...shipment, status }, 201);
      },
    });
    renderApp('/seller/orders');
    expect(await screen.findByText('ORD-2026-00001')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /mark delivery failed/i }));
    await userEvent.type(screen.getByLabelText('Reason delivery failed'), 'No one home');
    await userEvent.click(screen.getByRole('button', { name: /^confirm$/i }));
    await waitFor(() =>
      expect(screen.getByText('Delivery failed', { selector: 'span' })).toBeInTheDocument(),
    );

    await userEvent.click(screen.getByRole('button', { name: /^redispatch$/i }));
    await waitFor(() =>
      expect(screen.getByText('Dispatched', { selector: 'span' })).toBeInTheDocument(),
    );
  });
});

describe('customer My Orders page - tracking and confirm receipt', () => {
  it('shows tracking info and confirms receipt once delivered', async () => {
    let completed = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('customer')),
      'GET /organizations/': emptyOrgs,
      'GET /orders/mine/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [{ ...customerOrder, status: completed ? 'completed' : 'delivered' }],
        }),
      'GET /logistics/mine/orders/order-1/shipments/': () =>
        json([{ ...shipment, status: 'delivered' }]),
      'POST /logistics/mine/orders/order-1/confirm-receipt/': () => {
        completed = true;
        return json({ ...customerOrder, status: 'completed' });
      },
    });
    renderApp('/customer/orders');
    expect(await screen.findByText('ORD-2026-00001')).toBeInTheDocument();
    expect(await screen.findByText(/BlueDart/)).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /confirm receipt/i }));
    await waitFor(() =>
      expect(screen.getByText('Completed', { selector: 'span' })).toBeInTheDocument(),
    );
  });
});

describe('admin Orders page - shipment monitoring and completion', () => {
  it('shows shipment history and marks a delivered order completed', async () => {
    let completed = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('super_admin')),
      'GET /organizations/': emptyOrgs,
      'GET /orders/admin/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [{ ...adminOrder, status: completed ? 'completed' : 'delivered' }],
        }),
      'GET /logistics/admin/orders/order-1/shipments/': () =>
        json([{ ...shipment, status: 'delivered', order_public_id: 'ORD-2026-00001' }]),
      'POST /logistics/admin/orders/order-1/complete/': () => {
        completed = true;
        return json({ ...adminOrder, status: 'completed' });
      },
    });
    renderApp('/admin/orders');
    expect(await screen.findByText('ORD-2026-00001')).toBeInTheDocument();
    expect(await screen.findByText(/BlueDart/)).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /mark completed/i }));
    await waitFor(() =>
      expect(screen.getByText('Completed', { selector: 'span' })).toBeInTheDocument(),
    );
  });
});
