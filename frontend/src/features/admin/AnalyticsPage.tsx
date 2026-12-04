import { Download } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useGetAdminKpisQuery } from '@/api/api';
import { API_BASE } from '@/api/baseQuery';
import { Alert } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { getErrorMessage } from '@/utils/errors';

const CHART_COLOR = '#12295a';

const STATUS_LABELS: Record<string, string> = {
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

function StatTile({ label, value }: { label: string; value: string }) {
  return (
    <Card>
      <CardContent className="space-y-1 p-5">
        <p className="text-sm text-muted-foreground">{label}</p>
        <p className="text-2xl font-semibold">{value}</p>
      </CardContent>
    </Card>
  );
}

/** Super Admin KPI dashboard (Phase 13, FR-ADM-01). Revenue is a dev-stage
 * approximation - paid, non-cancelled orders only, not a reconciled
 * accounting figure (same honesty standard as D-02's GST placeholder). */
export default function AnalyticsPage() {
  const kpis = useGetAdminKpisQuery();

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">Analytics</h1>
          <p className="text-sm text-muted-foreground">
            Platform-wide KPIs, derived from existing orders. Not a reconciled accounting figure.
          </p>
        </div>
        <Button asChild variant="outline" size="sm">
          <a href={`${API_BASE}/analytics/admin/reports/orders/export/`}>
            <Download className="size-4" /> Export orders CSV
          </a>
        </Button>
      </div>

      {kpis.isLoading && (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4" aria-busy="true">
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-24 w-full" />
        </div>
      )}
      {kpis.isError && <Alert variant="destructive">{getErrorMessage(kpis.error)}</Alert>}
      {kpis.data && (
        <>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <StatTile label="Total orders" value={String(kpis.data.total_orders)} />
            <StatTile label="Revenue (approx.)" value={`₹${kpis.data.total_revenue}`} />
            <StatTile label="Active sellers" value={String(kpis.data.active_sellers_count)} />
            <StatTile label="Pending RFQs" value={String(kpis.data.pending_rfqs_count)} />
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Revenue trend</CardTitle>
              <CardDescription>Last 6 months, by month payment was confirmed</CardDescription>
            </CardHeader>
            <CardContent>
              {kpis.data.monthly_revenue.length === 0 ? (
                <p className="text-sm text-muted-foreground">No confirmed payments yet.</p>
              ) : (
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={kpis.data.monthly_revenue}>
                      <CartesianGrid
                        strokeDasharray="3 3"
                        stroke="var(--border)"
                        vertical={false}
                      />
                      <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                      <YAxis tick={{ fontSize: 12 }} width={60} />
                      <Tooltip formatter={(value) => `₹${value}`} />
                      <Line
                        type="monotone"
                        dataKey="revenue"
                        stroke={CHART_COLOR}
                        strokeWidth={2}
                        dot={{ r: 3 }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Orders by status</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={Object.entries(kpis.data.orders_by_status).map(([status, count]) => ({
                      status: STATUS_LABELS[status] ?? status,
                      count,
                    }))}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
                    <XAxis
                      dataKey="status"
                      tick={{ fontSize: 11 }}
                      interval={0}
                      angle={-30}
                      textAnchor="end"
                      height={70}
                    />
                    <YAxis tick={{ fontSize: 12 }} width={40} allowDecimals={false} />
                    <Tooltip />
                    <Bar dataKey="count" fill={CHART_COLOR} radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
