import { AlertTriangle, ClipboardList, IndianRupee, ShoppingCart, Store } from 'lucide-react';
import { Link } from 'react-router-dom';
import {
  useGetAdminComplaintsQuery,
  useGetAdminKpisQuery,
  useGetAdminListingsQuery,
  useGetAdminQuotationsQuery,
  useGetAdminRequirementsQuery,
  useGetAdminSellersQuery,
  useGetAuditLogQuery,
} from '@/api/api';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { humanize, quantity, rupees, rupeesCompact, timeAgo } from '@/lib/format';
import type { OrderStatus } from '@/types/api';
import { KpiTile, PageTitle, Panel, PanelState } from './widgets';

const PIPELINE: OrderStatus[] = [
  'confirmed',
  'payment_pending',
  'processing',
  'dispatched',
  'in_transit',
  'delivered',
  'completed',
];

export default function AdminOverview() {
  const kpis = useGetAdminKpisQuery();
  const unassigned = useGetAdminRequirementsQuery({ status: 'submitted' });
  const assigned = useGetAdminRequirementsQuery({ status: 'assigned' });
  const quotes = useGetAdminQuotationsQuery({ status: 'submitted' });
  const kyc = useGetAdminSellersQuery({ status: 'under_review' });
  const listings = useGetAdminListingsQuery({ status: 'pending_approval' });
  const complaints = useGetAdminComplaintsQuery({ status: 'open' });
  const audit = useGetAuditLogQuery();

  const modeA = (unassigned.data?.results ?? []).filter((r) => r.booking_mode === 'mode_a');
  const modeB = (assigned.data?.results ?? []).filter((r) => r.booking_mode === 'mode_b');
  const maxPipeline = Math.max(1, ...PIPELINE.map((s) => kpis.data?.orders_by_status[s] ?? 0));

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageTitle
        title="Marketplace overview"
        subtitle="Central control of requests, quotations, orders and sellers."
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <KpiTile
          icon={IndianRupee}
          label="Revenue (paid orders)"
          value={rupeesCompact(kpis.data?.total_revenue)}
          hint="Dev-stage figure, not reconciled"
          loading={kpis.isLoading}
        />
        <KpiTile
          icon={ShoppingCart}
          label="Total orders"
          value={kpis.data?.total_orders ?? '—'}
          loading={kpis.isLoading}
        />
        <KpiTile
          icon={Store}
          label="Active sellers"
          value={kpis.data?.active_sellers_count ?? '—'}
          hint={kyc.data ? `${kyc.data.count} KYC pending` : undefined}
          loading={kpis.isLoading}
          tone="success"
        />
        <KpiTile
          icon={ClipboardList}
          label="Pending RFQs"
          value={kpis.data?.pending_rfqs_count ?? '—'}
          loading={kpis.isLoading}
          tone="cta"
        />
        <KpiTile
          icon={AlertTriangle}
          label="Open complaints"
          value={complaints.data?.count ?? '—'}
          loading={complaints.isLoading}
          tone="warning"
        />
      </div>

      <div className="grid gap-6 xl:grid-cols-2">
        <Panel
          title="Mode A · Needs assignment"
          description="Customer requirements waiting for sellers"
          action={{ label: 'Assignment queue', to: '/admin/rfqs-assignment' }}
        >
          <PanelState
            loading={unassigned.isLoading}
            error={unassigned.isError}
            empty={modeA.length === 0}
            emptyText="Nothing waiting for assignment."
            onRetry={unassigned.refetch}
          >
            <ul className="divide-y">
              {modeA.slice(0, 5).map((r) => (
                <li key={r.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                  <div className="min-w-0">
                    <p className="font-medium">
                      {r.public_id} · {r.organization_name}
                      {r.is_escalated && (
                        <Badge variant="danger" className="ml-2">
                          Escalated
                        </Badge>
                      )}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {r.grade_name || r.category_name} · {quantity(r.quantity_kg)} ·{' '}
                      {r.delivery_city || '—'} · {timeAgo(r.created_at)}
                    </p>
                  </div>
                  <Button asChild size="sm">
                    <Link to="/admin/rfqs-assignment">Assign sellers</Link>
                  </Button>
                </li>
              ))}
            </ul>
          </PanelState>
        </Panel>

        <Panel
          title="Quotes to review"
          description="Approve before the buyer sees them"
          action={{ label: 'Review all', to: '/admin/quotations' }}
        >
          <PanelState
            loading={quotes.isLoading}
            error={quotes.isError}
            empty={(quotes.data?.results.length ?? 0) === 0}
            emptyText="No quotations waiting for review."
            onRetry={quotes.refetch}
          >
            <ul className="divide-y">
              {quotes.data?.results.slice(0, 5).map((q) => (
                <li key={q.id} className="flex items-center justify-between gap-3 py-3">
                  <div className="min-w-0">
                    <p className="font-medium">
                      {q.public_id} · {q.seller_organization_name}
                    </p>
                    <p className="truncate text-xs text-muted-foreground">
                      {rupees(q.price_per_kg)}/kg · {quantity(q.quantity_kg)} for{' '}
                      {q.customer_organization_name} ({q.requirement_public_id})
                    </p>
                  </div>
                  <Button asChild size="sm" variant="outline">
                    <Link to="/admin/quotations">Review & share</Link>
                  </Button>
                </li>
              ))}
            </ul>
          </PanelState>
        </Panel>

        <Panel
          title="Mode B · Monitoring"
          description="Buyer-selected sellers, waiting for the seller"
          action={{ label: 'Open RFQs', to: '/admin/rfqs-assignment' }}
        >
          <PanelState
            loading={assigned.isLoading}
            error={assigned.isError}
            empty={modeB.length === 0}
            emptyText="No direct requests in progress."
            onRetry={assigned.refetch}
          >
            <ul className="divide-y">
              {modeB.slice(0, 5).map((r) => (
                <li key={r.id} className="py-3">
                  <p className="font-medium">
                    {r.public_id} · {r.organization_name}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    {r.grade_name || r.category_name} · {quantity(r.quantity_kg)} ·{' '}
                    {timeAgo(r.created_at)}
                  </p>
                </li>
              ))}
            </ul>
          </PanelState>
        </Panel>

        <Panel title="Order pipeline" action={{ label: 'Orders', to: '/admin/orders' }}>
          <PanelState
            loading={kpis.isLoading}
            error={kpis.isError}
            empty={false}
            emptyText=""
            onRetry={kpis.refetch}
          >
            <ul className="space-y-2.5">
              {PIPELINE.map((s) => {
                const n = kpis.data?.orders_by_status[s] ?? 0;
                return (
                  <li
                    key={s}
                    className="grid grid-cols-[9rem_1fr_2.5rem] items-center gap-3 text-sm"
                  >
                    <span className="text-muted-foreground">{humanize(s)}</span>
                    <span className="h-2.5 overflow-hidden rounded-full bg-muted">
                      <span
                        className="block h-full rounded-full bg-primary"
                        style={{ width: `${(n / maxPipeline) * 100}%` }}
                      />
                    </span>
                    <span className="text-right font-semibold">{n}</span>
                  </li>
                );
              })}
            </ul>
          </PanelState>
        </Panel>
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.4fr_1fr]">
        <Panel
          title="Seller KYC & listing approvals"
          action={{ label: 'Sellers & KYC', to: '/admin/sellers-kyc' }}
        >
          <PanelState
            loading={kyc.isLoading || listings.isLoading}
            error={kyc.isError || listings.isError}
            empty={(kyc.data?.count ?? 0) + (listings.data?.count ?? 0) === 0}
            emptyText="No approvals pending."
            onRetry={() => {
              void kyc.refetch();
              void listings.refetch();
            }}
          >
            <ul className="divide-y">
              {kyc.data?.results.slice(0, 4).map((s) => (
                <li
                  key={s.organization_id}
                  className="flex items-center justify-between gap-3 py-3"
                >
                  <div className="min-w-0">
                    <p className="font-medium">
                      <Badge variant="info" className="mr-2">
                        KYC
                      </Badge>
                      {s.organization_name}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {s.documents.length} document{s.documents.length === 1 ? '' : 's'} ·{' '}
                      {s.submitted_at ? timeAgo(s.submitted_at) : 'not submitted'}
                    </p>
                  </div>
                  <Button asChild size="sm" variant="outline">
                    <Link to="/admin/sellers-kyc">Review</Link>
                  </Button>
                </li>
              ))}
              {listings.data?.results.slice(0, 4).map((l) => (
                <li key={l.id} className="flex items-center justify-between gap-3 py-3">
                  <div className="min-w-0">
                    <p className="font-medium">
                      <Badge variant="warning" className="mr-2">
                        Listing
                      </Badge>
                      {l.grade_name}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {l.organization_name} · {rupees(l.price_per_kg)}/kg · {timeAgo(l.created_at)}
                    </p>
                  </div>
                  <Button asChild size="sm" variant="outline">
                    <Link to="/admin/catalog">Moderate</Link>
                  </Button>
                </li>
              ))}
            </ul>
          </PanelState>
        </Panel>

        <Panel title="Audit log" action={{ label: 'View all', to: '/admin/audit-logs' }}>
          <PanelState
            loading={audit.isLoading}
            error={audit.isError}
            empty={(audit.data?.results.length ?? 0) === 0}
            emptyText="No audited actions yet."
            onRetry={audit.refetch}
          >
            <ul className="space-y-3">
              {audit.data?.results.slice(0, 6).map((e) => (
                <li key={e.id} className="text-sm">
                  <p className="font-medium">{humanize(e.action.replace(/\./g, ' '))}</p>
                  <p className="text-xs text-muted-foreground">
                    {e.actor_public_id || 'System'} · {humanize(e.target_type)} ·{' '}
                    {timeAgo(e.created_at)}
                  </p>
                </li>
              ))}
            </ul>
          </PanelState>
        </Panel>
      </div>
    </div>
  );
}
