import { FileText, Loader2 } from 'lucide-react';
import { useState } from 'react';
import {
  useApproveQuotationMutation,
  useGetCustomerQuotationsQuery,
  useRejectQuotationMutation,
} from '@/api/api';
import { EmptyState } from '@/components/EmptyState';
import { MessageThread } from '@/components/MessageThread';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import type { CustomerQuotation, QuotationStatus } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

const STATUS_LABELS: Record<QuotationStatus, string> = {
  submitted: 'Submitted',
  revision_requested: 'Revision requested',
  shared: 'Awaiting your decision',
  approved: 'Approved',
  rejected: 'Rejected',
  expired: 'Expired',
};

function statusBadgeVariant(status: QuotationStatus) {
  if (status === 'approved') return 'secondary' as const;
  if (status === 'rejected' || status === 'expired') return 'outline' as const;
  return 'pending' as const;
}

function RejectAction({ quotationId }: { quotationId: string }) {
  const [reject, { isLoading, error }] = useRejectQuotationMutation();
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState('');

  if (!open) {
    return (
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(true)}>
        Reject
      </Button>
    );
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      <Input
        aria-label="Reason for rejecting"
        className="w-56"
        value={reason}
        onChange={(e) => setReason(e.target.value)}
        placeholder="e.g. Price too high"
      />
      <Button
        type="button"
        size="sm"
        disabled={isLoading || !reason.trim()}
        onClick={() => reject({ id: quotationId, reason: reason.trim() })}
      >
        {isLoading && <Loader2 className="animate-spin" />} Confirm reject
      </Button>
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(false)}>
        Back
      </Button>
    </div>
  );
}

function QuotationCard({ quotation }: { quotation: CustomerQuotation }) {
  const [approve, { isLoading: approving, error }] = useApproveQuotationMutation();
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>{quotation.public_id}</CardTitle>
          <Badge variant={statusBadgeVariant(quotation.status)}>
            {STATUS_LABELS[quotation.status]}
          </Badge>
        </div>
        <CardDescription>
          {quotation.requirement_public_id} · from seller {quotation.seller_public_id}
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
        {quotation.expires_at && quotation.status === 'shared' && (
          <p className="text-sm text-muted-foreground">
            Valid until {new Date(quotation.expires_at).toLocaleDateString()}
          </p>
        )}
        {quotation.status === 'shared' && (
          <div className="flex flex-wrap items-center gap-2">
            <Button
              type="button"
              size="sm"
              disabled={approving}
              onClick={() => approve(quotation.id)}
            >
              {approving && <Loader2 className="animate-spin" />} Approve
            </Button>
            <RejectAction quotationId={quotation.id} />
          </div>
        )}
        <MessageThread role="customer" assignmentId={quotation.assignment_id} />
      </CardContent>
    </Card>
  );
}

/** Customer quotation compare/approve (Phase 7, FR-QT-03). Only quotations
 * the admin has shared (or later states) are ever visible here; the seller
 * is identified only by public ID (D-06). Approving confirms an order
 * automatically (Phase 8) - see My Orders. */
export default function QuotationsPage() {
  const quotations = useGetCustomerQuotationsQuery();

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Quotations</h1>
        <p className="text-sm text-muted-foreground">
          Compare quotes shared by the admin and approve one. Approving creates an order
          automatically - see My Orders.
        </p>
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
          title="No quotations yet"
          description="Quotations the admin shares for your requirements will appear here."
        />
      )}
      {quotations.data?.results.map((quotation) => (
        <QuotationCard key={quotation.id} quotation={quotation} />
      ))}
    </div>
  );
}
