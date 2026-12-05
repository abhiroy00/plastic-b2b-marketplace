import { BadgeCheck, MapPin, Star } from 'lucide-react';
import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { quantity, rating, rupees } from '@/lib/format';
import { materialImage } from '@/lib/materialImages';
import { cn } from '@/lib/utils';
import { keySpecs } from './specs';
import type { PublicGrade, PublicSeller, StockStatus } from '@/types/api';

export function SectionHeading({
  eyebrow,
  title,
  description,
  action,
}: {
  eyebrow?: string;
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div>
        {eyebrow && <p className="eyebrow mb-1">{eyebrow}</p>}
        <h2 className="text-2xl font-bold text-foreground">{title}</h2>
        {description && <p className="mt-1 text-sm text-muted-foreground">{description}</p>}
      </div>
      {action}
    </div>
  );
}

export function RatingPill({
  value,
  count,
  suffix,
  className,
}: {
  value: string | null;
  count?: number;
  suffix?: string;
  className?: string;
}) {
  const r = rating(value);
  if (!r)
    return <span className={cn('text-xs text-muted-foreground', className)}>No ratings yet</span>;
  return (
    <span className={cn('inline-flex items-center gap-1 text-sm', className)}>
      <Star className="size-3.5 fill-amber-400 text-amber-400" aria-hidden="true" />
      <span className="font-semibold">{r}</span>
      {count !== undefined && <span className="text-muted-foreground">({count})</span>}
      {suffix && <span className="text-muted-foreground">{suffix}</span>}
    </span>
  );
}

const STOCK: Record<StockStatus, { label: string; variant: 'success' | 'warning' | 'neutral' }> = {
  in_stock: { label: 'In stock', variant: 'success' },
  limited: { label: 'Limited stock', variant: 'warning' },
  out_of_stock: { label: 'Out of stock', variant: 'neutral' },
};

export function StockBadge({ status, className }: { status: StockStatus; className?: string }) {
  const s = STOCK[status];
  return (
    <Badge variant={s.variant} className={className}>
      {s.label}
    </Badge>
  );
}

export function GradeCard({ grade, compact = false }: { grade: PublicGrade; compact?: boolean }) {
  const listed = grade.seller_count > 0;
  return (
    <article className="group flex flex-col overflow-hidden rounded-xl border bg-card shadow-sm transition hover:-translate-y-0.5 hover:shadow-md">
      <Link
        to={`/grades/${grade.id}`}
        className="relative block aspect-[4/3] overflow-hidden bg-muted"
      >
        <img
          src={materialImage(grade.name, grade.id)}
          alt=""
          loading="lazy"
          className="size-full object-cover transition duration-300 group-hover:scale-105"
        />
        <span className="absolute top-2 left-2">
          {listed ? (
            <StockBadge status={grade.in_stock ? 'in_stock' : 'out_of_stock'} />
          ) : (
            <Badge variant="neutral">No sellers yet</Badge>
          )}
        </span>
      </Link>
      <div className="flex flex-1 flex-col gap-2 p-4">
        <p className="text-xs font-medium text-primary">{grade.category_name}</p>
        <h3 className="line-clamp-2 leading-snug font-semibold">
          <Link to={`/grades/${grade.id}`} className="hover:text-primary">
            {grade.name}
          </Link>
        </h3>
        {!compact && grade.description && (
          <p className="line-clamp-1 text-xs text-muted-foreground">{grade.description}</p>
        )}
        <div className="flex flex-wrap gap-1.5 text-xs">
          {keySpecs(grade).map((s) => (
            <span key={s} className="rounded bg-muted px-1.5 py-0.5 text-muted-foreground">
              {s}
            </span>
          ))}
          {grade.min_moq_kg && (
            <span className="rounded bg-muted px-1.5 py-0.5 text-muted-foreground">
              MOQ {quantity(grade.min_moq_kg)}
            </span>
          )}
        </div>
        <div className="mt-auto pt-1">
          {listed ? (
            <p>
              <span className="text-xl font-bold">{rupees(grade.min_price)}</span>
              <span className="text-xs text-muted-foreground"> /kg onwards</span>
            </p>
          ) : (
            <p className="text-sm text-muted-foreground">Price on request</p>
          )}
          <p className="mt-0.5 flex items-center gap-1 text-xs text-muted-foreground">
            <RatingPill value={grade.avg_rating} className="text-xs" />
            <span>
              · {grade.seller_count} verified seller{grade.seller_count === 1 ? '' : 's'}
            </span>
          </p>
        </div>
        <div className="flex gap-2 pt-1">
          <Button asChild variant="outline" size="sm" className="flex-1">
            <Link to={`/grades/${grade.id}`}>View sellers</Link>
          </Button>
          <Button asChild variant="cta" size="sm" className="flex-1">
            <Link to={`/post-requirement?grade=${grade.id}`}>Get quote</Link>
          </Button>
        </div>
      </div>
    </article>
  );
}

export function GradeGridSkeleton({ count = 8 }: { count?: number }) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4" aria-busy="true" aria-label="Loading">
      {Array.from({ length: count }, (_, i) => (
        <Skeleton key={i} className="h-80 rounded-xl" />
      ))}
    </div>
  );
}

export function SellerAvatar({ id, className }: { id: string; className?: string }) {
  return (
    <span
      className={cn(
        'inline-flex size-10 shrink-0 items-center justify-center rounded-full bg-accent text-xs font-bold text-accent-foreground',
        className,
      )}
      aria-hidden="true"
    >
      {id.slice(0, 2)}
    </span>
  );
}

export function SellerCard({ seller }: { seller: PublicSeller }) {
  const place = [seller.city, seller.state].filter(Boolean).join(', ');
  return (
    <article className="rounded-xl border bg-card p-4 shadow-sm">
      <div className="flex items-center gap-3">
        <SellerAvatar id={seller.seller_public_id} />
        <div className="min-w-0">
          <p className="font-semibold">{seller.seller_public_id}</p>
          {place && (
            <p className="flex items-center gap-1 truncate text-xs text-muted-foreground">
              <MapPin className="size-3" aria-hidden="true" /> {place}
            </p>
          )}
        </div>
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-2 text-sm">
        <Badge variant="success">
          <BadgeCheck className="mr-1 size-3" aria-hidden="true" /> KYC verified
        </Badge>
        <RatingPill
          value={seller.rating}
          suffix={`· ${seller.completed_orders} order${seller.completed_orders === 1 ? '' : 's'}`}
        />
      </div>
      {seller.categories.length > 0 && (
        <p className="mt-2 line-clamp-2 text-xs text-muted-foreground">
          Deals in: {seller.categories.join(', ')}
        </p>
      )}
      <p className="mt-1 text-xs text-muted-foreground">On PolyNexus since {seller.since}</p>
    </article>
  );
}

export function QueryError({ onRetry, what = 'this' }: { onRetry: () => void; what?: string }) {
  return (
    <div role="alert" className="rounded-xl border border-dashed bg-card p-8 text-center">
      <p className="font-medium">We couldn't load {what}.</p>
      <p className="mt-1 text-sm text-muted-foreground">Check your connection and try again.</p>
      <Button variant="outline" size="sm" className="mt-3" onClick={onRetry}>
        Try again
      </Button>
    </div>
  );
}
