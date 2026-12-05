import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { toKg } from '@/lib/quantity';
import type { PublicGrade, PublicOffer } from '@/types/api';
import { apiError, json, makeUser, mockApi, renderApp } from './utils';

afterEach(() => {
  vi.unstubAllGlobals();
  document.cookie = 'pcm_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/';
});
beforeEach(() => {
  document.cookie = 'pcm_csrf=tok123; path=/';
});

const page = <T,>(results: T[]) =>
  json({ count: results.length, next: null, previous: null, results });
const anonymous = () => apiError(401, 'not_authenticated', 'x');

const CATEGORY = {
  id: 'c1',
  name: 'Polypropylene',
  slug: 'polypropylene',
  description: 'PP grades',
  grade_count: 1,
  seller_count: 2,
  min_price: '96.00',
};

const GRADE: PublicGrade = {
  id: '11111111-1111-1111-1111-111111111111',
  name: 'PP Raffia Grade',
  code: 'PP-R',
  description: 'Woven sacks',
  category: 'c1',
  category_name: 'Polypropylene',
  category_slug: 'polypropylene',
  specifications: [
    { attribute_id: 'a1', name: 'MFI', unit: 'g/10 min', value_text: '', value_number: '3.5000' },
  ],
  seller_count: 2,
  min_price: '96.00',
  max_price: '99.00',
  min_moq_kg: '1000.000',
  in_stock: true,
  avg_rating: '4.60',
  review_count: 3,
  completed_orders: 3,
  has_tds: true,
  has_sds: false,
  created_at: '2026-01-01T00:00:00Z',
};

const OFFER: PublicOffer = {
  id: '22222222-2222-2222-2222-222222222222',
  seller_public_id: 'SL0007',
  seller_since: 2026,
  seller_city: 'Ahmedabad',
  seller_state: 'Gujarat',
  seller_rating: '4.80',
  seller_review_count: 5,
  seller_completed_orders: 5,
  kyc_verified: true,
  price_per_kg: '96.00',
  display_unit: 'kg',
  moq_kg: '1000.000',
  packaging: '25 kg bag',
  lead_time_days: 3,
  stock_status: 'in_stock',
};

const STOREFRONT = {
  'GET /storefront/categories/': () => page([CATEGORY]),
  'GET /storefront/categories/polypropylene/': () => json(CATEGORY),
  'GET /storefront/categories/polypropylene/facets/': () =>
    json({
      numeric_attributes: [],
      text_attributes: [],
      states: [],
      price_min: '96',
      price_max: '99',
    }),
  'GET /storefront/grades/': () => page([GRADE]),
  [`GET /storefront/grades/${GRADE.id}/`]: () => json(GRADE),
  [`GET /storefront/grades/${GRADE.id}/offers/`]: () => page([OFFER]),
  [`GET /storefront/grades/${GRADE.id}/reviews/`]: () => page([]),
  [`GET /storefront/grades/${GRADE.id}/rating-summary/`]: () =>
    json({ avg_rating: '4.60', review_count: 0, distribution: {} }),
  'GET /storefront/sellers/top/': () => json([]),
  // An anonymous visitor's refresh attempt fails just like in production.
  'POST /auth/refresh/': () => apiError(401, 'invalid_refresh', 'Session expired.'),
};

describe('quantity conversion', () => {
  it.each([
    ['25', 'MT', '25000'],
    ['2.5', 'MT', '2500'],
    ['0.25', 'MT', '250'],
    ['1.2345', 'MT', '1234'],
    ['750', 'kg', '750'],
  ] as const)('converts %s %s to %s kg exactly', (value, unit, kg) => {
    expect(toKg(value, unit)).toBe(kg);
  });
});

describe('public storefront', () => {
  it('lets an anonymous visitor browse a category with prices and seller counts', async () => {
    mockApi({ ...STOREFRONT, 'GET /auth/me/': anonymous });
    renderApp('/materials/polypropylene');
    expect(
      await screen.findByRole('heading', { name: 'Polypropylene', level: 1 }),
    ).toBeInTheDocument();
    const grades = await screen.findByRole('region', { name: 'Grades' });
    expect(await within(grades).findByText('PP Raffia Grade')).toBeInTheDocument();
    expect(within(grades).getByText('₹96')).toBeInTheDocument();
    expect(within(grades).getByText(/2 verified sellers/)).toBeInTheDocument();
  });

  it('sends filters and sorting to the API as query parameters', async () => {
    const { calls } = mockApi({ ...STOREFRONT, 'GET /auth/me/': anonymous });
    renderApp('/materials/polypropylene');
    await screen.findByText('PP Raffia Grade');
    await userEvent.click(screen.getByLabelText('In stock now'));
    await userEvent.selectOptions(screen.getByLabelText('Sort by'), 'price_asc');
    await waitFor(() => {
      const last = calls.filter((c) => c.url.includes('/storefront/grades/?')).at(-1)!;
      const params = new URL(last.url).searchParams;
      expect(params.get('category')).toBe('polypropylene');
      expect(params.get('in_stock')).toBe('true');
      expect(params.get('ordering')).toBe('price_asc');
    });
  });

  it('shows the compare-sellers table by seller public ID only, with a Mode B link', async () => {
    mockApi({ ...STOREFRONT, 'GET /auth/me/': anonymous });
    renderApp(`/grades/${GRADE.id}`);
    expect(
      await screen.findByRole('heading', { name: 'PP Raffia Grade', level: 1 }),
    ).toBeInTheDocument();
    const table = await screen.findByRole('table');
    expect(within(table).getByText('SL0007')).toBeInTheDocument();
    expect(within(table).getByText('Ahmedabad, Gujarat')).toBeInTheDocument();
    expect(within(table).getByRole('link', { name: 'Send request to SL0007' })).toHaveAttribute(
      'href',
      `/post-requirement?grade=${GRADE.id}&listing=${OFFER.id}`,
    );
  });

  it('asks anonymous visitors to sign in before posting a requirement', async () => {
    mockApi({ ...STOREFRONT, 'GET /auth/me/': anonymous });
    renderApp('/post-requirement');
    await waitFor(() =>
      expect(
        screen.getByRole('heading', { name: /sign in as a buyer to post a requirement/i }),
      ).toBeInTheDocument(),
    );
    expect(screen.getByRole('link', { name: 'Sign in' })).toHaveAttribute('href', '/login');
  });

  it('does not let a seller post a requirement', async () => {
    mockApi({ ...STOREFRONT, 'GET /auth/me/': () => json(makeUser('seller')) });
    renderApp('/post-requirement');
    expect(
      await screen.findByRole('heading', { name: /posted from a buyer account/i }),
    ).toBeInTheDocument();
  });

  it('submits a Mode B request with the chosen offer and the quantity in kg', async () => {
    let body: Record<string, unknown> | null = null;
    mockApi({
      ...STOREFRONT,
      'GET /auth/me/': () => json(makeUser('customer')),
      'POST /requirements/mine/': async (req) => {
        body = (await req.json()) as Record<string, unknown>;
        return json(
          {
            id: 'r1',
            public_id: 'RFQ-2026-00001',
            category: 'c1',
            category_name: 'Polypropylene',
            grade: GRADE.id,
            grade_name: GRADE.name,
            quantity_kg: '2500.000',
            target_price_per_kg: null,
            delivery_city: 'Pune',
            delivery_state: 'Maharashtra',
            notes: '',
            status: 'assigned',
            booking_mode: 'mode_b',
            cancelled_reason: '',
            created_at: '2026-01-01T00:00:00Z',
            updated_at: '2026-01-01T00:00:00Z',
          },
          201,
        );
      },
    });
    renderApp(`/post-requirement?grade=${GRADE.id}&listing=${OFFER.id}`);
    const submit = await screen.findByRole('button', { name: /send request to SL0007/i });
    await userEvent.type(screen.getByLabelText('Quantity *'), '2.5');
    await userEvent.type(screen.getByLabelText('Delivery city *'), 'Pune');
    await userEvent.type(screen.getByLabelText('Delivery state *'), 'Maharashtra');
    await userEvent.click(submit);
    expect(await screen.findByText('RFQ-2026-00001')).toBeInTheDocument();
    expect(body).toMatchObject({
      listing: OFFER.id,
      grade: GRADE.id,
      quantity_kg: '2500',
      delivery_city: 'Pune',
    });
    expect(body).not.toHaveProperty('seller_profile');
  });

  it('validates the requirement form before calling the API', async () => {
    const { calls } = mockApi({ ...STOREFRONT, 'GET /auth/me/': () => json(makeUser('customer')) });
    renderApp(`/post-requirement?grade=${GRADE.id}`);
    await userEvent.click(await screen.findByRole('button', { name: /submit to admin/i }));
    expect(await screen.findByText('Enter the quantity')).toBeInTheDocument();
    expect(screen.getByText('Enter the delivery city')).toBeInTheDocument();
    expect(calls.some((c) => c.method === 'POST')).toBe(false);
  });
});

describe('login account-type tabs', () => {
  it('switches the portal wording without changing the sign-in endpoint', async () => {
    mockApi({ 'GET /auth/me/': anonymous });
    renderApp('/login');
    expect(await screen.findByRole('button', { name: 'Sign in as Buyer' })).toBeInTheDocument();
    await userEvent.click(screen.getByRole('tab', { name: 'Seller' }));
    expect(screen.getByRole('button', { name: 'Sign in as Seller' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /register as a seller/i })).toHaveAttribute(
      'href',
      '/register?type=seller',
    );
    await userEvent.click(screen.getByRole('tab', { name: 'Admin' }));
    expect(screen.getByText(/admin accounts are created by the super admin/i)).toBeInTheDocument();
  });
});
