import { BadgeCheck, FileText, ShieldCheck, Star, Users } from 'lucide-react';
import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  useGetStoreGradeOffersQuery,
  useGetStoreGradeQuery,
  useGetStoreGradeRatingSummaryQuery,
  useGetStoreGradeReviewsQuery,
} from '@/api/api';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { longDate, quantity, rating, rupees } from '@/lib/format';
import { materialImage, NATURAL_IMAGES } from '@/lib/materialImages';
import { cn } from '@/lib/utils';
import { NotFoundPage } from '@/routes/StatusPages';
import type { OfferOrdering, PublicGrade } from '@/types/api';
import { QueryError, RatingPill, SellerAvatar, StockBadge } from './parts';

export default function GradeDetailPage() {
  const { id = '' } = useParams();
  const grade = useGetStoreGradeQuery(id);

  if (grade.isLoading) {
    return (
      <div className="container-page grid gap-8 py-8 lg:grid-cols-2" aria-busy="true">
        <Skeleton className="aspect-[4/3] rounded-2xl" />
        <Skeleton className="h-96 rounded-2xl" />
      </div>
    );
  }
  if (grade.isError) {
    const status = 'status' in grade.error ? grade.error.status : null;
    if (status === 404) return <NotFoundPage />;
    return (
      <div className="container-page py-10">
        <QueryError what="this grade" onRetry={grade.refetch} />
      </div>
    );
  }
  if (!grade.data) return null;
  const g = grade.data;

  return (
    <div className="container-page space-y-10 py-6">
      <nav aria-label="Breadcrumb" className="text-xs text-muted-foreground">
        <ol className="flex flex-wrap items-center gap-1.5">
          <li>
            <Link to="/" className="hover:text-primary">
              Home
            </Link>
          </li>
          <li aria-hidden="true">›</li>
          <li>
            <Link to={`/materials/${g.category_slug}`} className="hover:text-primary">
              {g.category_name}
            </Link>
          </li>
          <li aria-hidden="true">›</li>
          <li aria-current="page">{g.name}</li>
        </ol>
      </nav>
      <Overview grade={g} />
      <Offers grade={g} />
      <Ratings grade={g} />
    </div>
  );
}

function Gallery({ grade }: { grade: PublicGrade }) {
  const main = materialImage(grade.name, grade.id);
  const images = [main, ...NATURAL_IMAGES.filter((i) => i !== main).slice(0, 3)];
  const [active, setActive] = useState(0);
  return (
    <div>
      <div className="relative aspect-[4/3] overflow-hidden rounded-2xl border bg-muted">
        <img
          src={images[active]}
          alt={`${grade.name} granules`}
          className="size-full object-cover"
        />
        {grade.seller_count > 0 && (
          <span className="absolute top-3 left-3">
            <StockBadge status={grade.in_stock ? 'in_stock' : 'out_of_stock'} />
          </span>
        )}
      </div>
      <div className="mt-3 grid grid-cols-4 gap-2">
        {images.map((src, i) => (
          <button
            key={src}
            type="button"
            onClick={() => setActive(i)}
            aria-label={`Show photo ${i + 1}`}
            aria-pressed={active === i}
            className={cn(
              'aspect-square overflow-hidden rounded-lg border-2',
              active === i ? 'border-primary' : 'border-transparent',
            )}
          >
            <img src={src} alt="" className="size-full object-cover" />
          </button>
        ))}
      </div>
      <p className="mt-2 text-xs text-muted-foreground">
        Illustrative photos. Actual material as per the seller's TDS.
      </p>
    </div>
  );
}

function Overview({ grade: g }: { grade: PublicGrade }) {
  const listed = g.seller_count > 0;
  return (
    <section className="grid gap-8 lg:grid-cols-[1fr_1.1fr]">
      <Gallery grade={g} />
      <div>
        <div className="flex flex-wrap gap-2">
          <Badge variant="info">{g.category_name}</Badge>
          {listed && (
            <Badge variant="success">
              {g.in_stock ? 'In stock' : 'Out of stock'} with {g.seller_count} seller
              {g.seller_count === 1 ? '' : 's'}
            </Badge>
          )}
          {g.code && <Badge variant="neutral">Code {g.code}</Badge>}
        </div>
        <h1 className="mt-3 text-3xl font-bold">{g.name}</h1>
        <p className="mt-2">
          <RatingPill
            value={g.avg_rating}
            suffix={`average across sellers · ${g.completed_orders} verified order${g.completed_orders === 1 ? '' : 's'}`}
          />
        </p>

        <div className="mt-5 rounded-xl border bg-accent/50 p-4">
          <p className="text-xs font-medium text-muted-foreground">Indicative price range</p>
          {listed ? (
            <p className="mt-1">
              <span className="text-3xl font-extrabold">
                {rupees(g.min_price)}
                {g.max_price !== g.min_price && ` – ${rupees(g.max_price)}`}
              </span>
              <span className="text-sm text-muted-foreground"> / kg + GST</span>
            </p>
          ) : (
            <p className="mt-1 text-lg font-semibold">No sellers listed yet - post a requirement</p>
          )}
          {g.min_moq_kg && (
            <p className="mt-1 text-sm text-muted-foreground">MOQ from {quantity(g.min_moq_kg)}</p>
          )}
        </div>

        {g.description && <p className="mt-4 text-sm text-muted-foreground">{g.description}</p>}

        {g.specifications.length > 0 && (
          <dl className="mt-5 grid grid-cols-2 gap-3">
            {g.specifications.map((s) => (
              <div key={s.attribute_id} className="rounded-lg border bg-card p-3">
                <dt className="text-xs text-muted-foreground">{s.name}</dt>
                <dd className="font-semibold">
                  {s.value_number ? Number(s.value_number) : s.value_text}
                  {s.unit && <span className="font-normal text-muted-foreground"> {s.unit}</span>}
                </dd>
              </div>
            ))}
          </dl>
        )}

        <div className="mt-4 flex flex-wrap gap-2 text-xs">
          {(['TDS', 'SDS'] as const).map((doc) => {
            const has = doc === 'TDS' ? g.has_tds : g.has_sds;
            return (
              <span
                key={doc}
                className={cn(
                  'inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1.5',
                  has ? 'bg-card' : 'text-muted-foreground',
                )}
              >
                <FileText className="size-3.5" aria-hidden="true" />
                {doc} {has ? 'available - shared with your quotation' : 'not uploaded'}
              </span>
            );
          })}
        </div>

        <div className="mt-6 grid gap-3 sm:grid-cols-2">
          <Button asChild variant="cta" size="lg">
            <Link to={`/post-requirement?grade=${g.id}`}>Get best quote</Link>
          </Button>
          {listed && (
            <Button asChild variant="outline" size="lg">
              <a href="#compare-sellers">
                <Users /> Compare {g.seller_count} seller{g.seller_count === 1 ? '' : 's'}
              </a>
            </Button>
          )}
        </div>
        <p className="mt-3 flex items-start gap-1.5 text-xs text-muted-foreground">
          <ShieldCheck className="mt-0.5 size-3.5 shrink-0 text-success" aria-hidden="true" />
          “Get best quote” lets our admin team assign suitable sellers (Mode A). Or pick a seller
          below and send your request directly (Mode B). Your contact details are never shared.
        </p>
      </div>
    </section>
  );
}

const OFFER_SORTS: { value: OfferOrdering; label: string }[] = [
  { value: 'rating', label: 'Seller rating' },
  { value: 'price', label: 'Price: low to high' },
  { value: 'moq', label: 'Lowest MOQ' },
  { value: 'lead_time', label: 'Fastest dispatch' },
];

function Offers({ grade }: { grade: PublicGrade }) {
  const [ordering, setOrdering] = useState<OfferOrdering>('rating');
  const offers = useGetStoreGradeOffersQuery({ id: grade.id, ordering });
  return (
    <section id="compare-sellers" className="scroll-mt-40">
      <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="eyebrow">Mode B · Choose seller</p>
          <h2 className="text-2xl font-bold">Compare sellers</h2>
          <p className="text-sm text-muted-foreground">
            Sellers are shown by ID only. Send your request to the one you choose.
          </p>
        </div>
        <label className="flex items-center gap-2 text-sm">
          <span className="text-muted-foreground">Sort by</span>
          <select
            value={ordering}
            onChange={(e) => setOrdering(e.target.value as OfferOrdering)}
            className="h-9 rounded-md border border-input bg-card px-2"
          >
            {OFFER_SORTS.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>
        </label>
      </div>
      {offers.isError && <QueryError what="sellers" onRetry={offers.refetch} />}
      {offers.isLoading && <Skeleton className="h-48 rounded-xl" />}
      {offers.data &&
        (offers.data.results.length === 0 ? (
          <div className="rounded-xl border border-dashed bg-card p-8 text-center">
            <p className="font-medium">No verified seller lists this grade yet.</p>
            <p className="mt-1 text-sm text-muted-foreground">
              Post a requirement - our team will source it for you.
            </p>
            <Button asChild variant="cta" className="mt-4">
              <Link to={`/post-requirement?grade=${grade.id}`}>Post requirement</Link>
            </Button>
          </div>
        ) : (
          <div className="overflow-x-auto rounded-xl border bg-card shadow-sm">
            <table className="w-full min-w-[56rem] text-sm">
              <caption className="sr-only">Sellers offering {grade.name}</caption>
              <thead className="bg-muted text-left text-xs text-muted-foreground uppercase">
                <tr>
                  <th className="px-4 py-3 font-medium">Seller</th>
                  <th className="px-4 py-3 font-medium">Rating</th>
                  <th className="px-4 py-3 font-medium">Stock</th>
                  <th className="px-4 py-3 font-medium">MOQ</th>
                  <th className="px-4 py-3 font-medium">Location</th>
                  <th className="px-4 py-3 font-medium">Dispatch</th>
                  <th className="px-4 py-3 font-medium">Indicative price</th>
                  <th className="px-4 py-3">
                    <span className="sr-only">Action</span>
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {offers.data.results.map((o) => (
                  <tr key={o.id} className="hover:bg-muted/40">
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-3">
                        <SellerAvatar id={o.seller_public_id} className="size-9" />
                        <div>
                          <p className="flex items-center gap-1.5 font-semibold">
                            {o.seller_public_id}
                            {o.kyc_verified && (
                              <BadgeCheck
                                className="size-4 text-success"
                                aria-label="KYC verified"
                              />
                            )}
                          </p>
                          <p className="text-xs text-muted-foreground">since {o.seller_since}</p>
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <RatingPill value={o.seller_rating} count={o.seller_review_count} />
                    </td>
                    <td className="px-4 py-3">
                      <StockBadge status={o.stock_status} />
                    </td>
                    <td className="px-4 py-3">{quantity(o.moq_kg)}</td>
                    <td className="px-4 py-3">
                      {[o.seller_city, o.seller_state].filter(Boolean).join(', ') || '—'}
                    </td>
                    <td className="px-4 py-3">
                      {o.lead_time_days === 0
                        ? 'Same day'
                        : `${o.lead_time_days} day${o.lead_time_days === 1 ? '' : 's'}`}
                    </td>
                    <td className="px-4 py-3 font-bold">{rupees(o.price_per_kg)}/kg</td>
                    <td className="px-4 py-3 text-right">
                      <Button
                        asChild
                        size="sm"
                        variant={o.stock_status === 'out_of_stock' ? 'outline' : 'default'}
                      >
                        <Link
                          to={`/post-requirement?grade=${grade.id}&listing=${o.id}`}
                          aria-label={`Send request to ${o.seller_public_id}`}
                        >
                          Send request
                        </Link>
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))}
    </section>
  );
}

function Ratings({ grade }: { grade: PublicGrade }) {
  const summary = useGetStoreGradeRatingSummaryQuery(grade.id);
  const reviews = useGetStoreGradeReviewsQuery({ id: grade.id });
  const total = summary.data?.review_count ?? 0;
  return (
    <section>
      <p className="eyebrow">Only from completed orders</p>
      <h2 className="mb-4 text-2xl font-bold">Verified ratings</h2>
      <div className="grid gap-6 lg:grid-cols-[18rem_1fr]">
        <div className="rounded-xl border bg-card p-5 shadow-sm">
          {summary.isLoading && <Skeleton className="h-40" />}
          {summary.data && (
            <>
              <p className="text-4xl font-extrabold">{rating(summary.data.avg_rating) ?? '—'}</p>
              <p className="text-sm text-muted-foreground">
                from {total} verified review{total === 1 ? '' : 's'}
              </p>
              <ul className="mt-4 space-y-1.5">
                {[5, 4, 3, 2, 1].map((star) => {
                  const n = summary.data?.distribution[String(star)] ?? 0;
                  const pct = total ? Math.round((n / total) * 100) : 0;
                  return (
                    <li key={star} className="flex items-center gap-2 text-xs">
                      <span className="w-6">{star}★</span>
                      <span className="h-2 flex-1 overflow-hidden rounded-full bg-muted">
                        <span
                          className="block h-full rounded-full bg-amber-400"
                          style={{ width: `${pct}%` }}
                        />
                      </span>
                      <span className="w-6 text-right text-muted-foreground">{n}</span>
                    </li>
                  );
                })}
              </ul>
            </>
          )}
        </div>
        <div className="space-y-3">
          {reviews.isError && <QueryError what="reviews" onRetry={reviews.refetch} />}
          {reviews.data?.results.length === 0 && (
            <p className="rounded-xl border border-dashed bg-card p-8 text-center text-sm text-muted-foreground">
              No reviews yet. Reviews can only be written after a completed order.
            </p>
          )}
          {reviews.data?.results.map((r) => (
            <article key={r.id} className="rounded-xl border bg-card p-4 shadow-sm">
              <div className="flex flex-wrap items-center gap-2">
                <span className="flex" aria-label={`${r.rating} out of 5 stars`}>
                  {Array.from({ length: 5 }, (_, i) => (
                    <Star
                      key={i}
                      aria-hidden="true"
                      className={cn(
                        'size-4',
                        i < r.rating ? 'fill-amber-400 text-amber-400' : 'text-muted-foreground/40',
                      )}
                    />
                  ))}
                </span>
                <Badge variant="success">Verified order</Badge>
                <span className="ml-auto text-xs text-muted-foreground">
                  {longDate(r.created_at)}
                </span>
              </div>
              {r.comment && <p className="mt-2 text-sm">{r.comment}</p>}
              <p className="mt-2 text-xs text-muted-foreground">
                {r.customer_public_id} · {r.order_public_id} · seller {r.seller_public_id}
              </p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
