import { Loader2, ShoppingCart } from 'lucide-react';
import { useState } from 'react';
import {
  useCancelMyOrderMutation,
  useConfirmReceiptMutation,
  useGetMyOrdersQuery,
  useGetMyShipmentsQuery,
} from '@/api/api';
import { EmptyState } from '@/components/EmptyState';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import type { CustomerOrder, OrderStatus } from '@/types/api';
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
  const [cancel, { isLoading, error }] = useCancelMyOrderMutation();
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState('');

  if (!open) {
    return (
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(true)}>
        Cancel order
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
        placeholder="e.g. No longer needed"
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

function ShipmentTracking({ orderId }: { orderId: string }) {
  const shipments = useGetMyShipmentsQuery(orderId);
  const latest = shipments.data?.[0];
  if (!latest) return null;
  return (
    <p className="text-sm text-muted-foreground">
      {latest.carrier_name && `${latest.carrier_name} · `}
      {latest.tracking_reference && `Ref ${latest.tracking_reference}`}
    </p>
  );
}

function ConfirmReceiptAction({ orderId }: { orderId: string }) {
  const [confirmReceipt, { isLoading, error }] = useConfirmReceiptMutation();
  return (
    <div className="space-y-2">
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      <Button type="button" size="sm" disabled={isLoading} onClick={() => confirmReceipt(orderId)}>
        {isLoading && <Loader2 className="animate-spin" />} Confirm receipt
      </Button>
    </div>
  );
}

function OrderCard({ order }: { order: CustomerOrder }) {
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>{order.order_public_id}</CardTitle>
          <Badge variant={statusBadgeVariant(order.status)}>{STATUS_LABELS[order.status]}</Badge>
        </div>
        <CardDescription>
          Seller {order.seller_organization_name} · {order.listing_grade}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-2">
        <p className="text-sm">
          {order.quantity_kg} kg @ ₹{order.price_per_kg}/kg · Total ₹{order.total_amount}
        </p>
        {order.status === 'cancelled' && order.cancelled_reason && (
          <p className="text-sm text-muted-foreground">Reason: {order.cancelled_reason}</p>
        )}
        {TRACKED.includes(order.status) && <ShipmentTracking orderId={order.id} />}
        {order.status === 'delivered' && <ConfirmReceiptAction orderId={order.id} />}
        {CANCELLABLE.includes(order.status) && <CancelAction orderId={order.id} />}
      </CardContent>
    </Card>
  );
}

/** Customer's own orders (Phase 8, FR-ORD-01/02). An order is created
 * automatically when the customer approves a quotation - see Quotations.
 * D-05: the seller's organisation name is shown, never contact details. */
export default function MyOrdersPage() {
  const orders = useGetMyOrdersQuery();

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold">My Orders</h1>
        <p className="text-sm text-muted-foreground">
          Orders confirmed from approved quotations. You may cancel an order before it is
          dispatched.
        </p>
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
          title="No orders yet"
          description="Approving a quotation will confirm an order here."
        />
      )}
      {orders.data?.results.map((order) => (
        <OrderCard key={order.id} order={order} />
      ))}
    </div>
  );
}
