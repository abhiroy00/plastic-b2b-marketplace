import { FileText, Loader2 } from 'lucide-react';
import { useState } from 'react';
import {
  useGetAdminQuotationsQuery,
  useRequestQuotationRevisionMutation,
  useShareQuotationMutation,
} from '@/api/api';
import { EmptyState } from '@/components/EmptyState';
import { MessageThread } from '@/components/MessageThread';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import type { AdminQuotation, QuotationStatus } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

const STATUS_LABELS: Record<QuotationStatus, string> = {
  submitted: 'Submitted',
  revision_requested: 'Revision requested',
  shared: 'Shared',
  approved: 'Approved',
  rejected: 'Rejected',
  expired: 'Expired',
};

function statusBadgeVariant(status: QuotationStatus) {
  if (status === 'approved') return 'secondary' as const;
  if (status === 'rejected' || status === 'expired') return 'outline' as const;
  return 'pending' as const;
}

function RequestRevisionAction({ quotationId }: { quotationId: string }) {
  const [requestRevision, { isLoading, error }] = useRequestQuotationRevisionMutation();
  const [open, setOpen] = useState(false);
  const [note, setNote] = useState('');

  if (!open) {
    return (
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(true)}>
        Request revision
      </Button>
    );
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      <Input
        aria-label="Revision note"
        className="w-56"
        value={note}
        onChange={(e) => setNote(e.target.value)}
        placeholder="What needs to change"
      />
      <Button
        type="button"
        size="sm"
        disabled={isLoading || !note.trim()}
        onClick={() =>
          requestRevision({ id: quotationId, note: note.trim() }).then(() => setOpen(false))
        }
      >
        {isLoading && <Loader2 className="animate-spin" />} Confirm
      </Button>
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(false)}>
        Cancel
      </Button>
    </div>
  );
}

function QuotationRow({ quotation }: { quotation: AdminQuotation }) {
  const [share, { isLoading: sharing, error }] = useShareQuotationMutation();
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>
            {quotation.public_id}{' '}
            <span className="text-muted-foreground">v{quotation.version}</span>
          </CardTitle>
          <Badge variant={statusBadgeVariant(quotation.status)}>
            {STATUS_LABELS[quotation.status]}
          </Badge>
        </div>
        <CardDescription>
          {quotation.requirement_public_id} · {quotation.customer_organization_name} ←{' '}
          {quotation.seller_organization_name}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-2">
        {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
        <p className="text-sm">
          ₹{quotation.price_per_kg}/kg · {quotation.quantity_kg} kg
        </p>
        {quotation.delivery_terms && (
          <p className="text-sm">Delivery: {quotation.delivery_terms}</p>
        )}
        {quotation.payment_terms && <p className="text-sm">Payment: {quotation.payment_terms}</p>}
        {quotation.notes && <p className="text-sm text-muted-foreground">{quotation.notes}</p>}
        {quotation.status === 'submitted' && (
          <div className="flex flex-wrap items-center gap-2">
            <Button type="button" size="sm" disabled={sharing} onClick={() => share(quotation.id)}>
              {sharing && <Loader2 className="animate-spin" />} Share with customer
            </Button>
            <RequestRevisionAction quotationId={quotation.id} />
          </div>
        )}
        <MessageThread role="admin" assignmentId={quotation.assignment} />
      </CardContent>
    </Card>
  );
}

/** Super Admin quotation review: request a revision, or share an approved
 * quote with the customer (FR-QT-02). Order creation on customer approval
 * happens automatically (Phase 8) - see Orders. */
export default function QuotationReviewPage() {
  const [statusFilter, setStatusFilter] = useState('');
  const quotations = useGetAdminQuotationsQuery(
    statusFilter ? { status: statusFilter } : undefined,
  );

  const filters: { value: string; label: string }[] = [
    { value: '', label: 'All' },
    { value: 'submitted', label: 'Submitted' },
    { value: 'revision_requested', label: 'Revision requested' },
    { value: 'shared', label: 'Shared' },
    { value: 'approved', label: 'Approved' },
    { value: 'rejected', label: 'Rejected' },
    { value: 'expired', label: 'Expired' },
  ];

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Quotations</h1>
        <p className="text-sm text-muted-foreground">
          Review seller quotes and share approved ones with the customer.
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

      {quotations.isLoading && (
        <div className="space-y-3" aria-busy="true">
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-28 w-full" />
        </div>
      )}
      {quotations.isError && (
        <Alert variant="destructive">{getErrorMessage(quotations.error)}</Alert>
      )}
      {quotations.data && quotations.data.results.length === 0 && (
        <EmptyState
          icon={FileText}
          title="No quotations"
          description="Seller quotations will appear here once submitted."
        />
      )}
      {quotations.data?.results.map((quotation) => (
        <QuotationRow key={quotation.id} quotation={quotation} />
      ))}
    </div>
  );
}
