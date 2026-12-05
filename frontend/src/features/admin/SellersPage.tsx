import type { ColumnDef } from '@tanstack/react-table';
import { Download, Loader2, Store } from 'lucide-react';
import { useState } from 'react';
import {
  useApproveSellerMutation,
  useGetAdminSellerDetailQuery,
  useGetAdminSellersQuery,
  useReinstateSellerMutation,
  useRejectSellerMutation,
  useRequestSellerResubmissionMutation,
  useSuspendSellerMutation,
} from '@/api/api';
import { DataTable } from '@/components/DataTable';
import { EmptyState } from '@/components/EmptyState';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Label } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import type { AdminSellerProfile, KycDocumentType, SellerVerificationStatus } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

const DOCUMENT_LABELS: Record<KycDocumentType, string> = {
  pan: 'PAN card',
  gst_certificate: 'GST registration certificate',
  business_registration: 'Business registration proof',
};

const STATUS_LABELS: Record<SellerVerificationStatus, string> = {
  pending_submission: 'Not submitted',
  under_review: 'Under review',
  approved: 'Approved',
  rejected: 'Rejected',
  resubmission_required: 'Resubmission required',
  suspended: 'Suspended',
};

function statusBadgeVariant(status: SellerVerificationStatus) {
  if (status === 'approved') return 'secondary' as const;
  if (status === 'rejected' || status === 'suspended') return 'outline' as const;
  return 'pending' as const;
}

const columns: ColumnDef<AdminSellerProfile, unknown>[] = [
  { header: 'Organisation', accessorKey: 'organization_name' },
  {
    header: 'Status',
    accessorKey: 'status',
    cell: ({ getValue }) => {
      const status = getValue() as SellerVerificationStatus;
      return <Badge variant={statusBadgeVariant(status)}>{STATUS_LABELS[status]}</Badge>;
    },
  },
  {
    header: 'Submitted',
    accessorKey: 'submitted_at',
    cell: ({ getValue }) => {
      const value = getValue() as string | null;
      return value ? new Date(value).toLocaleDateString('en-IN') : '—';
    },
  },
  { header: 'Reviewed by', accessorKey: 'reviewed_by_public_id' },
];

function ReasonAction({
  label,
  onSubmit,
  isLoading,
}: {
  label: string;
  onSubmit: (reason: string) => void;
  isLoading: boolean;
}) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState('');

  if (!open) {
    return (
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(true)}>
        {label}
      </Button>
    );
  }

  return (
    <div className="flex flex-col gap-2 rounded-md border p-3">
      <Label htmlFor={`reason-${label}`}>Reason (shown to the seller)</Label>
      <textarea
        id={`reason-${label}`}
        className="min-h-20 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
        value={reason}
        onChange={(e) => setReason(e.target.value)}
      />
      <div className="flex gap-2">
        <Button
          type="button"
          size="sm"
          disabled={isLoading || !reason.trim()}
          onClick={() => onSubmit(reason.trim())}
        >
          {isLoading && <Loader2 className="animate-spin" />} Confirm {label.toLowerCase()}
        </Button>
        <Button type="button" variant="outline" size="sm" onClick={() => setOpen(false)}>
          Cancel
        </Button>
      </div>
    </div>
  );
}

function SellerDetail({ organizationId }: { organizationId: string }) {
  const detail = useGetAdminSellerDetailQuery(organizationId);
  const [approve, { isLoading: approving, error: approveError }] = useApproveSellerMutation();
  const [reject, { isLoading: rejecting, error: rejectError }] = useRejectSellerMutation();
  const [requestResubmission, { isLoading: requestingResubmission, error: resubmissionError }] =
    useRequestSellerResubmissionMutation();
  const [suspend, { isLoading: suspending, error: suspendError }] = useSuspendSellerMutation();
  const [reinstate, { isLoading: reinstating, error: reinstateError }] =
    useReinstateSellerMutation();

  if (detail.isLoading) return <Skeleton className="h-64 w-full" />;
  if (detail.isError || !detail.data) {
    return <Alert variant="destructive">{getErrorMessage(detail.error)}</Alert>;
  }

  const seller = detail.data;
  const error = approveError ?? rejectError ?? resubmissionError ?? suspendError ?? reinstateError;

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>{seller.organization_name}</CardTitle>
          <Badge variant={statusBadgeVariant(seller.status)}>{STATUS_LABELS[seller.status]}</Badge>
        </div>
        <CardDescription>
          {seller.reviewed_by_public_id
            ? `Last reviewed by ${seller.reviewed_by_public_id}`
            : 'Not yet reviewed'}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
        {seller.rejection_reason && (
          <Alert variant="info">Note to seller: {seller.rejection_reason}</Alert>
        )}

        <div>
          <p className="mb-2 text-sm font-medium">Documents</p>
          <ul className="space-y-2">
            {seller.documents.map((doc) => (
              <li
                key={doc.id}
                className="flex items-center justify-between rounded-md border px-3 py-2 text-sm"
              >
                <span>{DOCUMENT_LABELS[doc.document_type]}</span>
                <div className="flex items-center gap-2">
                  <Badge variant="outline" className="capitalize">
                    {doc.scan_status.replace('_', ' ')}
                  </Badge>
                  <a
                    href={doc.download_url}
                    className="inline-flex items-center gap-1 text-secondary hover:underline"
                  >
                    <Download className="size-4" /> Download
                  </a>
                </div>
              </li>
            ))}
            {seller.documents.length === 0 && (
              <li className="text-sm text-muted-foreground">No documents uploaded yet.</li>
            )}
          </ul>
        </div>

        <div className="flex flex-wrap gap-2">
          {seller.status === 'under_review' && (
            <>
              <Button
                type="button"
                size="sm"
                disabled={approving}
                onClick={() => approve(organizationId)}
              >
                {approving && <Loader2 className="animate-spin" />} Approve
              </Button>
              <ReasonAction
                label="Reject"
                isLoading={rejecting}
                onSubmit={(reason) => reject({ organizationId, reason })}
              />
              <ReasonAction
                label="Request resubmission"
                isLoading={requestingResubmission}
                onSubmit={(reason) => requestResubmission({ organizationId, reason })}
              />
            </>
          )}
          {seller.status === 'rejected' && (
            <ReasonAction
              label="Request resubmission"
              isLoading={requestingResubmission}
              onSubmit={(reason) => requestResubmission({ organizationId, reason })}
            />
          )}
          {seller.status === 'approved' && (
            <ReasonAction
              label="Suspend"
              isLoading={suspending}
              onSubmit={(reason) => suspend({ organizationId, reason })}
            />
          )}
          {seller.status === 'suspended' && (
            <Button
              type="button"
              size="sm"
              disabled={reinstating}
              onClick={() => reinstate(organizationId)}
            >
              {reinstating && <Loader2 className="animate-spin" />} Reinstate
            </Button>
          )}
        </div>
      </CardContent>
    </Card>
  );
}

/** Super Admin review of seller KYC and verification lifecycle (Phase 3). Manual
 * review only - no third-party verification provider is approved. */
export default function SellersPage() {
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [selected, setSelected] = useState<string | null>(null);
  const sellers = useGetAdminSellersQuery(statusFilter ? { status: statusFilter } : undefined);

  const filters: { value: string; label: string }[] = [
    { value: '', label: 'All' },
    { value: 'under_review', label: 'Under review' },
    { value: 'approved', label: 'Approved' },
    { value: 'rejected', label: 'Rejected' },
    { value: 'resubmission_required', label: 'Resubmission required' },
    { value: 'suspended', label: 'Suspended' },
  ];

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Sellers &amp; KYC</h1>
        <p className="text-sm text-muted-foreground">
          Review seller business verification and manage their account lifecycle.
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {filters.map((f) => (
          <Button
            key={f.value}
            type="button"
            size="sm"
            variant={statusFilter === f.value ? 'default' : 'outline'}
            onClick={() => setStatusFilter(f.value)}
          >
            {f.label}
          </Button>
        ))}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Sellers</CardTitle>
          <CardDescription>{sellers.data?.count ?? 0} seller organisation(s)</CardDescription>
        </CardHeader>
        <CardContent className="px-0 pb-0">
          {sellers.isLoading && (
            <div className="space-y-2 p-5" aria-busy="true">
              <Skeleton className="h-8 w-full" />
              <Skeleton className="h-8 w-full" />
            </div>
          )}
          {sellers.isError && <Alert variant="destructive">{getErrorMessage(sellers.error)}</Alert>}
          {sellers.data && (
            <DataTable
              caption="Sellers pending or completed verification"
              columns={columns}
              data={sellers.data.results}
              empty={
                <EmptyState
                  icon={Store}
                  title="No sellers yet"
                  description="Sellers who register will appear here once they submit KYC documents."
                />
              }
            />
          )}
          {sellers.data && sellers.data.results.length > 0 && !sellers.isLoading && (
            <div className="flex flex-wrap gap-2 border-t p-4">
              {sellers.data.results.map((s) => (
                <Button
                  key={s.organization_id}
                  type="button"
                  size="sm"
                  variant={selected === s.organization_id ? 'default' : 'outline'}
                  onClick={() => setSelected(s.organization_id)}
                >
                  {s.organization_name}
                </Button>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {selected && <SellerDetail organizationId={selected} />}
    </div>
  );
}
