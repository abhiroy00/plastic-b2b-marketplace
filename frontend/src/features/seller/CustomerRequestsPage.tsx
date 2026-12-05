import { ClipboardList, Loader2 } from 'lucide-react';
import { useState } from 'react';
import {
  useAcceptAssignmentMutation,
  useGetMyAssignmentsQuery,
  useRejectAssignmentMutation,
} from '@/api/api';
import { EmptyState } from '@/components/EmptyState';
import { MessageThread } from '@/components/MessageThread';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import type { AssignmentStatus, SellerAssignment } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

const STATUS_LABELS: Record<AssignmentStatus, string> = {
  pending: 'Awaiting your response',
  accepted: 'Accepted',
  rejected: 'Rejected',
};

function statusBadgeVariant(status: AssignmentStatus) {
  if (status === 'accepted') return 'secondary' as const;
  if (status === 'rejected') return 'outline' as const;
  return 'pending' as const;
}

function RejectAction({ assignmentId }: { assignmentId: string }) {
  const [reject, { isLoading, error }] = useRejectAssignmentMutation();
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
        placeholder="e.g. Out of stock"
      />
      <Button
        type="button"
        size="sm"
        disabled={isLoading || !reason.trim()}
        onClick={() => reject({ id: assignmentId, reason: reason.trim() })}
      >
        {isLoading && <Loader2 className="animate-spin" />} Confirm reject
      </Button>
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(false)}>
        Back
      </Button>
    </div>
  );
}

function AssignmentCard({ assignment }: { assignment: SellerAssignment }) {
  const [accept, { isLoading: accepting }] = useAcceptAssignmentMutation();
  const requirement = assignment.requirement;

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>{requirement.public_id}</CardTitle>
          <Badge variant={statusBadgeVariant(assignment.status)}>
            {STATUS_LABELS[assignment.status]}
          </Badge>
        </div>
        <CardDescription>
          From customer {requirement.customer_public_id} · {requirement.category_name}
          {requirement.grade_name && ` · ${requirement.grade_name}`} · {requirement.quantity_kg} kg
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-2">
        {requirement.notes && <p className="text-sm">{requirement.notes}</p>}
        {(requirement.delivery_city || requirement.delivery_state) && (
          <p className="text-sm text-muted-foreground">
            Delivery:{' '}
            {[requirement.delivery_city, requirement.delivery_state].filter(Boolean).join(', ')}
          </p>
        )}
        {assignment.status === 'rejected' && assignment.rejection_reason && (
          <p className="text-sm text-muted-foreground">
            Your reason: {assignment.rejection_reason}
          </p>
        )}
        {assignment.status === 'pending' && (
          <div className="flex flex-wrap items-center gap-2">
            <Button
              type="button"
              size="sm"
              disabled={accepting}
              onClick={() => accept(assignment.id)}
            >
              {accepting && <Loader2 className="animate-spin" />} Accept
            </Button>
            <RejectAction assignmentId={assignment.id} />
          </div>
        )}
        <MessageThread role="seller" assignmentId={assignment.id} />
      </CardContent>
    </Card>
  );
}

/** Seller's assigned customer requests (Phase 5, Booking Mode A). Only the
 * customer's public ID is ever shown here, never their business name or
 * contact details (D-05) - full identity is withheld until an order is
 * confirmed. Once accepted, quote from the Quotations page (Phase 7). */
export default function CustomerRequestsPage() {
  const assignments = useGetMyAssignmentsQuery();

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Customer requests</h1>
        <p className="text-sm text-muted-foreground">
          Requirements assigned to you by the Super Admin. Accept one, then quote it from the
          Quotations page.
        </p>
      </div>

      {assignments.isLoading && (
        <div className="space-y-3" aria-busy="true">
          <Skeleton className="h-32 w-full" />
          <Skeleton className="h-32 w-full" />
        </div>
      )}
      {assignments.isError && (
        <Alert variant="destructive">{getErrorMessage(assignments.error)}</Alert>
      )}
      {assignments.data && assignments.data.results.length === 0 && (
        <EmptyState
          icon={ClipboardList}
          title="No requests yet"
          description="Requirements the Super Admin assigns to you will appear here."
        />
      )}
      {assignments.data?.results.map((assignment) => (
        <AssignmentCard key={assignment.id} assignment={assignment} />
      ))}
    </div>
  );
}
