import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type {
  AdminQuotation,
  CustomerQuotation,
  SellerAssignment,
  SellerListing,
  SellerQuotation,
} from '@/types/api';
import { emptyOrgs, json, makeUser, mockApi, renderApp } from './utils';

afterEach(() => {
  document.cookie = 'pcm_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/';
});

beforeEach(() => {
  document.cookie = 'pcm_csrf=tok123; path=/';
});

const acceptedAssignment: SellerAssignment = {
  id: 'assign-1',
  status: 'accepted',
  responded_at: '2026-01-01T00:00:00Z',
  rejection_reason: '',
  created_at: '2026-01-01T00:00:00Z',
  requirement: {
    id: 'req-1',
    public_id: 'RFQ-2026-00001',
    customer_public_id: 'CU00001',
    category_name: 'Polypropylene',
    grade_name: '',
    quantity_kg: '500.000',
    target_price_per_kg: null,
    delivery_city: '',
    delivery_state: '',
    notes: 'Need PP H030SG',
    status: 'accepted',
    created_at: '2026-01-01T00:00:00Z',
  },
};

const sellerListing: SellerListing = {
  id: 'listing-1',
  grade: 'grade-1',
  grade_name: 'PP H030SG',
  price_per_kg: '95.50',
  display_unit: 'kg',
  moq_kg: '100.000',
  packaging: '',
  lead_time_days: 0,
  hsn_code: '',
  status: 'approved',
  rejection_reason: '',
  reviewed_at: '2026-01-01T00:00:00Z',
  is_active: true,
  quantity_available_kg: '1000.000',
  reserved_kg: '0.000',
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
};

const sellerQuotation: SellerQuotation = {
  id: 'quote-1',
  public_id: 'QT-2026-00001',
  assignment: 'assign-1',
  listing: 'listing-1',
  requirement_id: 'req-1',
  requirement_public_id: 'RFQ-2026-00001',
  version: 1,
  status: 'submitted',
  price_per_kg: '95.50',
  quantity_kg: '500.000',
  delivery_terms: '',
  payment_terms: '',
  notes: '',
  revision_note: '',
  rejection_reason: '',
  shared_at: null,
  expires_at: null,
  responded_at: null,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
};

const adminQuotation: AdminQuotation = {
  id: 'quote-1',
  public_id: 'QT-2026-00001',
  assignment: 'assign-1',
  listing: 'listing-1',
  requirement_id: 'req-1',
  requirement_public_id: 'RFQ-2026-00001',
  customer_organization_name: 'Dev Customer organisation',
  seller_profile_id: 'sp-1',
  seller_organization_name: 'Dev Seller organisation',
  version: 1,
  status: 'submitted',
  price_per_kg: '95.50',
  quantity_kg: '500.000',
  delivery_terms: '',
  payment_terms: '',
  notes: '',
  revision_note: '',
  rejection_reason: '',
  shared_at: null,
  expires_at: null,
  responded_at: null,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
};

const customerQuotation: CustomerQuotation = {
  id: 'quote-1',
  public_id: 'QT-2026-00001',
  requirement_id: 'req-1',
  requirement_public_id: 'RFQ-2026-00001',
  assignment_id: 'assignment-1',
  seller_public_id: 'SL0001',
  price_per_kg: '95.50',
  quantity_kg: '500.000',
  delivery_terms: '',
  payment_terms: '',
  notes: '',
  status: 'shared',
  shared_at: '2026-01-01T00:00:00Z',
  expires_at: '2099-01-01T00:00:00Z',
  responded_at: null,
  created_at: '2026-01-01T00:00:00Z',
};

describe('seller Quotations page', () => {
  it('submits a quote for an accepted assignment with no quotation yet', async () => {
    let submitted = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('seller')),
      'GET /organizations/': emptyOrgs,
      'GET /assignments/mine/': () =>
        json({ count: 1, next: null, previous: null, results: [acceptedAssignment] }),
      'GET /quotations/mine/': () =>
        json({
          count: submitted ? 1 : 0,
          next: null,
          previous: null,
          results: submitted ? [sellerQuotation] : [],
        }),
      'GET /listings/mine/': () =>
        json({ count: 1, next: null, previous: null, results: [sellerListing] }),
      'POST /quotations/mine/assignments/assign-1/submit/': () => {
        submitted = true;
        return json(sellerQuotation, 201);
      },
    });
    renderApp('/seller/quotations');
    await userEvent.selectOptions(
      await screen.findByLabelText('Listing to quote from'),
      'listing-1',
    );
    await userEvent.type(screen.getByLabelText('Price (₹/kg)'), '95.50');
    await userEvent.type(screen.getByLabelText('Quantity (kg)'), '500');
    await userEvent.click(screen.getByRole('button', { name: /submit quote/i }));

    await waitFor(() => expect(screen.getByText('QT-2026-00001')).toBeInTheDocument());
  });
});

describe('admin Quotations page', () => {
  it('shares a submitted quotation with the customer', async () => {
    let shared = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('super_admin')),
      'GET /organizations/': emptyOrgs,
      'GET /quotations/admin/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [{ ...adminQuotation, status: shared ? 'shared' : 'submitted' }],
        }),
      'POST /quotations/admin/quote-1/share/': () => {
        shared = true;
        return json({ ...adminQuotation, status: 'shared' });
      },
    });
    renderApp('/admin/quotations');
    expect(await screen.findByText('QT-2026-00001')).toBeInTheDocument();
    expect(screen.getByText(/Dev Seller organisation/)).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /share with customer/i }));
    await waitFor(() => expect(screen.getByText('Shared')).toBeInTheDocument());
  });
});

describe('customer Quotations page', () => {
  it('shows only the seller public ID, never the organisation name, and approves it', async () => {
    let approved = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('customer')),
      'GET /organizations/': emptyOrgs,
      'GET /quotations/customer/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [{ ...customerQuotation, status: approved ? 'approved' : 'shared' }],
        }),
      'POST /quotations/customer/quote-1/approve/': () => {
        approved = true;
        return json({ ...customerQuotation, status: 'approved' });
      },
    });
    renderApp('/customer/quotations');
    expect(await screen.findByText('QT-2026-00001')).toBeInTheDocument();
    expect(screen.getByText(/SL0001/)).toBeInTheDocument();
    expect(screen.queryByText(/Dev Seller organisation/)).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /approve/i }));
    await waitFor(() => expect(screen.getByText('Approved')).toBeInTheDocument());
  });
});
