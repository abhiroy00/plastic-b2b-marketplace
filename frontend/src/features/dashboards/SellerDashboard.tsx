import { ClipboardList, FileText, Plus, Star, Truck } from 'lucide-react';
import { Link } from 'react-router-dom';
import {
  useGetMyAssignmentsQuery,
  useGetMyListingsQuery,
  useGetMyQuotationsQuery,
  useGetSellerOrdersQuery,
  useGetSellerProfileQuery,
  useGetSellerReviewsQuery,
} from '@/api/api';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/hooks/useAuth';
import { humanize, longDate, quantity, rupees, rupeesExact, timeAgo } from '@/lib/format';
import { KpiTile, OrderStatusBadge, PageTitle, Panel, PanelState } from './widgets';

const TO_DISPATCH = new Set(['confirmed', 'processing']);

export default function SellerDashboard() {
  const { user } = useAuth();
  const profile = useGetSellerProfileQuery();
  const assignments = useGetMyAssignmentsQuery();
  const quotations = useGetMyQuotationsQuery();
  const orders = useGetSellerOrdersQuery();
  const listings = useGetMyListingsQuery();
  const reviews = useGetSellerReviewsQuery();

  const pending = (assignments.data?.results ?? []).filter((a) => a.status === 'pending');
  const inReview = (quotations.data?.results ?? []).filter((q) => q.status === 'submitted');
  const orderList = orders.data?.results ?? [];
  const toDispatch = orderList.filter((o) => TO_DISPATCH.has(o.status));
  const reviewList = reviews.data?.results ?? [];
  const avg = reviewList.length
    ? (reviewList.reduce((n, r) => n + r.rating, 0) / reviewList.length).toFixed(1)
    : null;

  const today = new Date().toLocaleDateString('en-IN', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    timeZone: 'Asia/Kolkata',
  });

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageTitle
        title="Seller dashboard"
        subtitle={`${user?.public_id ?? ''} · ${today}`}
        actions={
          <Button asChild>
            <Link to="/seller/product-listings">
              <Plus /> Add product
            </Link>
          </Button>
        }
      />

      {profile.data && profile.data.status !== 'approved' && (
        <Alert>
          Your business verification is <strong>{humanize(profile.data.status)}</strong>. Listings
          go live and requests arrive only after KYC approval.{' '}
          <Link to="/seller/business-verification" className="font-medium text-primary underline">
            Open verification
          </Link>
        </Alert>
      )}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiTile
          icon={ClipboardList}
          label="New requests"
          value={pending.length}
          loading={assignments.isLoading}
          hint="Admin-assigned and direct"
        />
        <KpiTile
          icon={FileText}
          label="Quotes pending admin review"
          value={inReview.length}
          loading={quotations.isLoading}
          tone="warning"
        />
        <KpiTile
          icon={Truck}
          label="Orders to dispatch"
          value={toDispatch.length}
          loading={orders.isLoading}
          tone="cta"
        />
        <KpiTile
          icon={Star}
          label="Seller rating"
          value={avg ? `★ ${avg}` : '—'}
          hint={`${reviewList.length} verified review${reviewList.length === 1 ? '' : 's'}`}
          loading={reviews.isLoading}
          tone="success"
        />
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.4fr_1fr]">
        <Panel
          title="Incoming requests"
          description="Buyers are shown by ID only"
          action={{ label: 'Respond', to: '/seller/customer-requests' }}
        >
          <PanelState
            loading={assignments.isLoading}
            error={assignments.isError}
            empty={pending.length === 0}
            emptyText="No new requests right now."
            onRetry={assignments.refetch}
          >
            <ul className="divide-y">
              {pending.slice(0, 5).map((a) => {
                const r = a.requirement;
                return (
                  <li key={a.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                    <div className="min-w-0">
                      <p className="font-medium">
                        {r.grade_name || r.category_name}{' '}
                        <Badge variant="info" className="ml-1">
                          {r.public_id}
                        </Badge>
                      </p>
                      <p className="text-xs text-muted-foreground">
                        {quantity(r.quantity_kg)} · Deliver to{' '}
                        {[r.delivery_city, r.delivery_state].filter(Boolean).join(', ') || '—'} ·
                        Buyer {r.customer_public_id} · {timeAgo(a.created_at)}
                      </p>
                    </div>
                    <Button asChild size="sm">
                      <Link to="/seller/customer-requests">Accept & quote</Link>
                    </Button>
                  </li>
                );
              })}
            </ul>
          </PanelState>
        </Panel>

        <Panel
          title="My products & stock"
          action={{ label: 'Manage all', to: '/seller/product-listings' }}
        >
          <PanelState
            loading={listings.isLoading}
            error={listings.isError}
            empty={(listings.data?.results.length ?? 0) === 0}
            emptyText="No products listed yet."
            onRetry={listings.refetch}
          >
            <ul className="divide-y">
              {listings.data?.results.slice(0, 5).map((l) => (
                <li key={l.id} className="flex items-center justify-between gap-3 py-3">
                  <div className="min-w-0">
                    <p className="truncate font-medium">{l.grade_name}</p>
                    <p className="text-xs text-muted-foreground">
                      {rupees(l.price_per_kg)}/kg · MOQ {quantity(l.moq_kg)}
                    </p>
                  </div>
                  <div className="text-right">
                    <Badge
                      variant={
                        l.status === 'approved'
                          ? l.is_active
                            ? 'success'
                            : 'neutral'
                          : l.status === 'rejected'
                            ? 'danger'
                            : 'warning'
                      }
                    >
                      {l.status === 'approved'
                        ? l.is_active
                          ? 'Live'
                          : 'Paused'
                        : humanize(l.status)}
                    </Badge>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {quantity(l.quantity_available_kg)} in stock
                    </p>
                  </div>
                </li>
              ))}
            </ul>
          </PanelState>
        </Panel>
      </div>

      <Panel title="Orders & dispatch" action={{ label: 'Update status', to: '/seller/orders' }}>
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
                  {['Order', 'Product', 'Buyer', 'Amount', 'Status', 'Date'].map((h) => (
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
                    <td className="px-5 py-3">
                      {o.listing_grade} · {quantity(o.quantity_kg)}
                    </td>
                    <td className="px-5 py-3">{o.customer_organization_name}</td>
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
