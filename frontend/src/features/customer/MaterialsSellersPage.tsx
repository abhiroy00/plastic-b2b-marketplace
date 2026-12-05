import { Loader2, PackageSearch, Send } from 'lucide-react';
import { useState } from 'react';
import {
  useGetListingsQuery,
  useGetMaterialCategoriesQuery,
  useSubmitRequirementMutation,
} from '@/api/api';
import { EmptyState } from '@/components/EmptyState';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input, Label } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import type { ListingBrowseItem } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

/** Booking Mode B (Phase 6): request this specific seller directly instead of
 * going through admin assignment. Reuses the exact same submission mutation
 * as Mode A's "New requirement" form (CLAUDE.md: same services, no
 * duplicated logic) - only the seller_profile field differs. */
function RequestThisSellerAction({ listing }: { listing: ListingBrowseItem }) {
  const [submit, { isLoading, error, isSuccess }] = useSubmitRequirementMutation();
  const [open, setOpen] = useState(false);
  const [quantity, setQuantity] = useState('');

  if (isSuccess) {
    return <Badge variant="secondary">Request sent</Badge>;
  }

  if (!open) {
    return (
      <Button type="button" size="sm" variant="outline" onClick={() => setOpen(true)}>
        <Send /> Request this seller
      </Button>
    );
  }

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    await submit({
      grade: listing.grade,
      quantity_kg: quantity,
      seller_profile: listing.seller_profile_id,
    });
  }

  return (
    <form onSubmit={onSubmit} className="flex flex-wrap items-center gap-2">
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      <Input
        aria-label="Quantity (kg)"
        required
        inputMode="decimal"
        className="w-28"
        placeholder="Qty (kg)"
        value={quantity}
        onChange={(e) => setQuantity(e.target.value)}
      />
      <Button type="submit" size="sm" disabled={isLoading}>
        {isLoading && <Loader2 className="animate-spin" />} Send request
      </Button>
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(false)}>
        Cancel
      </Button>
    </form>
  );
}

/** Customer catalog browse (Phase 4). Only visible to signed-in accounts
 * (D-13); purchasing happens via RFQ/quotation. Booking Mode A (admin-assisted
 * RFQ) is Phase 5; this page additionally offers Booking Mode B - requesting
 * a specific seller directly (Phase 6). Resulting quotations are compared and
 * approved from the Quotations page (Phase 7). */
export default function MaterialsSellersPage() {
  const categories = useGetMaterialCategoriesQuery();
  const [categoryId, setCategoryId] = useState('');
  const [minPrice, setMinPrice] = useState('');
  const [maxPrice, setMaxPrice] = useState('');

  const listings = useGetListingsQuery({
    category: categoryId || undefined,
    min_price: minPrice || undefined,
    max_price: maxPrice || undefined,
  });

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Materials &amp; sellers</h1>
        <p className="text-sm text-muted-foreground">
          Browse verified sellers' listings, or request a specific seller directly.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Filters</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <Label htmlFor="filter-category">Category</Label>
              <select
                id="filter-category"
                className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                value={categoryId}
                onChange={(e) => setCategoryId(e.target.value)}
              >
                <option value="">All categories</option>
                {categories.data?.results.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <Label htmlFor="filter-min">Min price (₹/kg)</Label>
              <Input
                id="filter-min"
                inputMode="decimal"
                value={minPrice}
                onChange={(e) => setMinPrice(e.target.value)}
              />
            </div>
            <div>
              <Label htmlFor="filter-max">Max price (₹/kg)</Label>
              <Input
                id="filter-max"
                inputMode="decimal"
                value={maxPrice}
                onChange={(e) => setMaxPrice(e.target.value)}
              />
            </div>
          </div>
        </CardContent>
      </Card>

      {listings.isLoading && (
        <div className="space-y-3" aria-busy="true">
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-28 w-full" />
        </div>
      )}
      {listings.isError && <Alert variant="destructive">{getErrorMessage(listings.error)}</Alert>}
      {listings.data && listings.data.results.length === 0 && (
        <EmptyState
          icon={PackageSearch}
          title="No listings match"
          description="Try widening your filters, or check back later as sellers list more materials."
        />
      )}
      {listings.data?.results.map((item) => (
        <Card key={item.id}>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>{item.grade_name}</CardTitle>
              <Badge variant="secondary">₹{item.price_per_kg}/kg</Badge>
            </div>
            <CardDescription>
              {item.category_name} · Sold by {item.seller_organization_name}
            </CardDescription>
          </CardHeader>
          <CardContent className="text-sm">
            <p>
              MOQ: {item.moq_kg} kg{item.packaging && ` · ${item.packaging}`}
            </p>
            {item.lead_time_days > 0 && <p>Lead time: {item.lead_time_days} day(s)</p>}
            <p className="text-muted-foreground">Available: {item.quantity_available_kg} kg</p>
            <RequestThisSellerAction listing={item} />
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
