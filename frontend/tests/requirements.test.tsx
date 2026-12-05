import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type {
  AdminRequirement,
  EligibleSeller,
  ListingBrowseItem,
  MaterialCategory,
  Requirement,
  SellerAssignment,
} from '@/types/api';
import { emptyOrgs, json, makeUser, mockApi, renderApp } from './utils';

afterEach(() => {
  document.cookie = 'pcm_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/';
});

beforeEach(() => {
  document.cookie = 'pcm_csrf=tok123; path=/';
});

const category: MaterialCategory = {
  id: 'cat-1',
  name: 'Polypropylene',
  slug: 'polypropylene',
  description: '',
  is_active: true,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
};

const requirement: Requirement = {
  id: 'req-1',
  public_id: 'RFQ-2026-00001',
  category: 'cat-1',
  category_name: 'Polypropylene',
  grade: null,
  grade_name: '',
  quantity_kg: '500.000',
  target_price_per_kg: null,
  delivery_city: '',
  delivery_state: '',
  notes: 'Need PP H030SG',
  status: 'submitted',
  booking_mode: 'mode_a',
  cancelled_reason: '',
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
};

const adminRequirement: AdminRequirement = {
  ...requirement,
  organization_id: 'org-1',
  organization_name: 'Dev Customer organisation',
  is_escalated: false,
  escalation_note: '',
};

const eligibleSeller: EligibleSeller = {
  seller_profile_id: 'sp-1',
  organization_id: 'sorg-1',
  organization_name: 'Dev Seller organisation',
  available_kg: '1000.000',
  meets_quantity: true,
};

const sellerAssignment: SellerAssignment = {
  id: 'assign-1',
  status: 'pending',
  responded_at: null,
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
    status: 'assigned',
    created_at: '2026-01-01T00:00:00Z',
  },
};

describe('customer My RFQs page', () => {
  it('lists submitted requirements and allows submitting a new one', async () => {
    let submitted = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('customer')),
      'GET /organizations/': emptyOrgs,
      'GET /catalog/categories/': () =>
        json({ count: 1, next: null, previous: null, results: [category] }),
      'GET /requirements/mine/': () => json(submitted ? [requirement] : []),
      'POST /requirements/mine/': () => {
        submitted = true;
        return json(requirement, 201);
      },
    });
    renderApp('/customer/my-rfqs');
    expect(await screen.findByText('No requirements yet')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /new requirement/i }));
    await userEvent.selectOptions(await screen.findByLabelText('Material category'), 'cat-1');
    await userEvent.type(screen.getByLabelText('Quantity (kg)'), '500');
    await userEvent.click(screen.getByRole('button', { name: /submit requirement/i }));

    await waitFor(() => expect(screen.getByText('RFQ-2026-00001')).toBeInTheDocument());
  });
});

const browseItem: ListingBrowseItem = {
  id: 'listing-1',
  grade: 'grade-1',
  grade_name: 'H030SG',
  category_name: 'Polypropylene',
  seller_organization_name: 'Dev Seller organisation',
  seller_profile_id: 'sp-1',
  price_per_kg: '95.50',
  display_unit: 'kg',
  moq_kg: '100.000',
  packaging: '25kg HDPE bags',
  lead_time_days: 0,
  hsn_code: '',
  quantity_available_kg: '1000.000',
  created_at: '2026-01-01T00:00:00Z',
};

describe('customer Materials & sellers page (Booking Mode B)', () => {
  it('requests a specific seller directly from the browse listing', async () => {
    let submittedBody: unknown = null;
    mockApi({
      'GET /auth/me/': () => json(makeUser('customer')),
      'GET /organizations/': emptyOrgs,
      'GET /catalog/categories/': () =>
        json({ count: 1, next: null, previous: null, results: [category] }),
      'GET /listings/': () => json({ count: 1, next: null, previous: null, results: [browseItem] }),
      'POST /requirements/mine/': async (req) => {
        submittedBody = await req.json();
        return json({ ...requirement, booking_mode: 'mode_b' }, 201);
      },
    });
    renderApp('/customer/materials-sellers');
    await userEvent.click(await screen.findByRole('button', { name: /request this seller/i }));
    await userEvent.type(screen.getByLabelText('Quantity (kg)'), '250');
    await userEvent.click(screen.getByRole('button', { name: /send request/i }));

    await waitFor(() => expect(screen.getByText('Request sent')).toBeInTheDocument());
    expect(submittedBody).toMatchObject({
      grade: browseItem.grade,
      seller_profile: browseItem.seller_profile_id,
      quantity_kg: '250',
    });
  });
});

describe('seller Customer requests page', () => {
  it('shows only the D-05-safe requirement fields, never the customer org name', async () => {
    mockApi({
      'GET /auth/me/': () => json(makeUser('seller')),
      'GET /organizations/': emptyOrgs,
      'GET /assignments/mine/': () =>
        json({ count: 1, next: null, previous: null, results: [sellerAssignment] }),
    });
    renderApp('/seller/customer-requests');
    expect(await screen.findByText('RFQ-2026-00001')).toBeInTheDocument();
    expect(screen.getByText(/From customer CU00001/)).toBeInTheDocument();
    expect(screen.queryByText(/Dev Customer organisation/)).not.toBeInTheDocument();
  });

  it('accepts an assignment', async () => {
    let status: 'pending' | 'accepted' = 'pending';
    mockApi({
      'GET /auth/me/': () => json(makeUser('seller')),
      'GET /organizations/': emptyOrgs,
      'GET /assignments/mine/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [{ ...sellerAssignment, status }],
        }),
      'POST /assignments/mine/assign-1/accept/': () => {
        status = 'accepted';
        return json({ ...sellerAssignment, status });
      },
    });
    renderApp('/seller/customer-requests');
    await userEvent.click(await screen.findByRole('button', { name: 'Accept' }));
    await waitFor(() => expect(screen.getByText('Accepted')).toBeInTheDocument());
  });
});

describe('admin RFQs & assignment page', () => {
  it('lists requirements and assigns an eligible seller', async () => {
    let assigned = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('super_admin')),
      'GET /organizations/': emptyOrgs,
      'GET /requirements/admin/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [{ ...adminRequirement, status: assigned ? 'assigned' : 'submitted' }],
        }),
      'GET /assignments/admin/requirements/req-1/eligible-sellers/': () => json([eligibleSeller]),
      'POST /assignments/admin/requirements/req-1/assign/': () => {
        assigned = true;
        return json([{ id: 'assign-1' }], 201);
      },
    });
    renderApp('/admin/rfqs-assignment');
    expect(await screen.findByText('RFQ-2026-00001')).toBeInTheDocument();
    expect(screen.getByText(/Dev Customer organisation/)).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /assign sellers/i }));
    await userEvent.click(await screen.findByRole('button', { name: /Dev Seller organisation/ }));
    await userEvent.click(screen.getByRole('button', { name: /assign selected seller/i }));

    await waitFor(() => expect(screen.getAllByText('Assigned').length).toBeGreaterThan(1));
  });
});
