import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type { AdminListing, ListingBrowseItem, MaterialCategory, MaterialGrade } from '@/types/api';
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

const grade: MaterialGrade = {
  id: 'grade-1',
  category: 'cat-1',
  category_name: 'Polypropylene',
  name: 'H030SG',
  code: '',
  description: '',
  tds_url: null,
  sds_url: null,
  is_active: true,
  specifications: [],
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
};

const browseItem: ListingBrowseItem = {
  id: 'listing-1',
  grade: 'grade-1',
  grade_name: 'H030SG',
  category_name: 'Polypropylene',
  seller_organization_name: 'Dev Seller organisation',
  seller_profile_id: 'seller-profile-1',
  price_per_kg: '95.50',
  display_unit: 'kg',
  moq_kg: '100.000',
  packaging: '25kg HDPE bags',
  lead_time_days: 0,
  hsn_code: '',
  quantity_available_kg: '1000.000',
  created_at: '2026-01-01T00:00:00Z',
};

const adminListing: AdminListing = {
  id: 'listing-1',
  grade: 'grade-1',
  grade_name: 'H030SG',
  price_per_kg: '95.50',
  display_unit: 'kg',
  moq_kg: '100.000',
  packaging: '25kg HDPE bags',
  lead_time_days: 0,
  hsn_code: '',
  status: 'pending_approval',
  rejection_reason: '',
  reviewed_at: null,
  is_active: true,
  quantity_available_kg: '0.000',
  reserved_kg: '0.000',
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
  organization_id: 'org-1',
  organization_name: 'Dev Seller organisation',
  reviewed_by_public_id: '',
};

describe('customer materials & sellers browse page', () => {
  it('shows listings from the catalog, gated to signed-in accounts', async () => {
    mockApi({
      'GET /auth/me/': () => json(makeUser('customer')),
      'GET /organizations/': emptyOrgs,
      'GET /catalog/categories/': () =>
        json({ count: 1, next: null, previous: null, results: [category] }),
      'GET /listings/': () => json({ count: 1, next: null, previous: null, results: [browseItem] }),
    });
    renderApp('/customer/materials-sellers');
    expect(await screen.findByText('H030SG')).toBeInTheDocument();
    expect(screen.getByText(/Dev Seller organisation/)).toBeInTheDocument();
    expect(screen.getByText('₹95.50/kg')).toBeInTheDocument();
  });

  it('shows an empty state when no listings match', async () => {
    mockApi({
      'GET /auth/me/': () => json(makeUser('customer')),
      'GET /organizations/': emptyOrgs,
      'GET /catalog/categories/': () => json({ count: 0, next: null, previous: null, results: [] }),
      'GET /listings/': () => json({ count: 0, next: null, previous: null, results: [] }),
    });
    renderApp('/customer/materials-sellers');
    expect(await screen.findByText('No listings match')).toBeInTheDocument();
  });
});

describe('seller product listings page', () => {
  it('shows an empty state and a form to create a listing', async () => {
    mockApi({
      'GET /auth/me/': () => json(makeUser('seller')),
      'GET /organizations/': emptyOrgs,
      'GET /listings/mine/': () => json({ count: 0, next: null, previous: null, results: [] }),
      'GET /catalog/grades/': () =>
        json({ count: 1, next: null, previous: null, results: [grade] }),
    });
    renderApp('/seller/product-listings');
    expect(await screen.findByText('No listings yet')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /new listing/i }));
    expect(await screen.findByLabelText('Material grade')).toBeInTheDocument();
  });

  it('creates a listing and shows it pending approval', async () => {
    let created = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('seller')),
      'GET /organizations/': emptyOrgs,
      'GET /listings/mine/': () =>
        json({
          count: created ? 1 : 0,
          next: null,
          previous: null,
          results: created ? [adminListing] : [],
        }),
      'GET /catalog/grades/': () =>
        json({ count: 1, next: null, previous: null, results: [grade] }),
      'POST /listings/mine/': () => {
        created = true;
        return json(adminListing, 201);
      },
    });
    renderApp('/seller/product-listings');
    await screen.findByText('No listings yet');

    await userEvent.click(screen.getByRole('button', { name: /new listing/i }));
    await userEvent.selectOptions(await screen.findByLabelText('Material grade'), 'grade-1');
    await userEvent.type(screen.getByLabelText('Price per kg (₹)'), '95.50');
    await userEvent.type(screen.getByLabelText('MOQ (kg)'), '100');
    await userEvent.click(screen.getByRole('button', { name: /create listing/i }));

    await waitFor(() => expect(screen.getByText('Pending approval')).toBeInTheDocument());
  });
});

describe('admin catalog page', () => {
  it('lists categories and pending listings for approval', async () => {
    mockApi({
      'GET /auth/me/': () => json(makeUser('super_admin')),
      'GET /organizations/': emptyOrgs,
      'GET /catalog/categories/': () =>
        json({ count: 1, next: null, previous: null, results: [category] }),
      'GET /catalog/attributes/': () => json({ count: 0, next: null, previous: null, results: [] }),
      'GET /catalog/grades/': () =>
        json({ count: 1, next: null, previous: null, results: [grade] }),
      'GET /listings/admin/': () =>
        json({ count: 1, next: null, previous: null, results: [adminListing] }),
    });
    renderApp('/admin/catalog');
    expect((await screen.findAllByText('Polypropylene')).length).toBeGreaterThan(0);
    expect(await screen.findByText(/H030SG - Dev Seller organisation/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Approve' })).toBeInTheDocument();
  });

  it('approves a pending listing', async () => {
    let status: 'pending_approval' | 'approved' = 'pending_approval';
    mockApi({
      'GET /auth/me/': () => json(makeUser('super_admin')),
      'GET /organizations/': emptyOrgs,
      'GET /catalog/categories/': () =>
        json({ count: 1, next: null, previous: null, results: [category] }),
      'GET /catalog/attributes/': () => json({ count: 0, next: null, previous: null, results: [] }),
      'GET /catalog/grades/': () =>
        json({ count: 1, next: null, previous: null, results: [grade] }),
      'GET /listings/admin/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [{ ...adminListing, status }],
        }),
      'POST /listings/admin/listing-1/approve/': () => {
        status = 'approved';
        return json({ ...adminListing, status });
      },
    });
    renderApp('/admin/catalog');
    await userEvent.click(await screen.findByRole('button', { name: 'Approve' }));
    await waitFor(() => expect(screen.getAllByText('Approved').length).toBeGreaterThan(1));
  });
});
