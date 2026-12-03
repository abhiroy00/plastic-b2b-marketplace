import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type { AdminSellerProfile, SellerProfile } from '@/types/api';
import { emptyOrgs, json, makeUser, mockApi, renderApp } from './utils';

afterEach(() => {
  document.cookie = 'pcm_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/';
});

beforeEach(() => {
  document.cookie = 'pcm_csrf=tok123; path=/';
});

const pendingProfile: SellerProfile = {
  status: 'pending_submission',
  submitted_at: null,
  reviewed_at: null,
  rejection_reason: '',
  suspended_reason: '',
  documents: [],
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
};

describe('seller business verification page', () => {
  it('shows pending status with an upload control for each required document', async () => {
    mockApi({
      'GET /auth/me/': () => json(makeUser('seller')),
      'GET /organizations/': emptyOrgs,
      'GET /sellers/me/': () => json(pendingProfile),
    });
    renderApp('/seller/business-verification');
    expect(await screen.findByText('Not submitted')).toBeInTheDocument();
    expect(screen.getAllByRole('button', { name: /upload/i })).toHaveLength(3);
  });

  it('uploads a document and reflects it as uploaded', async () => {
    let uploaded = false;
    mockApi({
      'GET /auth/me/': () => json(makeUser('seller')),
      'GET /organizations/': emptyOrgs,
      'GET /sellers/me/': () =>
        json(
          uploaded
            ? {
                ...pendingProfile,
                documents: [
                  {
                    id: 'doc-1',
                    document_type: 'pan',
                    scan_status: 'skipped_dev',
                    created_at: '2026-01-01T00:00:00Z',
                    updated_at: '2026-01-01T00:00:00Z',
                  },
                ],
              }
            : pendingProfile,
        ),
      'POST /sellers/me/documents/': () => {
        uploaded = true;
        return json(pendingProfile, 201);
      },
    });
    renderApp('/seller/business-verification');
    await screen.findByText('Not submitted');

    const file = new File(['%PDF-1.4'], 'pan.pdf', { type: 'application/pdf' });
    const fileInput = document.getElementById('file-pan') as HTMLInputElement;
    await userEvent.upload(fileInput, file);

    expect(await screen.findByText('Replace')).toBeInTheDocument();
  });

  it('shows the rejection note when resubmission is required', async () => {
    mockApi({
      'GET /auth/me/': () => json(makeUser('seller')),
      'GET /organizations/': emptyOrgs,
      'GET /sellers/me/': () =>
        json({
          ...pendingProfile,
          status: 'resubmission_required',
          rejection_reason: 'PAN copy is illegible, please re-upload.',
        }),
    });
    renderApp('/seller/business-verification');
    expect(await screen.findByText('Resubmission required')).toBeInTheDocument();
    expect(screen.getByText('PAN copy is illegible, please re-upload.')).toBeInTheDocument();
  });
});

const sellerUnderReview: AdminSellerProfile = {
  organization_id: 'org-1',
  organization_name: 'Phase3 Plastics Pvt Ltd',
  status: 'under_review',
  submitted_at: '2026-01-01T00:00:00Z',
  reviewed_at: null,
  reviewed_by_public_id: '',
  rejection_reason: '',
  suspended_at: null,
  suspended_reason: '',
  documents: [
    {
      id: 'doc-1',
      document_type: 'pan',
      scan_status: 'skipped_dev',
      download_url: '/api/v1/sellers/admin/org-1/documents/doc-1/download/',
      created_at: '2026-01-01T00:00:00Z',
      updated_at: '2026-01-01T00:00:00Z',
    },
  ],
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
};

describe('admin sellers & KYC page', () => {
  it('lists sellers and lets the admin approve one under review', async () => {
    let status: AdminSellerProfile['status'] = 'under_review';
    mockApi({
      'GET /auth/me/': () => json(makeUser('super_admin')),
      'GET /sellers/admin/': () =>
        json({
          count: 1,
          next: null,
          previous: null,
          results: [{ ...sellerUnderReview, status }],
        }),
      'GET /sellers/admin/org-1/': () => json({ ...sellerUnderReview, status }),
      'POST /sellers/admin/org-1/approve/': () => {
        status = 'approved';
        return json({ ...sellerUnderReview, status, reviewed_by_public_id: 'AD0001' });
      },
    });
    renderApp('/admin/sellers-kyc');
    await screen.findAllByText('Phase3 Plastics Pvt Ltd');

    await userEvent.click(screen.getByRole('button', { name: 'Phase3 Plastics Pvt Ltd' }));
    await screen.findByRole('heading', { name: 'Phase3 Plastics Pvt Ltd' });
    await userEvent.click(screen.getByRole('button', { name: 'Approve' }));

    await waitFor(() => expect(screen.getAllByText('Approved').length).toBeGreaterThanOrEqual(1));
  });

  it('requires a reason before rejecting a seller', async () => {
    mockApi({
      'GET /auth/me/': () => json(makeUser('super_admin')),
      'GET /sellers/admin/': () =>
        json({ count: 1, next: null, previous: null, results: [sellerUnderReview] }),
      'GET /sellers/admin/org-1/': () => json(sellerUnderReview),
    });
    renderApp('/admin/sellers-kyc');
    await userEvent.click(await screen.findByRole('button', { name: 'Phase3 Plastics Pvt Ltd' }));
    await screen.findByRole('heading', { name: 'Phase3 Plastics Pvt Ltd' });
    await userEvent.click(screen.getByRole('button', { name: 'Reject' }));
    const confirmButton = screen.getByRole('button', { name: /confirm reject/i });
    expect(confirmButton).toBeDisabled();
  });
});
