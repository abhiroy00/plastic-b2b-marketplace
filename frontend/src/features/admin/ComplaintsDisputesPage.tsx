import { Loader2, MessageSquareWarning, Star } from 'lucide-react';
import { useState } from 'react';
import {
  useGetAdminComplaintsQuery,
  useGetAdminReviewsQuery,
  useHideReviewMutation,
  useMarkComplaintInReviewMutation,
  useRejectComplaintMutation,
  useResolveComplaintMutation,
  useUnhideReviewMutation,
} from '@/api/api';
import { EmptyState } from '@/components/EmptyState';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import type { AdminComplaint, AdminReview, ComplaintStatus } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

const COMPLAINT_STATUS_LABELS: Record<ComplaintStatus, string> = {
  open: 'Open',
  in_review: 'In review',
  resolved: 'Resolved',
  rejected: 'Rejected',
};

function complaintBadgeVariant(status: ComplaintStatus) {
  if (status === 'resolved') return 'secondary' as const;
  if (status === 'rejected') return 'outline' as const;
  return 'pending' as const;
}

function ResolutionAction({
  complaintId,
  label,
  onSubmit,
  isLoading,
}: {
  complaintId: string;
  label: string;
  onSubmit: (args: { id: string; resolution_note: string }) => void;
  isLoading: boolean;
}) {
  const [open, setOpen] = useState(false);
  const [note, setNote] = useState('');

  if (!open) {
    return (
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(true)}>
        {label}
      </Button>
    );
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      <Input
        aria-label={`${label} note`}
        className="w-56"
        value={note}
        onChange={(e) => setNote(e.target.value)}
        placeholder="Resolution note"
      />
      <Button
        type="button"
        size="sm"
        disabled={isLoading || !note.trim()}
        onClick={() => {
          onSubmit({ id: complaintId, resolution_note: note.trim() });
          setOpen(false);
        }}
      >
        {isLoading && <Loader2 className="animate-spin" />} Confirm
      </Button>
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(false)}>
        Cancel
      </Button>
    </div>
  );
}

function ComplaintRow({ complaint }: { complaint: AdminComplaint }) {
  const [markInReview, { isLoading: marking, error: markError }] =
    useMarkComplaintInReviewMutation();
  const [resolve, { isLoading: resolving, error: resolveError }] = useResolveComplaintMutation();
  const [reject, { isLoading: rejecting, error: rejectError }] = useRejectComplaintMutation();

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>{complaint.public_id}</CardTitle>
          <Badge variant={complaintBadgeVariant(complaint.status)}>
            {COMPLAINT_STATUS_LABELS[complaint.status]}
          </Badge>
        </div>
        <CardDescription>
          Order {complaint.order_public_id} · {complaint.customer_organization_name} ←{' '}
          {complaint.seller_organization_name} · raised by {complaint.raised_by_role}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-2">
        {markError && <Alert variant="destructive">{getErrorMessage(markError)}</Alert>}
        {resolveError && <Alert variant="destructive">{getErrorMessage(resolveError)}</Alert>}
        {rejectError && <Alert variant="destructive">{getErrorMessage(rejectError)}</Alert>}
        <p className="text-sm">{complaint.description}</p>
        {complaint.resolution_note && (
          <p className="text-sm text-muted-foreground">Resolution: {complaint.resolution_note}</p>
        )}
        {complaint.status === 'open' && (
          <Button
            type="button"
            size="sm"
            disabled={marking}
            onClick={() => markInReview(complaint.id)}
          >
            {marking && <Loader2 className="animate-spin" />} Mark in review
          </Button>
        )}
        {(complaint.status === 'open' || complaint.status === 'in_review') && (
          <div className="flex flex-wrap items-center gap-2">
            <ResolutionAction
              complaintId={complaint.id}
              label="Resolve"
              onSubmit={resolve}
              isLoading={resolving}
            />
            <ResolutionAction
              complaintId={complaint.id}
              label="Reject"
              onSubmit={reject}
              isLoading={rejecting}
            />
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function HideReviewAction({ reviewId }: { reviewId: string }) {
  const [hide, { isLoading, error }] = useHideReviewMutation();
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState('');

  if (!open) {
    return (
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(true)}>
        Hide
      </Button>
    );
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      <Input
        aria-label="Reason for hiding"
        className="w-56"
        value={reason}
        onChange={(e) => setReason(e.target.value)}
        placeholder="e.g. Abusive language"
      />
      <Button
        type="button"
        size="sm"
        disabled={isLoading || !reason.trim()}
        onClick={() => hide({ id: reviewId, reason: reason.trim() })}
      >
        {isLoading && <Loader2 className="animate-spin" />} Confirm hide
      </Button>
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(false)}>
        Cancel
      </Button>
    </div>
  );
}

function ReviewRow({ review }: { review: AdminReview }) {
  const [unhide, { isLoading: unhiding }] = useUnhideReviewMutation();
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>
            {review.order_public_id}{' '}
            <span className="text-amber-500">{'★'.repeat(review.rating)}</span>
          </CardTitle>
          {review.is_hidden && <Badge variant="outline">Hidden</Badge>}
        </div>
        <CardDescription>
          {review.customer_organization_name} → {review.seller_organization_name}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-2">
        {review.comment && <p className="text-sm">{review.comment}</p>}
        {review.is_hidden && review.hidden_reason && (
          <p className="text-sm text-muted-foreground">Hidden: {review.hidden_reason}</p>
        )}
        {review.is_hidden ? (
          <Button type="button" size="sm" disabled={unhiding} onClick={() => unhide(review.id)}>
            {unhiding && <Loader2 className="animate-spin" />} Unhide
          </Button>
        ) : (
          <HideReviewAction reviewId={review.id} />
        )}
      </CardContent>
    </Card>
  );
}

/** Super Admin's Phase 12 console (D-14): complaint/dispute resolution and
 * review moderation (hide/unhide an inappropriate review - never deletes
 * it). No automated refund/payout follows a resolution. */
export default function ComplaintsDisputesPage() {
  const complaints = useGetAdminComplaintsQuery();
  const reviews = useGetAdminReviewsQuery();

  return (
    <div className="mx-auto max-w-3xl space-y-8">
      <div>
        <h1 className="text-xl font-semibold">Complaints & disputes</h1>
        <p className="text-sm text-muted-foreground">
          Mediate complaints raised by either party and moderate reviews.
        </p>
      </div>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold text-muted-foreground">Complaints</h2>
        {complaints.isLoading && <Skeleton className="h-24 w-full" />}
        {complaints.isError && (
          <Alert variant="destructive">{getErrorMessage(complaints.error)}</Alert>
        )}
        {complaints.data && complaints.data.results.length === 0 && (
          <EmptyState icon={MessageSquareWarning} title="No complaints" />
        )}
        {complaints.data?.results.map((c) => (
          <ComplaintRow key={c.id} complaint={c} />
        ))}
      </section>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold text-muted-foreground">Reviews</h2>
        {reviews.isLoading && <Skeleton className="h-24 w-full" />}
        {reviews.isError && <Alert variant="destructive">{getErrorMessage(reviews.error)}</Alert>}
        {reviews.data && reviews.data.results.length === 0 && (
          <EmptyState icon={Star} title="No reviews yet" />
        )}
        {reviews.data?.results.map((r) => (
          <ReviewRow key={r.id} review={r} />
        ))}
      </section>
    </div>
  );
}
