import { Truck } from 'lucide-react';
import { useGetSellerOrdersQuery } from '@/api/api';
import { EmptyState } from '@/components/EmptyState';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import type { OrderStatus, SellerOrder } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

const STATUS_LABELS: Record<OrderStatus, string> = {
  confirmed: 'Confirmed',
  payment_pending: 'Payment pending',
  payment_failed: 'Payment failed',
  processing: 'Processing',
  cancelled: 'Cancelled',
};

function statusBadgeVariant(status: OrderStatus) {
  if (status === 'processing') return 'secondary' as const;
  if (status === 'cancelled') return 'outline' as const;
  return 'pending' as const;
}

function OrderCard({ order }: { order: SellerOrder }) {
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
      </CardContent>
    </Card>
  );
}

/** Seller's own orders (Phase 8, FR-ORD-01/02) - read-only this phase; the
 * admin handles cancellation and payment state. D-05: the customer's
 * organisation name is shown, never contact details. */
export default function SellerOrdersPage() {
  const orders = useGetSellerOrdersQuery();

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Orders</h1>
        <p className="text-sm text-muted-foreground">
          Orders confirmed from your approved quotations. Dispatch tracking arrives in a later
          phase.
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
