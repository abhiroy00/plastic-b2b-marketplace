import { Loader2, MessageSquareWarning, Truck } from 'lucide-react';
import { useState } from 'react';
import {
  useDispatchOrderMutation,
  useGetSellerOrdersQuery,
  useGetSellerReviewsQuery,
  useGetSellerShipmentsQuery,
  useMarkShipmentDeliveredMutation,
  useMarkShipmentDeliveryFailedMutation,
  useMarkShipmentInTransitMutation,
  useRaiseSellerComplaintMutation,
  useRedispatchOrderMutation,
} from '@/api/api';
import { EmptyState } from '@/components/EmptyState';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import type { OrderStatus, SellerOrder } from '@/types/api';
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

function statusBadgeVariant(status: OrderStatus) {
  if (status === 'processing' || status === 'completed') return 'secondary' as const;
  if (status === 'cancelled') return 'outline' as const;
  return 'pending' as const;
}

function DispatchAction({ orderId }: { orderId: string }) {
  const [dispatch, { isLoading, error }] = useDispatchOrderMutation();
  const [carrier, setCarrier] = useState('');
  const [tracking, setTracking] = useState('');

  return (
    <div className="space-y-2">
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      <div className="flex flex-wrap items-center gap-2">
        <Input
          aria-label="Carrier name"
          className="w-40"
          value={carrier}
          onChange={(e) => setCarrier(e.target.value)}
          placeholder="Carrier (optional)"
        />
        <Input
          aria-label="Tracking reference"
          className="w-40"
          value={tracking}
          onChange={(e) => setTracking(e.target.value)}
          placeholder="Tracking ref (optional)"
        />
        <Button
          type="button"
          size="sm"
          disabled={isLoading}
          onClick={() => dispatch({ orderId, carrier_name: carrier, tracking_reference: tracking })}
        >
          {isLoading && <Loader2 className="animate-spin" />} Dispatch
        </Button>
      </div>
    </div>
  );
}

function RedispatchAction({ orderId }: { orderId: string }) {
  const [redispatch, { isLoading, error }] = useRedispatchOrderMutation();
  const [carrier, setCarrier] = useState('');
  const [tracking, setTracking] = useState('');

  return (
    <div className="space-y-2">
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      <div className="flex flex-wrap items-center gap-2">
        <Input
          aria-label="New carrier name"
          className="w-40"
          value={carrier}
          onChange={(e) => setCarrier(e.target.value)}
          placeholder="Carrier (optional)"
        />
        <Input
          aria-label="New tracking reference"
          className="w-40"
          value={tracking}
          onChange={(e) => setTracking(e.target.value)}
          placeholder="Tracking ref (optional)"
        />
        <Button
          type="button"
          size="sm"
          disabled={isLoading}
          onClick={() =>
            redispatch({ orderId, carrier_name: carrier, tracking_reference: tracking })
          }
        >
          {isLoading && <Loader2 className="animate-spin" />} Redispatch
        </Button>
      </div>
    </div>
  );
}

function MarkDeliveryFailedAction({ orderId }: { orderId: string }) {
  const [markFailed, { isLoading, error }] = useMarkShipmentDeliveryFailedMutation();
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState('');

  if (!open) {
    return (
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(true)}>
        Mark delivery failed
      </Button>
    );
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      <Input
        aria-label="Reason delivery failed"
        className="w-56"
        value={reason}
        onChange={(e) => setReason(e.target.value)}
        placeholder="e.g. Address unreachable"
      />
      <Button
        type="button"
        size="sm"
        disabled={isLoading || !reason.trim()}
        onClick={() => markFailed({ orderId, reason: reason.trim() })}
      >
        {isLoading && <Loader2 className="animate-spin" />} Confirm
      </Button>
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(false)}>
        Back
      </Button>
    </div>
  );
}

function RaiseComplaintAction({ orderId }: { orderId: string }) {
  const [raise, { isLoading, error }] = useRaiseSellerComplaintMutation();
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

function OrderReview({ orderPublicId }: { orderPublicId: string }) {
  const reviews = useGetSellerReviewsQuery();
  const review = reviews.data?.results.find((r) => r.order_public_id === orderPublicId);
  if (!review) return null;
  return (
    <p className="text-sm text-muted-foreground">
      Customer rating: {'★'.repeat(review.rating)}
      {review.comment && ` · ${review.comment}`}
    </p>
  );
}

function ShipmentTracking({ orderId }: { orderId: string }) {
  const shipments = useGetSellerShipmentsQuery(orderId);
  const latest = shipments.data?.[0];
  if (!latest) return null;
  return (
    <p className="text-sm text-muted-foreground">
      {latest.carrier_name && `${latest.carrier_name} · `}
      {latest.tracking_reference && `Ref ${latest.tracking_reference}`}
    </p>
  );
}

function OrderCard({ order }: { order: SellerOrder }) {
  const [markInTransit, { isLoading: markingInTransit, error: inTransitError }] =
    useMarkShipmentInTransitMutation();
  const [markDelivered, { isLoading: markingDelivered, error: deliveredError }] =
    useMarkShipmentDeliveredMutation();

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>{order.order_public_id}</CardTitle>
          <Badge variant={statusBadgeVariant(order.status)}>{STATUS_LABELS[order.status]}</Badge>
        </div>
        <CardDescription>
          Customer {order.customer_organization_name} · {order.listing_grade}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-2">
        <p className="text-sm">
          {order.quantity_kg} kg @ ₹{order.price_per_kg}/kg · Total ₹{order.total_amount}
        </p>
        {order.status === 'cancelled' && order.cancelled_reason && (
          <p className="text-sm text-muted-foreground">Reason: {order.cancelled_reason}</p>
        )}
        {['dispatched', 'in_transit', 'delivered', 'delivery_failed'].includes(order.status) && (
          <ShipmentTracking orderId={order.id} />
        )}
        {inTransitError && <Alert variant="destructive">{getErrorMessage(inTransitError)}</Alert>}
        {deliveredError && <Alert variant="destructive">{getErrorMessage(deliveredError)}</Alert>}

        {order.status === 'processing' && <DispatchAction orderId={order.id} />}
        {order.status === 'dispatched' && (
          <div className="flex flex-wrap items-center gap-2">
            <Button
              type="button"
              size="sm"
              disabled={markingInTransit}
              onClick={() => markInTransit({ orderId: order.id })}
            >
              {markingInTransit && <Loader2 className="animate-spin" />} Mark in transit
            </Button>
            <MarkDeliveryFailedAction orderId={order.id} />
          </div>
        )}
        {order.status === 'in_transit' && (
          <div className="flex flex-wrap items-center gap-2">
            <Button
              type="button"
              size="sm"
              disabled={markingDelivered}
              onClick={() => markDelivered({ orderId: order.id })}
            >
              {markingDelivered && <Loader2 className="animate-spin" />} Mark delivered
            </Button>
            <MarkDeliveryFailedAction orderId={order.id} />
          </div>
        )}
        {order.status === 'delivery_failed' && <RedispatchAction orderId={order.id} />}
        {(order.status === 'delivered' || order.status === 'completed') && (
          <>
            <OrderReview orderPublicId={order.order_public_id} />
            <RaiseComplaintAction orderId={order.id} />
          </>
        )}
      </CardContent>
    </Card>
  );
}

/** Seller's own orders (Phase 8 FR-ORD-01/02, Phase 10 FR-LOG-01 dispatch and
 * delivery, Phase 12 D-14 reviews/complaints). The seller fulfils their own
 * orders: dispatch, mark in transit/delivered, mark delivery failed,
 * redispatch, view a received review, and raise a complaint once delivered.
 * Cancellation and payment state stay admin-only. D-05: the customer's
 * organisation name is shown, never contact details or a delivery address -
 * no courier/ERP integration exists, so carrier/tracking fields are free
 * text entered here. */
export default function SellerOrdersPage() {
  const orders = useGetSellerOrdersQuery();

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Orders</h1>
        <p className="text-sm text-muted-foreground">
          Orders confirmed from your approved quotations. Dispatch, track and confirm delivery once
          an order is processing.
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
          icon={Truck}
          title="No orders yet"
          description="Orders confirmed from your quotations will appear here."
        />
      )}
      {orders.data?.results.map((order) => (
        <OrderCard key={order.id} order={order} />
      ))}
    </div>
  );
}
