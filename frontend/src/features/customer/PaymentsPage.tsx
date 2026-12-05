import { Download, Loader2, Receipt } from 'lucide-react';
import { API_BASE } from '@/api/baseQuery';
import {
  useConfirmPaymentMutation,
  useCreatePaymentOrderMutation,
  useGetMyOrdersQuery,
} from '@/api/api';
import { EmptyState } from '@/components/EmptyState';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import type { CustomerOrder, OrderStatus } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

const STATUS_LABELS: Record<OrderStatus, string> = {
  confirmed: 'Confirmed',
  payment_pending: 'Payment pending',
  payment_failed: 'Payment failed',
  processing: 'Paid',
  dispatched: 'Paid',
  in_transit: 'Paid',
  delivered: 'Paid',
  delivery_failed: 'Paid',
  completed: 'Paid',
  cancelled: 'Cancelled',
};

function statusBadgeVariant(status: OrderStatus) {
  if (status === 'processing') return 'secondary' as const;
  if (status === 'cancelled') return 'outline' as const;
  return 'pending' as const;
}

/** Dev-mode Razorpay checkout (no real credentials configured in this
 * environment): starts the payment order, then immediately confirms it with
 * a locally-generated reference. In production, with real Razorpay keys,
 * this step is replaced by the Razorpay Checkout widget and a real
 * `razorpay_payment_id`/`razorpay_signature` from Razorpay itself. */
function PayNowAction({ order }: { order: CustomerOrder }) {
  const [createOrder, { isLoading: creating, error: createError }] =
    useCreatePaymentOrderMutation();
  const [confirmPayment, { isLoading: confirming, error: confirmError }] =
    useConfirmPaymentMutation();

  const handlePay = async () => {
    const payment = await createOrder(order.id).unwrap();
    await confirmPayment({
      orderId: order.id,
      razorpay_payment_id: `pay_dev_${payment.razorpay_order_id}`,
    });
  };

  return (
    <div className="space-y-2">
      {createError && <Alert variant="destructive">{getErrorMessage(createError)}</Alert>}
      {confirmError && <Alert variant="destructive">{getErrorMessage(confirmError)}</Alert>}
      <Button type="button" size="sm" disabled={creating || confirming} onClick={handlePay}>
        {(creating || confirming) && <Loader2 className="animate-spin" />} Pay now (dev checkout)
      </Button>
    </div>
  );
}

function InvoiceLink({ orderId }: { orderId: string }) {
  return (
    <a
      href={`${API_BASE}/payments/mine/orders/${orderId}/invoice/`}
      className="inline-flex items-center gap-1 text-sm text-secondary hover:underline"
    >
      <Download className="size-4" /> Download invoice
    </a>
  );
}

function PaymentCard({ order }: { order: CustomerOrder }) {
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
      <CardContent className="space-y-3">
        <p className="text-sm">
          {order.quantity_kg} kg @ ₹{order.price_per_kg}/kg · Total ₹{order.total_amount}
        </p>
        {(order.status === 'payment_pending' || order.status === 'payment_failed') && (
          <PayNowAction order={order} />
        )}
        {order.status === 'processing' && <InvoiceLink orderId={order.id} />}
      </CardContent>
    </Card>
  );
}

/** Customer payments and invoices (Phase 9, D-01/D-02/D-03). Paying starts
 * (or resumes) the order's Razorpay payment; once paid, the order moves to
 * Processing and a platform invoice is available to download. Only orders
 * awaiting or past payment are shown here - see Orders for cancellation. */
export default function PaymentsPage() {
  const orders = useGetMyOrdersQuery();
  const relevant = orders.data?.results.filter((o) =>
    ['payment_pending', 'payment_failed', 'processing'].includes(o.status),
  );

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Payments & Invoices</h1>
        <p className="text-sm text-muted-foreground">
          Pay for a confirmed order and download its invoice once paid. The platform collects
          payment on the seller&apos;s behalf (D-03) and issues one invoice per order (D-01).
        </p>
      </div>

      {orders.isLoading && (
        <div className="space-y-3" aria-busy="true">
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-28 w-full" />
        </div>
      )}
      {orders.isError && <Alert variant="destructive">{getErrorMessage(orders.error)}</Alert>}
      {relevant && relevant.length === 0 && (
        <EmptyState
          icon={Receipt}
          title="Nothing to pay"
          description="Orders awaiting payment, or already paid, will appear here."
        />
      )}
      {relevant?.map((order) => (
        <PaymentCard key={order.id} order={order} />
      ))}
    </div>
  );
}
