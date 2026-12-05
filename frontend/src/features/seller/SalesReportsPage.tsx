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
import { useGetSellerKpisQuery } from '@/api/api';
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

/** Seller's own sales report (Phase 13, FR-ADM-01, seller-scoped). Revenue
 * is a dev-stage approximation - the seller's own paid, non-cancelled orders
 * only, never another seller's. */
export default function SalesReportsPage() {
  const kpis = useGetSellerKpisQuery();

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">Sales reports</h1>
          <p className="text-sm text-muted-foreground">
            KPIs from your own confirmed orders. Not a reconciled accounting figure.
          </p>
        </div>
        <Button asChild variant="outline" size="sm">
          <a href={`${API_BASE}/analytics/seller/reports/orders/export/`}>
            <Download className="size-4" /> Export orders CSV
          </a>
        </Button>
      </div>

      {kpis.isLoading && (
        <div className="grid grid-cols-2 gap-4" aria-busy="true">
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-24 w-full" />
        </div>
      )}
      {kpis.isError && <Alert variant="destructive">{getErrorMessage(kpis.error)}</Alert>}
      {kpis.data && (
        <>
          <div className="grid grid-cols-2 gap-4">
            <StatTile label="Total orders" value={String(kpis.data.total_orders)} />
            <StatTile label="Revenue (approx.)" value={`₹${kpis.data.total_revenue}`} />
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
                <div className="h-56 w-full">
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
              <div className="h-56 w-full">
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
