import { ClipboardList, Loader2, Plus } from 'lucide-react';
import { useState } from 'react';
import {
  useCancelMyRequirementMutation,
  useGetMaterialCategoriesQuery,
  useGetMyRequirementsQuery,
  useSubmitRequirementMutation,
} from '@/api/api';
import { EmptyState } from '@/components/EmptyState';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input, Label } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import type { Requirement, RequirementStatus } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

const STATUS_LABELS: Record<RequirementStatus, string> = {
  submitted: 'Submitted',
  assigned: 'Assigned to seller(s)',
  accepted: 'Accepted by a seller',
  cancelled: 'Cancelled',
};

function statusBadgeVariant(status: RequirementStatus) {
  if (status === 'accepted') return 'secondary' as const;
  if (status === 'cancelled') return 'outline' as const;
  return 'pending' as const;
}

function NewRequirementForm() {
  const categories = useGetMaterialCategoriesQuery();
  const [submit, { isLoading, error }] = useSubmitRequirementMutation();
  const [open, setOpen] = useState(false);
  const [categoryId, setCategoryId] = useState('');
  const [quantity, setQuantity] = useState('');
  const [notes, setNotes] = useState('');

  if (!open) {
    return (
      <Button type="button" size="sm" onClick={() => setOpen(true)}>
        <Plus /> New requirement
      </Button>
    );
  }

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const result = await submit({ category: categoryId, quantity_kg: quantity, notes });
    if (!('error' in result)) {
      setOpen(false);
      setCategoryId('');
      setQuantity('');
      setNotes('');
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>New requirement</CardTitle>
        <CardDescription>
          The admin will review and assign suitable sellers. Sellers never see your business name or
          contact details until an order is confirmed.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={onSubmit} className="space-y-3">
          {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
          <div>
            <Label htmlFor="req-category">Material category</Label>
            <select
              id="req-category"
              required
              className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
              value={categoryId}
              onChange={(e) => setCategoryId(e.target.value)}
            >
              <option value="">Select a category…</option>
              {categories.data?.results.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <Label htmlFor="req-quantity">Quantity (kg)</Label>
            <Input
              id="req-quantity"
              required
              inputMode="decimal"
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
            />
          </div>
          <div>
            <Label htmlFor="req-notes">Notes</Label>
            <textarea
              id="req-notes"
              className="min-h-20 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Grade preference, delivery location, timing…"
            />
          </div>
          <div className="flex gap-2">
            <Button type="submit" size="sm" disabled={isLoading}>
              {isLoading && <Loader2 className="animate-spin" />} Submit requirement
            </Button>
            <Button type="button" variant="outline" size="sm" onClick={() => setOpen(false)}>
              Cancel
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}

function CancelRequirementAction({ requirementId }: { requirementId: string }) {
  const [cancel, { isLoading, error }] = useCancelMyRequirementMutation();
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

function RequirementCard({ requirement }: { requirement: Requirement }) {
  const cancellable =
    requirement.status === 'submitted' ||
    requirement.status === 'assigned' ||
    requirement.status === 'accepted';
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>{requirement.public_id}</CardTitle>
          <div className="flex gap-2">
            {requirement.booking_mode === 'mode_b' && (
              <Badge variant="outline">Direct request</Badge>
            )}
            <Badge variant={statusBadgeVariant(requirement.status)}>
              {STATUS_LABELS[requirement.status]}
            </Badge>
          </div>
        </div>
        <CardDescription>
          {requirement.category_name}
          {requirement.grade_name && ` · ${requirement.grade_name}`} · {requirement.quantity_kg} kg
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-2">
        {requirement.notes && <p className="text-sm">{requirement.notes}</p>}
        {requirement.status === 'cancelled' && requirement.cancelled_reason && (
          <Alert variant="info">Cancelled: {requirement.cancelled_reason}</Alert>
        )}
        {cancellable && <CancelRequirementAction requirementId={requirement.id} />}
      </CardContent>
    </Card>
  );
}

/** Customer requirement (RFQ) submission and tracking, both booking modes
 * (Phase 5/6). Once a seller quotes, compare and approve it from the
 * Quotations page (Phase 7). */
export default function MyRfqsPage() {
  const requirements = useGetMyRequirementsQuery();

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">My RFQs</h1>
          <p className="text-sm text-muted-foreground">
            Submit a requirement and track its progress. Once quoted, compare and approve from
            Quotations.
          </p>
        </div>
        <NewRequirementForm />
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
      {requirements.data?.length === 0 && (
        <EmptyState
          icon={ClipboardList}
          title="No requirements yet"
          description="Submit a requirement to get quotations from verified sellers."
        />
      )}
      {requirements.data?.map((requirement) => (
        <RequirementCard key={requirement.id} requirement={requirement} />
      ))}
    </div>
  );
}
