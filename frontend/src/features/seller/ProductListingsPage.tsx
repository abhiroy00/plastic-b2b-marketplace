import { Loader2, Package, Plus } from 'lucide-react';
import { useState } from 'react';
import {
  useActivateMyListingMutation,
  useAdjustMyListingInventoryMutation,
  useCreateMyListingMutation,
  useDeactivateMyListingMutation,
  useGetMaterialGradesQuery,
  useGetMyListingInventoryQuery,
  useGetMyListingsQuery,
} from '@/api/api';
import { EmptyState } from '@/components/EmptyState';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input, Label } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import type { ListingStatus, SellerListing } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

const STATUS_LABELS: Record<ListingStatus, string> = {
  pending_approval: 'Pending approval',
  approved: 'Approved',
  rejected: 'Rejected',
};

function statusBadgeVariant(status: ListingStatus) {
  if (status === 'approved') return 'secondary' as const;
  if (status === 'rejected') return 'outline' as const;
  return 'pending' as const;
}

function NewListingForm() {
  const grades = useGetMaterialGradesQuery();
  const [create, { isLoading, error }] = useCreateMyListingMutation();
  const [open, setOpen] = useState(false);
  const [gradeId, setGradeId] = useState('');
  const [price, setPrice] = useState('');
  const [moq, setMoq] = useState('');
  const [packaging, setPackaging] = useState('');

  if (!open) {
    return (
      <Button type="button" size="sm" onClick={() => setOpen(true)}>
        <Plus /> New listing
      </Button>
    );
  }

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const result = await create({
      grade: gradeId,
      price_per_kg: price,
      moq_kg: moq,
      packaging,
    });
    if (!('error' in result)) {
      setOpen(false);
      setGradeId('');
      setPrice('');
      setMoq('');
      setPackaging('');
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>New listing</CardTitle>
        <CardDescription>
          New listings need Super Admin approval before they appear to customers.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={onSubmit} className="space-y-3">
          {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
          <div>
            <Label htmlFor="grade">Material grade</Label>
            <select
              id="grade"
              required
              className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
              value={gradeId}
              onChange={(e) => setGradeId(e.target.value)}
            >
              <option value="">Select a grade…</option>
              {grades.data?.results.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.category_name} - {g.name}
                </option>
              ))}
            </select>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <Label htmlFor="price">Price per kg (₹)</Label>
              <Input
                id="price"
                required
                inputMode="decimal"
                value={price}
                onChange={(e) => setPrice(e.target.value)}
              />
            </div>
            <div>
              <Label htmlFor="moq">MOQ (kg)</Label>
              <Input
                id="moq"
                required
                inputMode="decimal"
                value={moq}
                onChange={(e) => setMoq(e.target.value)}
              />
            </div>
          </div>
          <div>
            <Label htmlFor="packaging">Packaging</Label>
            <Input
              id="packaging"
              value={packaging}
              onChange={(e) => setPackaging(e.target.value)}
              placeholder="e.g. 25kg HDPE bags"
            />
          </div>
          <div className="flex gap-2">
            <Button type="submit" size="sm" disabled={isLoading}>
              {isLoading && <Loader2 className="animate-spin" />} Create listing
            </Button>
            <Button type="button" variant="outline" size="sm" onClick={() => setOpen(false)}>
              Cancel
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}

function RestockForm({ listingId }: { listingId: string }) {
  const [adjust, { isLoading, error }] = useAdjustMyListingInventoryMutation();
  const [open, setOpen] = useState(false);
  const [amount, setAmount] = useState('');

  if (!open) {
    return (
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(true)}>
        Restock
      </Button>
    );
  }

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const result = await adjust({
      id: listingId,
      change_kg: amount,
      transaction_type: 'restock',
      note: 'Restock via seller portal',
    });
    if (!('error' in result)) {
      setOpen(false);
      setAmount('');
    }
  }

  return (
    <form onSubmit={onSubmit} className="flex items-center gap-2">
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      <Input
        aria-label="Quantity to add (kg)"
        className="w-28"
        required
        inputMode="decimal"
        value={amount}
        onChange={(e) => setAmount(e.target.value)}
        placeholder="kg"
      />
      <Button type="submit" size="sm" disabled={isLoading}>
        {isLoading && <Loader2 className="animate-spin" />} Add stock
      </Button>
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(false)}>
        Cancel
      </Button>
    </form>
  );
}

function ListingLedger({ listingId }: { listingId: string }) {
  const ledger = useGetMyListingInventoryQuery(listingId);
  if (ledger.isLoading) return <Skeleton className="h-16 w-full" />;
  if (ledger.isError) return <Alert variant="destructive">{getErrorMessage(ledger.error)}</Alert>;
  if (!ledger.data || ledger.data.results.length === 0) {
    return <p className="text-sm text-muted-foreground">No stock movements yet.</p>;
  }
  return (
    <ul className="space-y-1 text-sm">
      {ledger.data.results.map((t) => (
        <li key={t.id} className="flex justify-between border-b py-1 last:border-0">
          <span className="capitalize">{t.transaction_type.replace('_', ' ')}</span>
          <span className={Number(t.change_kg) < 0 ? 'text-destructive' : 'text-secondary'}>
            {Number(t.change_kg) > 0 ? '+' : ''}
            {t.change_kg} kg
          </span>
          <span className="text-muted-foreground">Balance: {t.balance_after_kg} kg</span>
        </li>
      ))}
    </ul>
  );
}

function ListingCard({ listing }: { listing: SellerListing }) {
  const [activate, { isLoading: activating }] = useActivateMyListingMutation();
  const [deactivate, { isLoading: deactivating }] = useDeactivateMyListingMutation();
  const [expanded, setExpanded] = useState(false);

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>{listing.grade_name}</CardTitle>
          <div className="flex items-center gap-2">
            <Badge variant={statusBadgeVariant(listing.status)}>
              {STATUS_LABELS[listing.status]}
            </Badge>
            {listing.status === 'approved' && (
              <Badge variant={listing.is_active ? 'secondary' : 'outline'}>
                {listing.is_active ? 'Active' : 'Paused'}
              </Badge>
            )}
          </div>
        </div>
        <CardDescription>
          ₹{listing.price_per_kg}/kg · MOQ {listing.moq_kg} kg
          {listing.packaging && ` · ${listing.packaging}`}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {listing.status === 'rejected' && listing.rejection_reason && (
          <Alert variant="destructive">{listing.rejection_reason}</Alert>
        )}
        <p className="text-sm">
          Stock available: <strong>{listing.quantity_available_kg} kg</strong>
          {Number(listing.reserved_kg) > 0 && ` (${listing.reserved_kg} kg reserved)`}
        </p>
        <div className="flex flex-wrap items-center gap-2">
          {listing.status === 'approved' && (
            <>
              {listing.is_active ? (
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={deactivating}
                  onClick={() => deactivate(listing.id)}
                >
                  {deactivating && <Loader2 className="animate-spin" />} Pause
                </Button>
              ) : (
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={activating}
                  onClick={() => activate(listing.id)}
                >
                  {activating && <Loader2 className="animate-spin" />} Resume
                </Button>
              )}
              <RestockForm listingId={listing.id} />
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => setExpanded((v) => !v)}
              >
                {expanded ? 'Hide' : 'View'} stock history
              </Button>
            </>
          )}
        </div>
        {expanded && <ListingLedger listingId={listing.id} />}
      </CardContent>
    </Card>
  );
}

/** Seller product listings and stock management (Phase 4). Listings require
 * Super Admin approval before appearing in the customer catalog (D-13). */
export default function ProductListingsPage() {
  const listings = useGetMyListingsQuery();

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">Product listings</h1>
          <p className="text-sm text-muted-foreground">Manage your listings, pricing and stock.</p>
        </div>
        <NewListingForm />
      </div>

      {listings.isLoading && (
        <div className="space-y-3" aria-busy="true">
          <Skeleton className="h-32 w-full" />
          <Skeleton className="h-32 w-full" />
        </div>
      )}
      {listings.isError && <Alert variant="destructive">{getErrorMessage(listings.error)}</Alert>}
      {listings.data && listings.data.results.length === 0 && (
        <EmptyState
          icon={Package}
          title="No listings yet"
          description="Create a listing for one of the catalog's material grades to start selling."
        />
      )}
      {listings.data?.results.map((listing) => (
        <ListingCard key={listing.id} listing={listing} />
      ))}
    </div>
  );
}
