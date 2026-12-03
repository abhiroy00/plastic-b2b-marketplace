import { FileText, Loader2 } from 'lucide-react';
import { useState } from 'react';
import {
  useGetMyAssignmentsQuery,
  useGetMyListingsQuery,
  useGetMyQuotationsQuery,
  useSubmitQuotationMutation,
} from '@/api/api';
import { EmptyState } from '@/components/EmptyState';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input, Label } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import type {
  QuotationStatus,
  SellerAssignment,
  SellerListing,
  SellerQuotation,
} from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

const STATUS_LABELS: Record<QuotationStatus, string> = {
  submitted: 'Submitted - awaiting admin review',
  revision_requested: 'Revision requested',
  shared: 'Shared with customer',
  approved: 'Approved by customer',
  rejected: 'Rejected by customer',
  expired: 'Expired',
};

function statusBadgeVariant(status: QuotationStatus) {
  if (status === 'approved') return 'secondary' as const;
  if (status === 'rejected' || status === 'expired') return 'outline' as const;
  return 'pending' as const;
}

function QuoteForm({
  assignmentId,
  listings,
  initial,
  submitLabel,
}: {
  assignmentId: string;
  listings: SellerListing[];
  initial?: {
    listing: string;
    price_per_kg: string;
    quantity_kg: string;
    delivery_terms: string;
    payment_terms: string;
    notes: string;
  };
  submitLabel: string;
}) {
  const [submit, { isLoading, error }] = useSubmitQuotationMutation();
  const [listing, setListing] = useState(initial?.listing ?? '');
  const [pricePerKg, setPricePerKg] = useState(initial?.price_per_kg ?? '');
  const [quantityKg, setQuantityKg] = useState(initial?.quantity_kg ?? '');
  const [deliveryTerms, setDeliveryTerms] = useState(initial?.delivery_terms ?? '');
  const [paymentTerms, setPaymentTerms] = useState(initial?.payment_terms ?? '');
  const [notes, setNotes] = useState(initial?.notes ?? '');

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    await submit({
      assignmentId,
      data: {
        listing,
        price_per_kg: pricePerKg,
        quantity_kg: quantityKg,
        delivery_terms: deliveryTerms,
        payment_terms: paymentTerms,
        notes,
      },
    });
  }

  return (
    <form onSubmit={onSubmit} className="space-y-3">
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      <div className="grid gap-3 sm:grid-cols-2">
        <div>
          <Label htmlFor={`listing-${assignmentId}`}>Listing to quote from</Label>
          <select
            id={`listing-${assignmentId}`}
            required
            className="h-9 w-full rounded-md border border-input bg-card px-3 text-sm"
            value={listing}
            onChange={(e) => setListing(e.target.value)}
          >
            <option value="" disabled>
              Select a listing
            </option>
            {listings.map((l) => (
              <option key={l.id} value={l.id}>
                {l.grade_name} · ₹{l.price_per_kg}/kg · {l.quantity_available_kg} kg available
              </option>
            ))}
          </select>
        </div>
        <div>
          <Label htmlFor={`price-${assignmentId}`}>Price (₹/kg)</Label>
          <Input
            id={`price-${assignmentId}`}
            required
            inputMode="decimal"
            value={pricePerKg}
            onChange={(e) => setPricePerKg(e.target.value)}
          />
        </div>
        <div>
          <Label htmlFor={`qty-${assignmentId}`}>Quantity (kg)</Label>
          <Input
            id={`qty-${assignmentId}`}
            required
            inputMode="decimal"
            value={quantityKg}
            onChange={(e) => setQuantityKg(e.target.value)}
          />
        </div>
        <div>
          <Label htmlFor={`delivery-${assignmentId}`}>Delivery terms</Label>
          <Input
            id={`delivery-${assignmentId}`}
            value={deliveryTerms}
            onChange={(e) => setDeliveryTerms(e.target.value)}
            placeholder="e.g. Ex-works, 5 days"
          />
        </div>
        <div>
          <Label htmlFor={`payment-${assignmentId}`}>Payment terms</Label>
          <Input
            id={`payment-${assignmentId}`}
            value={paymentTerms}
            onChange={(e) => setPaymentTerms(e.target.value)}
            placeholder="e.g. 50% advance"
          />
        </div>
      </div>
      <div>
        <Label htmlFor={`notes-${assignmentId}`}>Notes</Label>
        <textarea
          id={`notes-${assignmentId}`}
          className="min-h-16 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
        />
      </div>
      <Button type="submit" size="sm" disabled={isLoading}>
        {isLoading && <Loader2 className="animate-spin" />} {submitLabel}
      </Button>
    </form>
  );
}

function AssignmentNeedingQuote({
  assignment,
  listings,
}: {
  assignment: SellerAssignment;
  listings: SellerListing[];
}) {
  const requirement = assignment.requirement;
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>{requirement.public_id}</CardTitle>
          <Badge variant="pending">Quote needed</Badge>
        </div>
        <CardDescription>
          From customer {requirement.customer_public_id} · {requirement.category_name}
          {requirement.grade_name && ` · ${requirement.grade_name}`} · {requirement.quantity_kg} kg
        </CardDescription>
      </CardHeader>
      <CardContent>
        <QuoteForm
          assignmentId={assignment.id}
          listings={listings}
          initial={{
            listing: '',
            price_per_kg: '',
            quantity_kg: requirement.quantity_kg,
            delivery_terms: '',
            payment_terms: '',
            notes: '',
          }}
          submitLabel="Submit quote"
        />
      </CardContent>
    </Card>
  );
}

function QuotationCard({
  quotation,
  listings,
}: {
  quotation: SellerQuotation;
  listings: SellerListing[];
}) {
  const [resubmitting, setResubmitting] = useState(false);
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>
            {quotation.public_id}{' '}
            <span className="text-muted-foreground">v{quotation.version}</span>
          </CardTitle>
          <Badge variant={statusBadgeVariant(quotation.status)}>
            {STATUS_LABELS[quotation.status]}
          </Badge>
        </div>
        <CardDescription>
          {quotation.requirement_public_id} · ₹{quotation.price_per_kg}/kg · {quotation.quantity_kg}{' '}
          kg
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-2">
        {quotation.delivery_terms && (
          <p className="text-sm">Delivery: {quotation.delivery_terms}</p>
        )}
        {quotation.payment_terms && <p className="text-sm">Payment: {quotation.payment_terms}</p>}
        {quotation.status === 'revision_requested' && quotation.revision_note && (
          <Alert variant="info">Admin requested a revision: {quotation.revision_note}</Alert>
        )}
        {quotation.status === 'rejected' && quotation.rejection_reason && (
          <Alert variant="info">Customer's reason: {quotation.rejection_reason}</Alert>
        )}
        {quotation.status === 'revision_requested' && (
          <>
            {!resubmitting ? (
              <Button
                type="button"
                size="sm"
                variant="outline"
                onClick={() => setResubmitting(true)}
              >
                Resubmit quote
              </Button>
            ) : (
              <QuoteForm
                assignmentId={quotation.assignment}
                listings={listings}
                initial={{
                  listing: quotation.listing,
                  price_per_kg: quotation.price_per_kg,
                  quantity_kg: quotation.quantity_kg,
                  delivery_terms: quotation.delivery_terms,
                  payment_terms: quotation.payment_terms,
                  notes: quotation.notes,
                }}
                submitLabel="Resubmit quote"
              />
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
}

/** Seller quoting against accepted assignments (Phase 7, FR-QT-01). A revision
 * request from the admin reuses the same submission mutation - one row per
 * assignment, versioned. */
export default function SellerQuotesPage() {
  const assignments = useGetMyAssignmentsQuery();
  const quotations = useGetMyQuotationsQuery();
  const myListings = useGetMyListingsQuery();

  const listings = (myListings.data?.results ?? []).filter(
    (l) => l.status === 'approved' && l.is_active,
  );
  const quotedAssignmentIds = new Set((quotations.data?.results ?? []).map((q) => q.assignment));
  const needingQuote = (assignments.data?.results ?? []).filter(
    (a) => a.status === 'accepted' && !quotedAssignmentIds.has(a.id),
  );

  const isLoading = assignments.isLoading || quotations.isLoading || myListings.isLoading;
  const isError = assignments.isError || quotations.isError || myListings.isError;

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Quotations</h1>
        <p className="text-sm text-muted-foreground">
          Submit quotes for requirements you have accepted. An order is confirmed automatically once
          the customer approves - see Orders & dispatch.
        </p>
      </div>

      {isLoading && (
        <div className="space-y-3" aria-busy="true">
          <Skeleton className="h-32 w-full" />
          <Skeleton className="h-32 w-full" />
        </div>
      )}
      {isError && <Alert variant="destructive">Could not load your quotations.</Alert>}
      {!isLoading && needingQuote.length === 0 && (quotations.data?.results ?? []).length === 0 && (
        <EmptyState
          icon={FileText}
          title="No quotations yet"
          description="Accept an assigned requirement to quote it here."
        />
      )}
      {needingQuote.map((assignment) => (
        <AssignmentNeedingQuote key={assignment.id} assignment={assignment} listings={listings} />
      ))}
      {quotations.data?.results.map((quotation) => (
        <QuotationCard key={quotation.id} quotation={quotation} listings={listings} />
      ))}
    </div>
  );
}
