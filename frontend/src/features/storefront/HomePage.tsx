import { ArrowRight, BadgeCheck, CheckCircle2, EyeOff, Layers, Truck } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  useGetStoreCategoriesQuery,
  useGetStoreGradesQuery,
  useGetStoreTopSellersQuery,
} from '@/api/api';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { BRAND } from '@/brand';
import { rupees } from '@/lib/format';
import { HERO_IMAGE, materialImage } from '@/lib/materialImages';
import { cn } from '@/lib/utils';
import { GradeCard, GradeGridSkeleton, QueryError, SectionHeading, SellerCard } from './parts';

const STEPS: [string, string][] = [
  ['Requirement / order request', 'Grade, quantity, location'],
  ['Seller assignment / selection', 'Admin assigns or you choose'],
  ['Accept / reject & quotation', 'Seller responds with a quote'],
  ['Admin review / your approval', 'Compare and approve'],
  ['Order confirm / payment', 'Razorpay payment status'],
  ['Dispatch & delivery', 'Tracking reference + milestones'],
  ['Verified rating & review', 'Only after completion'],
];

export default function HomePage() {
  return (
    <>
      <Hero />
      <div className="container-page space-y-16 py-12">
        <Categories />
        <PopularGrades />
        <BookingModes />
        <HowItWorks />
        <TopSellers />
        <SellerCta />
      </div>
    </>
  );
}

function Hero() {
  const categories = useGetStoreCategoriesQuery();
  const cats = categories.data?.results ?? [];
  const grades = cats.reduce((n, c) => n + c.grade_count, 0);
  return (
    <section className="relative overflow-hidden bg-navy text-white">
      <img
        src={HERO_IMAGE}
        alt=""
        className="absolute inset-0 size-full object-cover opacity-35"
        aria-hidden="true"
      />
      <div className="absolute inset-0 bg-linear-to-r from-navy via-navy/85 to-navy/20" />
      <div className="container-page relative grid gap-10 py-16 md:py-24 lg:grid-cols-[1.3fr_1fr]">
        <div className="max-w-2xl">
          <p className="mb-4 inline-flex items-center gap-1.5 rounded-full bg-white/10 px-3 py-1 text-xs font-medium">
            <BadgeCheck className="size-3.5 text-teal-300" aria-hidden="true" /> KYC-verified
            sellers only
          </p>
          <h1 className="text-4xl leading-tight font-extrabold md:text-5xl">
            Buy plastic raw material <br className="hidden md:block" />
            <span className="text-sky-300">directly from verified sellers</span>
          </h1>
          <p className="mt-4 max-w-xl text-white/80">
            PP, PE, PVC, PET, ABS and engineering grades. Post your requirement and get matched
            quotations - or compare sellers and choose yourself.
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Button asChild variant="cta" size="lg">
              <Link to="/post-requirement">
                Post your requirement <ArrowRight />
              </Link>
            </Button>
            <Button
              asChild
              size="lg"
              variant="outline"
              className="border-white/40 bg-white/10 text-white hover:bg-white/20"
            >
              <Link to="/materials">Browse materials</Link>
            </Button>
          </div>
          <ul className="mt-8 flex flex-wrap gap-x-6 gap-y-2 text-sm text-white/85">
            <li className="flex items-center gap-1.5">
              <EyeOff className="size-4 text-teal-300" aria-hidden="true" /> Contact details stay
              private
            </li>
            <li className="flex items-center gap-1.5">
              <Layers className="size-4 text-teal-300" aria-hidden="true" /> Multiple quotes, one
              request
            </li>
            <li className="flex items-center gap-1.5">
              <Truck className="size-4 text-teal-300" aria-hidden="true" /> Track till delivery
            </li>
          </ul>
        </div>
        <div className="hidden items-center lg:flex">
          <div className="w-full rounded-2xl bg-white/95 p-6 text-foreground shadow-2xl">
            <p className="eyebrow">Live on {BRAND.name}</p>
            {categories.isLoading ? (
              <Skeleton className="mt-4 h-28" />
            ) : (
              <dl className="mt-4 grid grid-cols-2 gap-4">
                <Stat label="Material categories" value={cats.length} />
                <Stat label="Grades in catalogue" value={grades} />
              </dl>
            )}
            <p className="mt-5 border-t pt-4 text-sm text-muted-foreground">
              Every request gets an RFQ ID, every order an ORD ID - and the admin team monitors each
              one until it is delivered and rated.
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-xl bg-accent p-4">
      <dd className="text-3xl font-extrabold text-primary">{value}</dd>
      <dt className="text-xs text-muted-foreground">{label}</dt>
    </div>
  );
}

function Categories() {
  const categories = useGetStoreCategoriesQuery();
  return (
    <section>
      <SectionHeading
        eyebrow="Categories"
        title="Shop by material"
        action={
          <Link to="/materials" className="text-sm font-medium text-primary hover:underline">
            View all materials →
          </Link>
        }
      />
      {categories.isError && <QueryError what="categories" onRetry={categories.refetch} />}
      {categories.isLoading && (
        <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
          {Array.from({ length: 8 }, (_, i) => (
            <Skeleton key={i} className="h-40 rounded-xl" />
          ))}
        </div>
      )}
      {categories.data && (
        <ul className="grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-5">
          {categories.data.results.map((c) => (
            <li key={c.id}>
              <Link
                to={`/materials/${c.slug}`}
                className="group block overflow-hidden rounded-xl border bg-card shadow-sm transition hover:shadow-md"
              >
                <div className="aspect-[16/10] overflow-hidden bg-muted">
                  <img
                    src={materialImage(c.name, c.id)}
                    alt=""
                    loading="lazy"
                    className="size-full object-cover transition duration-300 group-hover:scale-105"
                  />
                </div>
                <div className="p-3">
                  <p className="font-semibold group-hover:text-primary">{c.name}</p>
                  <p className="text-xs text-muted-foreground">
                    {c.grade_count} grade{c.grade_count === 1 ? '' : 's'}
                    {c.min_price ? ` · from ${rupees(c.min_price)}/kg` : ''}
                  </p>
                </div>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function PopularGrades() {
  const categories = useGetStoreCategoriesQuery();
  const [tab, setTab] = useState('');
  const tabs = [...(categories.data?.results ?? [])]
    .filter((c) => c.seller_count > 0)
    .sort((a, b) => b.seller_count - a.seller_count)
    .slice(0, 4);
  const grades = useGetStoreGradesQuery({
    listed: true,
    ordering: 'sellers',
    page_size: 8,
    category: tab || undefined,
  });
  return (
    <section>
      <SectionHeading
        eyebrow="Most sellers"
        title="Popular grades"
        action={
          <div role="tablist" aria-label="Filter popular grades" className="flex flex-wrap gap-1.5">
            {[{ slug: '', name: 'All' }, ...tabs].map((t) => (
              <button
                key={t.slug}
                role="tab"
                type="button"
                aria-selected={tab === t.slug}
                onClick={() => setTab(t.slug)}
                className={cn(
                  'rounded-full border px-3 py-1 text-sm font-medium',
                  tab === t.slug
                    ? 'border-primary bg-primary text-primary-foreground'
                    : 'bg-card hover:bg-muted',
                )}
              >
                {t.name}
              </button>
            ))}
          </div>
        }
      />
      {grades.isError && <QueryError what="grades" onRetry={grades.refetch} />}
      {grades.isFetching && !grades.data && <GradeGridSkeleton />}
      {grades.data &&
        (grades.data.results.length === 0 ? (
          <p className="rounded-xl border border-dashed bg-card p-8 text-center text-sm text-muted-foreground">
            No grades with active sellers yet.
          </p>
        ) : (
          <div
            className={cn(
              'grid gap-4 sm:grid-cols-2 lg:grid-cols-4',
              grades.isFetching && 'opacity-60',
            )}
          >
            {grades.data.results.map((g) => (
              <GradeCard key={g.id} grade={g} compact />
            ))}
          </div>
        ))}
    </section>
  );
}

function BookingModes() {
  return (
    <section>
      <SectionHeading
        eyebrow="Two ways to buy"
        title="Choose how you want to book"
        description="Both routes are monitored by our admin team from request to delivery."
      />
      <div className="grid gap-4 md:grid-cols-2">
        <ModeCard
          tag="Mode A · Admin-assisted"
          title="Post requirement, we find sellers"
          text="Submit material, grade, quantity and location. Admin assigns one or more suitable sellers and shares reviewed quotations."
          cta="Post requirement"
          to="/post-requirement"
          className="bg-linear-to-br from-blue-50 to-white"
        />
        <ModeCard
          tag="Mode B · Choose seller"
          title="Compare & pick a seller yourself"
          text="See Seller ID, rating, stock and indicative price. Send your request to the seller you choose and approve their quote."
          cta="Compare sellers"
          to="/materials"
          className="bg-linear-to-br from-orange-50 to-white"
        />
      </div>
    </section>
  );
}

function ModeCard(props: {
  tag: string;
  title: string;
  text: string;
  cta: string;
  to: string;
  className?: string;
}) {
  return (
    <article className={cn('rounded-2xl border p-6 shadow-sm', props.className)}>
      <p className="eyebrow">{props.tag}</p>
      <h3 className="mt-2 text-xl font-bold">{props.title}</h3>
      <p className="mt-2 text-sm text-muted-foreground">{props.text}</p>
      <Button asChild className="mt-5">
        <Link to={props.to}>
          {props.cta} <ArrowRight />
        </Link>
      </Button>
    </article>
  );
}

function HowItWorks() {
  return (
    <section id="how-it-works" className="scroll-mt-40">
      <SectionHeading eyebrow="How it works" title="From requirement to rating in 7 steps" />
      <ol className="grid gap-3 sm:grid-cols-2 lg:grid-cols-7">
        {STEPS.map(([title, text], i) => (
          <li key={title} className="rounded-xl border bg-card p-4 shadow-sm">
            <span className="flex size-8 items-center justify-center rounded-full bg-primary text-sm font-bold text-primary-foreground">
              {i + 1}
            </span>
            <p className="mt-3 text-sm font-semibold">{title}</p>
            <p className="mt-1 text-xs text-muted-foreground">{text}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}

function TopSellers() {
  const sellers = useGetStoreTopSellersQuery();
  return (
    <section>
      <SectionHeading
        eyebrow="Trust"
        title="Top-rated verified sellers"
        description="Sellers are shown by ID - contact details stay protected."
      />
      {sellers.isError && <QueryError what="sellers" onRetry={sellers.refetch} />}
      {sellers.isLoading && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }, (_, i) => (
            <Skeleton key={i} className="h-36 rounded-xl" />
          ))}
        </div>
      )}
      {sellers.data &&
        (sellers.data.length === 0 ? (
          <p className="rounded-xl border border-dashed bg-card p-8 text-center text-sm text-muted-foreground">
            No verified sellers yet.
          </p>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {sellers.data.slice(0, 4).map((s) => (
              <SellerCard key={s.seller_public_id} seller={s} />
            ))}
          </div>
        ))}
    </section>
  );
}

function SellerCta() {
  return (
    <section className="overflow-hidden rounded-2xl bg-linear-to-r from-teal-800 to-teal-600 p-8 text-white md:p-10">
      <div className="grid items-center gap-6 md:grid-cols-[1.4fr_1fr]">
        <div>
          <p className="text-xs font-semibold tracking-widest text-teal-200 uppercase">
            For sellers
          </p>
          <h2 className="mt-2 text-2xl font-bold">
            Get genuine buyer requirements on your dashboard
          </h2>
          <ul className="mt-4 space-y-1.5 text-sm text-teal-50">
            {[
              'List grades with MOQ, price and live stock',
              'Receive admin-assigned and direct requests',
              'Quote, dispatch and build verified ratings',
            ].map((t) => (
              <li key={t} className="flex items-center gap-2">
                <CheckCircle2 className="size-4 text-teal-200" aria-hidden="true" /> {t}
              </li>
            ))}
          </ul>
        </div>
        <div className="md:text-right">
          <Button asChild size="lg" className="bg-white text-teal-800 hover:bg-teal-50">
            <Link to="/register?type=seller">
              Register as seller <ArrowRight />
            </Link>
          </Button>
        </div>
      </div>
    </section>
  );
}
