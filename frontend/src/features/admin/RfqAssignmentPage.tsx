import { ClipboardList, Loader2 } from 'lucide-react';
import { useState } from 'react';
import {
  useAssignSellersMutation,
  useCancelAdminRequirementMutation,
  useEscalateRequirementMutation,
  useGetAdminRequirementsQuery,
  useGetEligibleSellersQuery,
} from '@/api/api';
import { EmptyState } from '@/components/EmptyState';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import type { AdminRequirement, RequirementStatus } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

const STATUS_LABELS: Record<RequirementStatus, string> = {
  submitted: 'Submitted',
  assigned: 'Assigned',
  accepted: 'Accepted',
  cancelled: 'Cancelled',
};

function statusBadgeVariant(status: RequirementStatus) {
  if (status === 'accepted') return 'secondary' as const;
  if (status === 'cancelled') return 'outline' as const;
  return 'pending' as const;
}

function AssignSellersPanel({ requirementId }: { requirementId: string }) {
  const eligible = useGetEligibleSellersQuery(requirementId);
  const [assign, { isLoading, error }] = useAssignSellersMutation();
  const [selected, setSelected] = useState<string[]>([]);

  function toggle(id: string) {
    setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  }

  if (eligible.isLoading) return <Skeleton className="h-10 w-full" />;
  if (eligible.isError)
    return <Alert variant="destructive">{getErrorMessage(eligible.error)}</Alert>;
  if (!eligible.data || eligible.data.length === 0) {
    return (
      <p className="text-sm text-muted-foreground">
        No approved sellers currently have an active listing matching this requirement.
      </p>
    );
  }

  return (
    <div className="space-y-2">
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      <p className="text-xs text-muted-foreground">
        Sorted by stock match - a suggestion only, the final choice is yours.
      </p>
      <div className="flex flex-wrap gap-2">
        {eligible.data.map((s) => (
          <Button
            key={s.seller_profile_id}
            type="button"
            size="sm"
            variant={selected.includes(s.seller_profile_id) ? 'default' : 'outline'}
            onClick={() => toggle(s.seller_profile_id)}
          >
            {s.organization_name}
            <Badge variant={s.meets_quantity ? 'secondary' : 'outline'} className="ml-1">
              {s.available_kg} kg{s.meets_quantity ? ' · sufficient' : ''}
            </Badge>
          </Button>
        ))}
      </div>
      <Button
        type="button"
        size="sm"
        disabled={isLoading || selected.length === 0}
        onClick={() =>
          assign({ requirementId, sellerProfileIds: selected }).then(() => setSelected([]))
        }
      >
        {isLoading && <Loader2 className="animate-spin" />} Assign selected seller(s)
      </Button>
    </div>
  );
}

function EscalateAction({ requirementId }: { requirementId: string }) {
  const [escalate, { isLoading, error }] = useEscalateRequirementMutation();
  const [open, setOpen] = useState(false);
  const [note, setNote] = useState('');

  if (!open) {
    return (
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(true)}>
        Escalate
      </Button>
    );
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      <Input
        aria-label="Escalation note"
        className="w-56"
        value={note}
        onChange={(e) => setNote(e.target.value)}
        placeholder="Why this needs attention"
      />
      <Button
        type="button"
        size="sm"
        disabled={isLoading || !note.trim()}
        onClick={() =>
          escalate({ id: requirementId, note: note.trim() }).then(() => setOpen(false))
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

function CancelAction({ requirementId }: { requirementId: string }) {
  const [cancel, { isLoading, error }] = useCancelAdminRequirementMutation();
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState('');

  if (!open) {
    return (
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(true)}>
        Cancel
      </Button>
    );
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      <Input
        aria-label="Reason for cancelling"
        className="w-56"
        value={reason}
        onChange={(e) => setReason(e.target.value)}
        placeholder="Reason"
      />
      <Button
        type="button"
        size="sm"
        disabled={isLoading || !reason.trim()}
        onClick={() => cancel({ id: requirementId, reason: reason.trim() })}
      >
        {isLoading && <Loader2 className="animate-spin" />} Confirm cancel
      </Button>
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(false)}>
        Back
      </Button>
    </div>
  );
}

function RequirementRow({ requirement }: { requirement: AdminRequirement }) {
  const [expanded, setExpanded] = useState(false);
  const canAssign = requirement.status === 'submitted' || requirement.status === 'assigned';
  const canAct = requirement.status !== 'cancelled';

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>{requirement.public_id}</CardTitle>
          <div className="flex items-center gap-2">
            {requirement.booking_mode === 'mode_b' && (
              <Badge variant="outline">Direct request</Badge>
            )}
            {requirement.is_escalated && <Badge variant="outline">Escalated</Badge>}
            <Badge variant={statusBadgeVariant(requirement.status)}>
              {STATUS_LABELS[requirement.status]}
            </Badge>
          </div>
        </div>
        <CardDescription>
          {requirement.organization_name} · {requirement.category_name}
          {requirement.grade_name && ` · ${requirement.grade_name}`} · {requirement.quantity_kg} kg
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {requirement.notes && <p className="text-sm">{requirement.notes}</p>}
        {requirement.escalation_note && (
          <Alert variant="info">Escalation note: {requirement.escalation_note}</Alert>
        )}
        {canAct && (
          <div className="flex flex-wrap items-center gap-2">
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => setExpanded((v) => !v)}
            >
              {expanded ? 'Hide' : 'Assign sellers'}
            </Button>
            {!requirement.is_escalated && <EscalateAction requirementId={requirement.id} />}
            <CancelAction requirementId={requirement.id} />
          </div>
        )}
        {expanded && canAssign && <AssignSellersPanel requirementId={requirement.id} />}
        {expanded && !canAssign && (
          <p className="text-sm text-muted-foreground">
            This requirement is already accepted by a seller and can no longer be reassigned.
          </p>
        )}
      </CardContent>
    </Card>
  );
}

/** Super Admin RFQ review and seller assignment: admin-assisted assignment
 * (Phase 5, Booking Mode A), and monitoring of customer-selected-seller
 * requests (Phase 6, Booking Mode B) - admin may still escalate/cancel/reassign. */
export default function RfqAssignmentPage() {
  const [statusFilter, setStatusFilter] = useState('');
  const requirements = useGetAdminRequirementsQuery(
    statusFilter ? { status: statusFilter } : undefined,
  );

  const filters: { value: string; label: string }[] = [
    { value: '', label: 'All' },
    { value: 'submitted', label: 'Submitted' },
    { value: 'assigned', label: 'Assigned' },
    { value: 'accepted', label: 'Accepted' },
    { value: 'cancelled', label: 'Cancelled' },
  ];

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold">RFQs &amp; assignment</h1>
        <p className="text-sm text-muted-foreground">
          Review customer requirements and assign eligible sellers.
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

      {requirements.isLoading && (
        <div className="space-y-3" aria-busy="true">
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-28 w-full" />
        </div>
      )}
      {requirements.isError && (
        <Alert variant="destructive">{getErrorMessage(requirements.error)}</Alert>
      )}
      {requirements.data && requirements.data.results.length === 0 && (
        <EmptyState
          icon={ClipboardList}
          title="No requirements"
          description="Customer requirements will appear here once submitted."
        />
      )}
      {requirements.data?.results.map((requirement) => (
        <RequirementRow key={requirement.id} requirement={requirement} />
      ))}
    </div>
  );
}
