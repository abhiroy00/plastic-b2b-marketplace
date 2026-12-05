import { Loader2, ShoppingCart } from 'lucide-react';
import { useState } from 'react';
import {
  useAdminCompleteOrderMutation,
  useCancelAdminOrderMutation,
  useConfirmOrderPaymentMutation,
  useFailOrderPaymentMutation,
  useGetAdminOrderShipmentsQuery,
  useGetAdminOrdersQuery,
  useRetryOrderPaymentMutation,
} from '@/api/api';
import { EmptyState } from '@/components/EmptyState';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import type { AdminOrder, OrderStatus } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

const STATUS_LABELS: Record<OrderStatus, string> = {
  confirmed: 'Confirmed',
  payment_pending: 'Payment pending',
  payment_failed: 'Payment failed',
  processing: 'Processing',
  dispatched: 'Dispatched',
  in_transit: 'In transit',
  delivered: 'Delivered',
  delivery_failed: 'Delivery failed',
  completed: 'Completed',
  cancelled: 'Cancelled',
};

const CANCELLABLE: OrderStatus[] = ['confirmed', 'payment_pending', 'payment_failed', 'processing'];
const TRACKED: OrderStatus[] = ['dispatched', 'in_transit', 'delivered', 'delivery_failed'];

function statusBadgeVariant(status: OrderStatus) {
  if (status === 'processing' || status === 'completed') return 'secondary' as const;
  if (status === 'cancelled') return 'outline' as const;
  return 'pending' as const;
}

function CancelAction({ orderId }: { orderId: string }) {
  const [cancel, { isLoading, error }] = useCancelAdminOrderMutation();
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
        placeholder="e.g. Fraud check failed"
      />
      <Button
        type="button"
        size="sm"
        disabled={isLoading || !reason.trim()}
        onClick={() => cancel({ id: orderId, reason: reason.trim() })}
      >
        {isLoading && <Loader2 className="animate-spin" />} Confirm cancel
      </Button>
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(false)}>
        Back
      </Button>
    </div>
  );
}

function FailPaymentAction({ orderId }: { orderId: string }) {
  const [failPayment, { isLoading, error }] = useFailOrderPaymentMutation();
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState('');

  if (!open) {
    return (
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(true)}>
        Mark payment failed
      </Button>
    );
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      <Input
        aria-label="Reason payment failed"
        className="w-56"
        value={reason}
        onChange={(e) => setReason(e.target.value)}
        placeholder="e.g. Card declined"
      />
      <Button
        type="button"
        size="sm"
        disabled={isLoading || !reason.trim()}
        onClick={() => failPayment({ id: orderId, reason: reason.trim() })}
      >
        {isLoading && <Loader2 className="animate-spin" />} Confirm
      </Button>
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(false)}>
        Back
      </Button>
    </div>
  );
}

function ShipmentHistory({ orderId }: { orderId: string }) {
  const shipments = useGetAdminOrderShipmentsQuery(orderId);
  const latest = shipments.data?.[0];
  if (!latest) return null;
  return (
    <p className="text-sm text-muted-foreground">
      {latest.carrier_name && `${latest.carrier_name} · `}
      {latest.tracking_reference && `Ref ${latest.tracking_reference}`}
      {latest.failure_reason && ` · Failed: ${latest.failure_reason}`}
    </p>
  );
}

function CompleteOrderAction({ orderId }: { orderId: string }) {
  const [complete, { isLoading, error }] = useAdminCompleteOrderMutation();
  return (
    <div className="space-y-2">
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      <Button type="button" size="sm" disabled={isLoading} onClick={() => complete(orderId)}>
        {isLoading && <Loader2 className="animate-spin" />} Mark completed
      </Button>
    </div>
  );
}

function OrderCard({ order }: { order: AdminOrder }) {
  const [confirmPayment, { isLoading: confirming, error: confirmError }] =
    useConfirmOrderPaymentMutation();
  const [retryPayment, { isLoading: retrying, error: retryError }] = useRetryOrderPaymentMutation();

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>{order.order_public_id}</CardTitle>
          <Badge variant={statusBadgeVariant(order.status)}>{STATUS_LABELS[order.status]}</Badge>
        </div>
        <CardDescription>
          {order.customer_organization_name} ({order.customer_public_id}) ←{' '}
          {order.seller_organization_name} ({order.seller_public_id}) · {order.listing_grade}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-2">
        {confirmError && <Alert variant="destructive">{getErrorMessage(confirmError)}</Alert>}
        {retryError && <Alert variant="destructive">{getErrorMessage(retryError)}</Alert>}
        <p className="text-sm">
          {order.quantity_kg} kg @ ₹{order.price_per_kg}/kg · Total ₹{order.total_amount}
        </p>
        {order.status === 'cancelled' && order.cancelled_reason && (
          <p className="text-sm text-muted-foreground">Reason: {order.cancelled_reason}</p>
        )}
        <div className="flex flex-wrap items-center gap-2">
          {order.status === 'payment_pending' && (
            <>
              <Button
                type="button"
                size="sm"
                disabled={confirming}
                onClick={() => confirmPayment(order.id)}
              >
                {confirming && <Loader2 className="animate-spin" />} Confirm payment
              </Button>
              <FailPaymentAction orderId={order.id} />
            </>
          )}
          {order.status === 'payment_failed' && (
            <Button
              type="button"
              size="sm"
              disabled={retrying}
              onClick={() => retryPayment(order.id)}
            >
              {retrying && <Loader2 className="animate-spin" />} Retry payment
            </Button>
          )}
          {order.status === 'delivered' && <CompleteOrderAction orderId={order.id} />}
          {CANCELLABLE.includes(order.status) && <CancelAction orderId={order.id} />}
        </div>
        {TRACKED.includes(order.status) && <ShipmentHistory orderId={order.id} />}
      </CardContent>
    </Card>
  );
}

/** Super Admin order management (Phase 8, FR-ORD-01/02): cancel an order, and
 * manually confirm/fail/retry payment (D-09 - automated settlement is Phase
 * 9). D-05: both parties' full identity is shown here, internal use only. */
export default function OrdersPage() {
  const [statusFilter, setStatusFilter] = useState('');
  const orders = useGetAdminOrdersQuery(statusFilter ? { status: statusFilter } : undefined);

  const filters: { value: string; label: string }[] = [
    { value: '', label: 'All' },
    { value: 'confirmed', label: 'Confirmed' },
    { value: 'payment_pending', label: 'Payment pending' },
    { value: 'payment_failed', label: 'Payment failed' },
    { value: 'processing', label: 'Processing' },
    { value: 'dispatched', label: 'Dispatched' },
    { value: 'in_transit', label: 'In transit' },
    { value: 'delivered', label: 'Delivered' },
    { value: 'delivery_failed', label: 'Delivery failed' },
    { value: 'completed', label: 'Completed' },
    { value: 'cancelled', label: 'Cancelled' },
  ];

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Orders</h1>
        <p className="text-sm text-muted-foreground">
          Manage orders confirmed from approved quotations: cancellation and manual payment
          confirmation.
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

      {orders.isLoading && (
        <div className="space-y-3" aria-busy="true">
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-28 w-full" />
        </div>
      )}
      {orders.isError && <Alert variant="destructive">{getErrorMessage(orders.error)}</Alert>}
      {orders.data && orders.data.results.length === 0 && (
        <EmptyState
          icon={ShoppingCart}
          title="No orders"
          description="Orders confirmed from approved quotations will appear here."
        />
      )}
      {orders.data?.results.map((order) => (
        <OrderCard key={order.id} order={order} />
      ))}
    </div>
  );
}
