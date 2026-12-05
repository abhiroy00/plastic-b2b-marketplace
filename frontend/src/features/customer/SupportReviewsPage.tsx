import { Loader2, MessageSquareWarning, Star } from 'lucide-react';
import { useState } from 'react';
import {
  useCreateReviewMutation,
  useGetMyComplaintsQuery,
  useGetMyOrdersQuery,
  useGetMyReviewQuery,
  useRaiseMyComplaintMutation,
} from '@/api/api';
import { EmptyState } from '@/components/EmptyState';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import type { Complaint, ComplaintStatus, CustomerOrder } from '@/types/api';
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

function ComplaintCard({ complaint }: { complaint: Complaint }) {
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>{complaint.public_id}</CardTitle>
          <Badge variant={complaintBadgeVariant(complaint.status)}>
            {COMPLAINT_STATUS_LABELS[complaint.status]}
          </Badge>
        </div>
        <CardDescription>Order {complaint.order_public_id}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-1">
        <p className="text-sm">{complaint.description}</p>
        {complaint.resolution_note && (
          <p className="text-sm text-muted-foreground">
            Admin response: {complaint.resolution_note}
          </p>
        )}
      </CardContent>
    </Card>
  );
}

function RaiseComplaintAction({ orderId }: { orderId: string }) {
  const [raise, { isLoading, error }] = useRaiseMyComplaintMutation();
  const [open, setOpen] = useState(false);
  const [description, setDescription] = useState('');

  if (!open) {
    return (
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(true)}>
        <MessageSquareWarning /> Raise a complaint
      </Button>
    );
  }

  async function submit() {
    const result = await raise({ orderId, description: description.trim() });
    if (!('error' in result)) {
      setOpen(false);
      setDescription('');
    }
  }

  return (
    <div className="space-y-2">
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      <textarea
        aria-label="Complaint description"
        className="min-h-20 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
        value={description}
        onChange={(e) => setDescription(e.target.value)}
        placeholder="Describe the issue…"
      />
      <div className="flex gap-2">
        <Button
          type="button"
          size="sm"
          disabled={isLoading || !description.trim()}
          onClick={submit}
        >
          {isLoading && <Loader2 className="animate-spin" />} Submit
        </Button>
        <Button type="button" variant="outline" size="sm" onClick={() => setOpen(false)}>
          Cancel
        </Button>
      </div>
    </div>
  );
}

function StarPicker({ value, onChange }: { value: number; onChange: (v: number) => void }) {
  return (
    <div className="flex gap-1" role="radiogroup" aria-label="Rating">
      {[1, 2, 3, 4, 5].map((n) => (
        <button
          key={n}
          type="button"
          role="radio"
          aria-checked={n === value}
          aria-label={`${n} star${n > 1 ? 's' : ''}`}
          onClick={() => onChange(n)}
        >
          <Star className={n <= value ? 'fill-current text-amber-500' : 'text-muted-foreground'} />
        </button>
      ))}
    </div>
  );
}

function ReviewSection({ orderId }: { orderId: string }) {
  const { data: review, isLoading } = useGetMyReviewQuery(orderId);
  const [create, { isLoading: submitting, error }] = useCreateReviewMutation();
  const [rating, setRating] = useState(0);
  const [comment, setComment] = useState('');

  if (isLoading) return <Skeleton className="h-8 w-40" />;

  if (review) {
    return (
      <div className="text-sm">
        <StarPicker value={review.rating} onChange={() => {}} />
        {review.comment && <p className="text-muted-foreground">{review.comment}</p>}
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <p className="text-sm font-medium">Leave a review</p>
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      <StarPicker value={rating} onChange={setRating} />
      <textarea
        aria-label="Review comment"
        className="min-h-16 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
        value={comment}
        onChange={(e) => setComment(e.target.value)}
        placeholder="Optional comment…"
      />
      <Button
        type="button"
        size="sm"
        disabled={submitting || rating === 0}
        onClick={() => create({ orderId, rating, comment: comment.trim() })}
      >
        {submitting && <Loader2 className="animate-spin" />} Submit review
      </Button>
    </div>
  );
}

function EligibleOrderCard({ order }: { order: CustomerOrder }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{order.order_public_id}</CardTitle>
        <CardDescription>
          {order.seller_organization_name} · {order.listing_grade} · {order.quantity_kg} kg
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {order.status === 'completed' && <ReviewSection orderId={order.id} />}
        <RaiseComplaintAction orderId={order.id} />
      </CardContent>
    </Card>
  );
}

/** Phase 12 (D-14): verified order reviews (completed orders only, auto-
 * published) and admin-mediated complaints/disputes (delivered or completed
 * orders only). No automated refund/payout follows a resolution - matches
 * the existing manual-settlement-only scope boundary. */
export default function SupportReviewsPage() {
  const orders = useGetMyOrdersQuery();
  const complaints = useGetMyComplaintsQuery();

  const eligibleOrders =
    orders.data?.results.filter((o) => o.status === 'delivered' || o.status === 'completed') ?? [];

  return (
    <div className="mx-auto max-w-3xl space-y-8">
      <div>
        <h1 className="text-xl font-semibold">Support & reviews</h1>
        <p className="text-sm text-muted-foreground">
          Leave a review once an order is completed, or raise a complaint once it's delivered. Every
          complaint is reviewed and resolved by the Super Admin.
        </p>
      </div>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold text-muted-foreground">My complaints</h2>
        {complaints.isLoading && <Skeleton className="h-24 w-full" />}
        {complaints.isError && (
          <Alert variant="destructive">{getErrorMessage(complaints.error)}</Alert>
        )}
        {complaints.data && complaints.data.results.length === 0 && (
          <EmptyState icon={MessageSquareWarning} title="No complaints raised" />
        )}
        {complaints.data?.results.map((c) => (
          <ComplaintCard key={c.id} complaint={c} />
        ))}
      </section>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold text-muted-foreground">
          Delivered and completed orders
        </h2>
        {orders.isLoading && <Skeleton className="h-24 w-full" />}
        {orders.isError && <Alert variant="destructive">{getErrorMessage(orders.error)}</Alert>}
        {orders.data && eligibleOrders.length === 0 && (
          <EmptyState
            icon={Star}
            title="Nothing to review or report yet"
            description="Once an order is delivered, you can raise a complaint; once completed, you can leave a review."
          />
        )}
        {eligibleOrders.map((order) => (
          <EligibleOrderCard key={order.id} order={order} />
        ))}
      </section>
    </div>
  );
}
