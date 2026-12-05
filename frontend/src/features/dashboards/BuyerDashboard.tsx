import { CheckCircle2, ClipboardList, FileText, Plus, Search, Truck } from 'lucide-react';
import { Link } from 'react-router-dom';
import {
  useGetCustomerQuotationsQuery,
  useGetMyOrdersQuery,
  useGetMyRequirementsQuery,
} from '@/api/api';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/hooks/useAuth';
import { longDate, quantity, rupees, rupeesExact } from '@/lib/format';
import { cn } from '@/lib/utils';
import type { CustomerOrder, OrderStatus } from '@/types/api';
import { KpiTile, OrderStatusBadge, PageTitle, Panel, PanelState } from './widgets';
import { ACTIVE_ORDER } from './orderStatus';

const TIMELINE: { label: string; reached: OrderStatus[] }[] = [
  {
    label: 'Order confirmed',
    reached: [
      'confirmed',
      'payment_pending',
      'payment_failed',
      'processing',
      'dispatched',
      'in_transit',
      'delivered',
      'delivery_failed',
      'completed',
    ],
  },
  {
    label: 'Paid',
    reached: [
      'processing',
      'dispatched',
      'in_transit',
      'delivered',
      'delivery_failed',
      'completed',
    ],
  },
  {
    label: 'Dispatched',
    reached: ['dispatched', 'in_transit', 'delivered', 'delivery_failed', 'completed'],
  },
  { label: 'In transit', reached: ['in_transit', 'delivered', 'completed'] },
  { label: 'Delivered', reached: ['delivered', 'completed'] },
  { label: 'Completed · rate seller', reached: ['completed'] },
];

export default function BuyerDashboard() {
  const { user } = useAuth();
  const requirements = useGetMyRequirementsQuery();
  const quotations = useGetCustomerQuotationsQuery();
  const orders = useGetMyOrdersQuery();

  const openReqs = (requirements.data ?? []).filter((r) => r.status !== 'cancelled');
  const toReview = (quotations.data?.results ?? []).filter((q) => q.status === 'shared');
  const orderList = orders.data?.results ?? [];
  const active = orderList.filter((o) => ACTIVE_ORDER.includes(o.status));
  const completed = orderList.filter((o) => o.status === 'completed');

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageTitle
        title={`Welcome back${user?.full_name ? `, ${user.full_name}` : ''}`}
        subtitle={`Buyer ${user?.public_id ?? ''} · Here's what's happening with your sourcing.`}
        actions={
          <>
            <Button asChild variant="outline">
              <Link to="/materials">
                <Search /> Browse materials
              </Link>
            </Button>
            <Button asChild variant="cta">
              <Link to="/post-requirement">
                <Plus /> Post requirement
              </Link>
            </Button>
          </>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiTile
          icon={ClipboardList}
          label="Open requirements"
          value={openReqs.length}
          loading={requirements.isLoading}
        />
        <KpiTile
          icon={FileText}
          label="Quotes to review"
          value={toReview.length}
          loading={quotations.isLoading}
          tone="cta"
        />
        <KpiTile
          icon={Truck}
          label="Orders in progress"
          value={active.length}
          loading={orders.isLoading}
          tone="warning"
        />
        <KpiTile
          icon={CheckCircle2}
          label="Completed orders"
          value={completed.length}
          loading={orders.isLoading}
          tone="success"
        />
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.4fr_1fr]">
        <Panel title="Active order" action={{ label: 'All orders', to: '/customer/orders' }}>
          <PanelState
            loading={orders.isLoading}
            error={orders.isError}
            empty={active.length === 0}
            emptyText="No order in progress. Approve a quotation to place one."
            onRetry={orders.refetch}
          >
            {active[0] && <ActiveOrder order={active[0]} />}
          </PanelState>
        </Panel>

        <Panel
          title="Quotations to review"
          description="Reviewed by admin before they reach you"
          action={{ label: 'Compare all', to: '/customer/quotations' }}
        >
          <PanelState
            loading={quotations.isLoading}
            error={quotations.isError}
            empty={toReview.length === 0}
            emptyText="No quotations waiting for you."
            onRetry={quotations.refetch}
          >
            <ul className="divide-y">
              {toReview.slice(0, 4).map((q) => (
                <li key={q.id} className="flex items-center justify-between gap-3 py-3">
                  <div className="min-w-0">
                    <p className="font-medium">
                      {q.seller_public_id} · {rupees(q.price_per_kg)}/kg
                    </p>
                    <p className="truncate text-xs text-muted-foreground">
                      {q.public_id} for {q.requirement_public_id} · {quantity(q.quantity_kg)}
                      {q.expires_at ? ` · expires ${longDate(q.expires_at)}` : ''}
                    </p>
                  </div>
                  <Button asChild size="sm">
                    <Link to="/customer/quotations">Review</Link>
                  </Button>
                </li>
              ))}
            </ul>
          </PanelState>
        </Panel>
      </div>

      <Panel title="Recent orders" action={{ label: 'View all', to: '/customer/orders' }}>
        <PanelState
          loading={orders.isLoading}
          error={orders.isError}
          empty={orderList.length === 0}
          emptyText="No orders yet."
          onRetry={orders.refetch}
        >
          <div className="-mx-5 overflow-x-auto">
            <table className="w-full min-w-[40rem] text-sm">
              <caption className="sr-only">Recent orders</caption>
              <thead className="text-left text-xs text-muted-foreground uppercase">
                <tr>
                  {['Order', 'Product', 'Qty', 'Amount', 'Status', 'Date'].map((h) => (
                    <th key={h} className="px-5 py-2 font-medium">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y">
                {orderList.slice(0, 6).map((o) => (
                  <tr key={o.id}>
                    <td className="px-5 py-3 font-medium text-primary">{o.order_public_id}</td>
                    <td className="px-5 py-3">{o.listing_grade}</td>
                    <td className="px-5 py-3">{quantity(o.quantity_kg)}</td>
                    <td className="px-5 py-3">{rupeesExact(o.total_amount)}</td>
                    <td className="px-5 py-3">
                      <OrderStatusBadge status={o.status} />
                    </td>
                    <td className="px-5 py-3 text-muted-foreground">{longDate(o.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </PanelState>
      </Panel>
    </div>
  );
}

function ActiveOrder({ order }: { order: CustomerOrder }) {
  return (
    <div>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <p className="text-xs text-muted-foreground">{order.order_public_id}</p>
          <p className="font-semibold">
            {order.listing_grade} · {quantity(order.quantity_kg)}
          </p>
          <p className="text-sm text-muted-foreground">
            {rupees(order.price_per_kg)}/kg · Total {rupeesExact(order.total_amount)}
          </p>
        </div>
        <OrderStatusBadge status={order.status} />
      </div>
      <ol className="mt-5 grid grid-cols-3 gap-y-4 sm:grid-cols-6">
        {TIMELINE.map((step, i) => {
          const done = step.reached.includes(order.status);
          return (
            <li key={step.label} className="flex flex-col items-center text-center">
              <span
                className={cn(
                  'flex size-8 items-center justify-center rounded-full text-xs font-bold',
                  done ? 'bg-success text-white' : 'bg-muted text-muted-foreground',
                )}
                aria-hidden="true"
              >
                {done ? '✓' : i + 1}
              </span>
              <span
                className={cn('mt-1.5 text-xs', done ? 'font-medium' : 'text-muted-foreground')}
              >
                {step.label}
                <span className="sr-only">{done ? ' (done)' : ' (pending)'}</span>
              </span>
            </li>
          );
        })}
      </ol>
      {order.status === 'payment_pending' && (
        <Button asChild variant="cta" size="sm" className="mt-5">
          <Link to="/customer/payments-invoices">Pay now</Link>
        </Button>
      )}
    </div>
  );
}
