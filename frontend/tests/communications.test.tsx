import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type {
  AdminMessage,
  AdminQuotation,
  CustomerQuotation,
  Message,
  SellerAssignment,
} from '@/types/api';
import { emptyOrgs, json, makeUser, mockApi, renderApp } from './utils';

afterEach(() => {
  document.cookie = 'pcm_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/';
});

beforeEach(() => {
  document.cookie = 'pcm_csrf=tok123; path=/';
});

const assignment: SellerAssignment = {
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
    notes: '',
    status: 'accepted',
    created_at: '2026-01-01T00:00:00Z',
  },
};

const customerQuotation: CustomerQuotation = {
  id: 'quote-1',
  public_id: 'QT-2026-00001',
  requirement_id: 'req-1',
  requirement_public_id: 'RFQ-2026-00001',
  assignment_id: 'assign-1',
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

describe('admin-mediated messaging (Phase 11, communications half)', () => {
  it('lets the seller view and post messages on their own assignment', async () => {
    const message: Message = {
      id: 'msg-1',
      sender_role: 'seller',
      body: 'We can ship Monday.',
      created_at: '2026-01-01T00:00:00Z',
    };
    let posted = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('seller')),
      'GET /organizations/': emptyOrgs,
      'GET /assignments/mine/': () =>
        json({ count: 1, next: null, previous: null, results: [assignment] }),
      'GET /communications/seller/assignments/assign-1/messages/': () =>
        json(posted ? [message] : []),
      'POST /communications/seller/assignments/assign-1/messages/': () => {
        posted = true;
        return json(message, 201);
      },
    });
    renderApp('/seller/customer-requests');

    await userEvent.click(await screen.findByRole('button', { name: /messages/i }));
    expect(await screen.findByText('No messages yet.')).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText('Message'), 'We can ship Monday.');
    await userEvent.click(screen.getByRole('button', { name: /^send$/i }));

    expect(await screen.findByText('We can ship Monday.')).toBeInTheDocument();
  });

  it('never shows the seller the customer-only side of the thread', async () => {
    mockApi({
      'GET /auth/me/': () => json(makeUser('seller')),
      'GET /organizations/': emptyOrgs,
      'GET /assignments/mine/': () =>
        json({ count: 1, next: null, previous: null, results: [assignment] }),
      'GET /communications/seller/assignments/assign-1/messages/': () => json([]),
    });
    renderApp('/seller/customer-requests');

    await userEvent.click(await screen.findByRole('button', { name: /messages/i }));
    expect(await screen.findByText('No messages yet.')).toBeInTheDocument();
  });

  it('lets the customer view and post messages on their own quotation thread', async () => {
    const message: Message = {
      id: 'msg-1',
      sender_role: 'customer',
      body: 'When can you ship?',
      created_at: '2026-01-01T00:00:00Z',
    };
    let posted = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('customer')),
      'GET /organizations/': emptyOrgs,
      'GET /quotations/customer/': () =>
        json({ count: 1, next: null, previous: null, results: [customerQuotation] }),
      'GET /communications/mine/assignments/assign-1/messages/': () =>
        json(posted ? [message] : []),
      'POST /communications/mine/assignments/assign-1/messages/': () => {
        posted = true;
        return json(message, 201);
      },
    });
    renderApp('/customer/quotations');

    await userEvent.click(await screen.findByRole('button', { name: /messages/i }));
    await userEvent.type(screen.getByLabelText('Message'), 'When can you ship?');
    await userEvent.click(screen.getByRole('button', { name: /^send$/i }));

    expect(await screen.findByText('When can you ship?')).toBeInTheDocument();
  });

  it('lets the admin see both sides and relay a message to the seller', async () => {
    const customerMessage: AdminMessage = {
      id: 'msg-1',
      sender_role: 'customer',
      body: 'When can you ship?',
      audience: 'customer',
      created_at: '2026-01-01T00:00:00Z',
    };
    const relay: AdminMessage = {
      id: 'msg-2',
      sender_role: 'admin',
      body: 'Customer asks about timing.',
      audience: 'seller',
      created_at: '2026-01-01T00:00:01Z',
    };
    let relayed = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('super_admin')),
      'GET /organizations/': emptyOrgs,
      'GET /quotations/admin/': () =>
        json({ count: 1, next: null, previous: null, results: [adminQuotation] }),
      'GET /communications/admin/assignments/assign-1/messages/': () =>
        json(relayed ? [customerMessage, relay] : [customerMessage]),
      'POST /communications/admin/assignments/assign-1/messages/': () => {
        relayed = true;
        return json(relay, 201);
      },
    });
    renderApp('/admin/quotations');

    await userEvent.click(await screen.findByRole('button', { name: /messages/i }));
    expect(await screen.findByText('When can you ship?')).toBeInTheDocument();

    await userEvent.selectOptions(screen.getByLabelText('Relay to'), 'seller');
    await userEvent.type(screen.getByLabelText('Message'), 'Customer asks about timing.');
    await userEvent.click(screen.getByRole('button', { name: /^send$/i }));

    await waitFor(() =>
      expect(screen.getByText('Customer asks about timing.')).toBeInTheDocument(),
    );
  });
});
