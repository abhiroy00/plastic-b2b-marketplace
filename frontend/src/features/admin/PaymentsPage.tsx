import { Loader2, Receipt } from 'lucide-react';
import { useState } from 'react';
import { API_BASE } from '@/api/baseQuery';
import {
  useGetAdminPaymentsQuery,
  useGetAdminPayoutsQuery,
  useGetPlatformSettingsQuery,
  useMarkPayoutPaidMutation,
  useUpdatePlatformSettingsMutation,
} from '@/api/api';
import { EmptyState } from '@/components/EmptyState';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input, Label } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import type { AdminPayment, PlatformSettings, SellerPayout } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

function PaymentRow({ payment }: { payment: AdminPayment }) {
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="text-base">{payment.order_public_id}</CardTitle>
          <Badge variant={payment.status === 'paid' ? 'secondary' : 'pending'}>
            {payment.status}
          </Badge>
        </div>
        <CardDescription>Razorpay order {payment.razorpay_order_id}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-1 text-sm">
        <p>Amount: ₹{payment.amount}</p>
        {payment.status === 'paid' && (
          <>
            <p>
              GST ({payment.gst_percent}%): ₹{payment.gst_amount}
            </p>
            <p>
              Commission ({payment.commission_percent}%): ₹{payment.commission_amount}
            </p>
            <p>Seller net: ₹{payment.seller_net_amount}</p>
            <a
              href={`${API_BASE}/payments/admin/orders/${payment.order_id}/invoice/`}
              className="inline-flex items-center gap-1 text-secondary hover:underline"
            >
              Download invoice
            </a>
          </>
        )}
        {payment.status === 'failed' && payment.failure_reason && (
          <p className="text-muted-foreground">Reason: {payment.failure_reason}</p>
        )}
      </CardContent>
    </Card>
  );
}

function PayoutRow({ payout }: { payout: SellerPayout }) {
  const [markPaid, { isLoading, error }] = useMarkPayoutPaidMutation();
  const [note, setNote] = useState('');

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="text-base">{payout.order_public_id}</CardTitle>
          <Badge variant={payout.status === 'paid' ? 'secondary' : 'pending'}>
            {payout.status}
          </Badge>
        </div>
        <CardDescription>{payout.seller_organization_name}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-2 text-sm">
        <p>Amount due: ₹{payout.amount}</p>
        {payout.note && <p className="text-muted-foreground">Note: {payout.note}</p>}
        {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
        {payout.status === 'pending' && (
          <div className="flex flex-wrap items-center gap-2">
            <Input
              aria-label="Payout note"
              className="w-56"
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="e.g. Paid via NEFT on 3 Dec"
            />
            <Button
              type="button"
              size="sm"
              disabled={isLoading}
              onClick={() => markPaid({ id: payout.id, note })}
            >
              {isLoading && <Loader2 className="animate-spin" />} Mark paid
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function SettingsFields({ initial }: { initial: PlatformSettings }) {
  const [update, { isLoading, error, isSuccess }] = useUpdatePlatformSettingsMutation();
  const [gst, setGst] = useState(initial.gst_percent);
  const [commission, setCommission] = useState(initial.commission_percent);

  return (
    <>
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      {isSuccess && <Alert variant="info">Settings updated.</Alert>}
      <form
        className="flex flex-wrap items-end gap-4"
        onSubmit={(e) => {
          e.preventDefault();
          update({ gst_percent: gst, commission_percent: commission });
        }}
      >
        <div>
          <Label htmlFor="gst_percent">GST %</Label>
          <Input
            id="gst_percent"
            value={gst}
            onChange={(e) => setGst(e.target.value)}
            className="w-32"
          />
        </div>
        <div>
          <Label htmlFor="commission_percent">Commission %</Label>
          <Input
            id="commission_percent"
            value={commission}
            onChange={(e) => setCommission(e.target.value)}
            className="w-32"
          />
        </div>
        <Button type="submit" size="sm" disabled={isLoading}>
          {isLoading && <Loader2 className="animate-spin" />} Save
        </Button>
      </form>
    </>
  );
}

function SettingsForm() {
  const settings = useGetPlatformSettingsQuery();

  return (
    <Card>
      <CardHeader>
        <CardTitle>Platform settings</CardTitle>
        <CardDescription>
          Flat, configurable rates applied to every order (D-02/D-04). The GST rate is a
          development-phase placeholder - no tax advisor has been consulted; it must be revisited
          with real tax advice before this is relied on for filings.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {settings.isLoading && <Skeleton className="h-16 w-full" />}
        {settings.isError && <Alert variant="destructive">{getErrorMessage(settings.error)}</Alert>}
        {settings.data && <SettingsFields initial={settings.data} />}
      </CardContent>
    </Card>
  );
}

/** Super Admin payments, payouts and commission settings (Phase 9).
 * D-01: one platform invoice per order. D-02/D-04: flat configurable GST and
 * commission. D-03: platform collects via Razorpay; seller payouts are
 * tracked here and marked paid manually - no automated settlement. */
export default function PaymentsPage() {
  const payments = useGetAdminPaymentsQuery();
  const payouts = useGetAdminPayoutsQuery();

  return (
    <div className="mx-auto max-w-4xl space-y-8">
      <div>
        <h1 className="text-xl font-semibold">Payments & Commission</h1>
        <p className="text-sm text-muted-foreground">
          Review payments collected on each order, track seller payouts, and configure the
          platform-wide GST and commission rates.
        </p>
      </div>

      <SettingsForm />

      <section className="space-y-3">
        <h2 className="text-lg font-medium">Payments</h2>
        {payments.isLoading && (
          <div className="space-y-3" aria-busy="true">
            <Skeleton className="h-24 w-full" />
          </div>
        )}
        {payments.isError && <Alert variant="destructive">{getErrorMessage(payments.error)}</Alert>}
        {payments.data && payments.data.results.length === 0 && (
          <EmptyState
            icon={Receipt}
            title="No payments yet"
            description="Payments collected on orders will appear here."
          />
        )}
        {payments.data?.results.map((payment) => (
          <PaymentRow key={payment.id} payment={payment} />
        ))}
      </section>

      <section className="space-y-3">
        <h2 className="text-lg font-medium">Seller payouts</h2>
        {payouts.isLoading && (
          <div className="space-y-3" aria-busy="true">
            <Skeleton className="h-24 w-full" />
          </div>
        )}
        {payouts.isError && <Alert variant="destructive">{getErrorMessage(payouts.error)}</Alert>}
        {payouts.data && payouts.data.results.length === 0 && (
          <EmptyState
            icon={Receipt}
            title="No payouts yet"
            description="Seller payouts are queued once a payment is confirmed."
          />
        )}
        {payouts.data?.results.map((payout) => (
          <PayoutRow key={payout.id} payout={payout} />
        ))}
      </section>
    </div>
  );
}
