import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type {
  AdminComplaint,
  AdminReview,
  Complaint,
  CustomerOrder,
  Review,
  SellerOrder,
} from '@/types/api';
import { emptyOrgs, json, makeUser, mockApi, renderApp } from './utils';

afterEach(() => {
  document.cookie = 'pcm_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/';
});

beforeEach(() => {
  document.cookie = 'pcm_csrf=tok123; path=/';
});

const completedOrder: CustomerOrder = {
  id: 'order-1',
  order_public_id: 'ORD-2026-00001',
  seller_organization_name: 'Dev Seller organisation',
  listing_grade: 'PP H030SG',
  quantity_kg: '500.000',
  price_per_kg: '95.50',
  total_amount: '47750.00',
  status: 'completed',
  payment_confirmed_at: '2026-01-01T00:00:00Z',
  cancelled_at: null,
  cancelled_reason: '',
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
};

const deliveredSellerOrder: SellerOrder = {
  id: 'order-1',
  order_public_id: 'ORD-2026-00001',
  customer_organization_name: 'Dev Customer organisation',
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

describe('customer Support & reviews page', () => {
  it('lets the customer leave a review and raise a complaint', async () => {
    const user = userEvent.setup();
    let reviewSubmitted = false;
    let complaintSubmitted = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('customer')),
      'GET /organizations/': emptyOrgs,
      'GET /orders/mine/': () =>
        json({ count: 1, next: null, previous: null, results: [completedOrder] }),
      'GET /complaints/mine/': () =>
        json({ count: 0, next: null, previous: null, results: [] as Complaint[] }),
      'GET /reviews/mine/orders/order-1/': () => (reviewSubmitted ? json(null) : json(null)),
      'POST /reviews/mine/orders/order-1/': (req) => {
        reviewSubmitted = true;
        return req.json().then((body) =>
          json({
            id: 'review-1',
            order: 'order-1',
            rating: body.rating,
            comment: body.comment,
            created_at: '2026-01-02T00:00:00Z',
          } satisfies Review),
        );
      },
      'POST /complaints/mine/orders/order-1/raise/': (req) => {
        complaintSubmitted = true;
        return req.json().then((body) =>
          json(
            {
              id: 'complaint-1',
              public_id: 'CMP-2026-00001',
              order: 'order-1',
              order_public_id: 'ORD-2026-00001',
              raised_by_role: 'customer',
              description: body.description,
              status: 'open',
              resolution_note: '',
              resolved_at: null,
              created_at: '2026-01-02T00:00:00Z',
            } satisfies Complaint,
            201,
          ),
        );
      },
    });

    renderApp('/customer/support-reviews');
    expect(await screen.findByText('ORD-2026-00001')).toBeInTheDocument();

    await user.click(await screen.findByRole('radio', { name: '4 stars' }));
    await user.type(screen.getByLabelText('Review comment'), 'Good quality material');
    await user.click(screen.getByRole('button', { name: /submit review/i }));
    await waitFor(() => expect(reviewSubmitted).toBe(true));

    await user.click(screen.getByRole('button', { name: /raise a complaint/i }));
    await user.type(screen.getByLabelText('Complaint description'), 'Late delivery');
    await user.click(screen.getByRole('button', { name: /^submit$/i }));
    await waitFor(() => expect(complaintSubmitted).toBe(true));
  });
});

describe('seller Orders page reviews and complaints', () => {
  it('shows a received review and lets the seller raise a complaint', async () => {
    const user = userEvent.setup();
    let complaintSubmitted = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('seller')),
      'GET /organizations/': emptyOrgs,
      'GET /orders/seller/': () =>
        json({ count: 1, next: null, previous: null, results: [deliveredSellerOrder] }),
      'GET /logistics/seller/orders/order-1/shipments/': () => json([]),
      'GET /reviews/seller/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [
            {
              id: 'review-1',
              order_public_id: 'ORD-2026-00001',
              rating: 5,
              comment: 'Great seller',
              created_at: '2026-01-02T00:00:00Z',
            },
          ],
        }),
      'POST /complaints/seller/orders/order-1/raise/': (req) => {
        complaintSubmitted = true;
        return req.json().then((body) =>
          json(
            {
              id: 'complaint-1',
              public_id: 'CMP-2026-00001',
              order: 'order-1',
              order_public_id: 'ORD-2026-00001',
              raised_by_role: 'seller',
              description: body.description,
              status: 'open',
              resolution_note: '',
              resolved_at: null,
              created_at: '2026-01-02T00:00:00Z',
            } satisfies Complaint,
            201,
          ),
        );
      },
    });

    renderApp('/seller/orders');
    expect(await screen.findByText('ORD-2026-00001')).toBeInTheDocument();
    expect(await screen.findByText(/Great seller/)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /raise a complaint/i }));
    await user.type(screen.getByLabelText('Complaint description'), 'Payment delay');
    await user.click(screen.getByRole('button', { name: /^submit$/i }));
    await waitFor(() => expect(complaintSubmitted).toBe(true));
  });
});

describe('admin Complaints & disputes page', () => {
  it('resolves a complaint and hides a review', async () => {
    const user = userEvent.setup();
    let status: AdminComplaint['status'] = 'open';
    let isHidden = false;

    mockApi({
      'GET /auth/me/': () => json(makeUser('super_admin')),
      'GET /organizations/': emptyOrgs,
      'GET /complaints/admin/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [
            {
              id: 'complaint-1',
              public_id: 'CMP-2026-00001',
              order: 'order-1',
              order_public_id: 'ORD-2026-00001',
              raised_by_role: 'customer',
              description: 'Wrong grade received',
              status,
              resolution_note: '',
              resolved_at: null,
              created_at: '2026-01-02T00:00:00Z',
              customer_organization_name: 'Dev Customer organisation',
              seller_organization_name: 'Dev Seller organisation',
            } satisfies AdminComplaint,
          ],
        }),
      'GET /reviews/admin/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [
            {
              id: 'review-1',
              order_public_id: 'ORD-2026-00001',
              rating: 2,
              comment: 'Not happy',
              created_at: '2026-01-02T00:00:00Z',
              customer_organization_name: 'Dev Customer organisation',
              seller_organization_name: 'Dev Seller organisation',
              is_hidden: isHidden,
              hidden_reason: '',
            } satisfies AdminReview,
          ],
        }),
      'POST /complaints/admin/complaint-1/mark-in-review/': () => {
        status = 'in_review';
        return json({ status: 'in_review' });
      },
      'POST /complaints/admin/complaint-1/resolve/': () => {
        status = 'resolved';
        return json({ status: 'resolved' });
      },
      'POST /reviews/admin/review-1/hide/': () => {
        isHidden = true;
        return json({ is_hidden: true });
      },
    });

    renderApp('/admin/complaints-disputes');
    expect(await screen.findByText('CMP-2026-00001')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /mark in review/i }));
    await screen.findByText('In review');

    await user.click(screen.getByRole('button', { name: /^resolve$/i }));
    await user.type(screen.getByLabelText('Resolve note'), 'Replacement arranged');
    await user.click(screen.getByRole('button', { name: /confirm/i }));
    await screen.findByText('Resolved');

    const reviewCard = screen.getByText('Not happy').closest('div.rounded-lg') as HTMLElement;
    await user.click(within(reviewCard).getByRole('button', { name: /^hide$/i }));
    await user.type(within(reviewCard).getByLabelText('Reason for hiding'), 'Abusive language');
    await user.click(within(reviewCard).getByRole('button', { name: /confirm hide/i }));
    await screen.findByText('Hidden');
  });
});
