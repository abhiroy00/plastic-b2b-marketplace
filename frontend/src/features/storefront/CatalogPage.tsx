import { ChevronLeft, ChevronRight, SlidersHorizontal, X } from 'lucide-react';
import { useState, type FormEvent, type ReactNode } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import {
  useGetStoreCategoriesQuery,
  useGetStoreCategoryFacetsQuery,
  useGetStoreCategoryQuery,
  useGetStoreGradesQuery,
} from '@/api/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { cn } from '@/lib/utils';
import type { CategoryFacets, GradeOrdering, GradeSearchParams } from '@/types/api';
import { GradeCard, GradeGridSkeleton, QueryError } from './parts';

const PAGE_SIZE = 12;

const SORTS: { value: GradeOrdering; label: string }[] = [
  { value: 'relevance', label: 'Relevance' },
  { value: 'price_asc', label: 'Price: low to high' },
  { value: 'price_desc', label: 'Price: high to low' },
  { value: 'rating', label: 'Seller rating' },
  { value: 'sellers', label: 'Most sellers' },
  { value: 'newest', label: 'Newest' },
];

/** Keys this page reads from the URL - the URL is the single source of filter state. */
const FILTER_KEYS = [
  'q',
  'min_price',
  'max_price',
  'in_stock',
  'min_rating',
  'has_tds',
  'state',
  'num_attr',
  'num_min',
  'num_max',
  'text_attr',
  'text_value',
] as const;

export default function CatalogPage() {
  const { slug } = useParams();
  const [params, setParams] = useSearchParams();
  const [filtersOpen, setFiltersOpen] = useState(false);
  const page = Math.max(1, Number(params.get('page')) || 1);
  const ordering = (params.get('ordering') as GradeOrdering | null) ?? 'relevance';

  const query: GradeSearchParams = {
    category: slug,
    ordering,
    page,
    page_size: PAGE_SIZE,
    q: params.get('q') ?? undefined,
    min_price: params.get('min_price') ?? undefined,
    max_price: params.get('max_price') ?? undefined,
    in_stock: params.get('in_stock') === '1',
    min_rating: params.get('min_rating') ?? undefined,
    has_tds: params.get('has_tds') === '1',
    state: params.get('state') ?? undefined,
    num_attr: params.get('num_attr') ?? undefined,
    num_min: params.get('num_min') ?? undefined,
    num_max: params.get('num_max') ?? undefined,
    text_attr: params.get('text_attr') ?? undefined,
    text_value: params.get('text_value') ?? undefined,
  };

  const category = useGetStoreCategoryQuery(slug ?? '', { skip: !slug });
  const facets = useGetStoreCategoryFacetsQuery(slug ?? '', { skip: !slug });
  const grades = useGetStoreGradesQuery(query);

  /** Update URL params; any filter change sends the user back to page 1. */
  function update(changes: Record<string, string | null>, keepPage = false) {
    const next = new URLSearchParams(params);
    for (const [k, v] of Object.entries(changes)) {
      if (v === null || v === '') next.delete(k);
      else next.set(k, v);
    }
    if (!keepPage) next.delete('page');
    setParams(next);
  }

  const chips = activeChips(params, facets.data);
  const title = slug
    ? (category.data?.name ?? (category.isError ? 'Category not found' : ''))
    : params.get('q')
      ? `Results for “${params.get('q')}”`
      : 'All materials';
  const total = grades.data?.count ?? 0;
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <>
      <section className="border-b bg-linear-to-r from-blue-50 via-white to-orange-50">
        <div className="container-page py-8">
          <nav aria-label="Breadcrumb" className="text-xs text-muted-foreground">
            <ol className="flex items-center gap-1.5">
              <li>
                <Link to="/" className="hover:text-primary">
                  Home
                </Link>
              </li>
              <li aria-hidden="true">›</li>
              <li>
                {slug ? (
                  <Link to="/materials" className="hover:text-primary">
                    Materials
                  </Link>
                ) : (
                  'Materials'
                )}
              </li>
              {slug && (
                <>
                  <li aria-hidden="true">›</li>
                  <li aria-current="page">{category.data?.name ?? slug}</li>
                </>
              )}
            </ol>
          </nav>
          <h1 className="mt-3 text-3xl font-bold">{title || ' '}</h1>
          <p className="mt-2 max-w-3xl text-sm text-muted-foreground">
            {slug
              ? category.data?.description ||
                'Grades from KYC-verified sellers across India. Compare price, MOQ, stock and ratings.'
              : 'Every grade on PolyNexus, from KYC-verified sellers across India. Prices shown are indicative per kg, excluding GST.'}
          </p>
        </div>
      </section>

      <div className="container-page grid gap-6 py-8 lg:grid-cols-[17rem_1fr]">
        <aside
          aria-label="Filters"
          className={cn(
            'space-y-5 rounded-xl border bg-card p-4 shadow-sm lg:block lg:self-start',
            filtersOpen ? 'block' : 'hidden',
          )}
        >
          <div className="flex items-center justify-between">
            <h2 className="font-semibold">Filters</h2>
            {chips.length > 0 && (
              <button
                type="button"
                onClick={() => update(Object.fromEntries(FILTER_KEYS.map((k) => [k, null])))}
                className="text-xs font-medium text-primary hover:underline"
              >
                Clear all
              </button>
            )}
          </div>

          {!slug && <CategoryLinks />}

          {facets.data?.text_attributes.map((attr) => {
            const selected =
              params.get('text_attr') === attr.attribute_id
                ? (params.get('text_value') ?? '').split(',').filter(Boolean)
                : [];
            return (
              <FilterGroup key={attr.attribute_id} title={attr.name}>
                {attr.values.map((v) => {
                  const checked = selected.includes(v.value);
                  return (
                    <label key={v.value} className="flex items-center gap-2 text-sm">
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => {
                          const values = checked
                            ? selected.filter((s) => s !== v.value)
                            : [...selected, v.value];
                          update({
                            text_attr: values.length ? attr.attribute_id : null,
                            text_value: values.length ? values.join(',') : null,
                          });
                        }}
                        className="size-4 accent-[var(--primary)]"
                      />
                      <span className="flex-1">{v.value}</span>
                      <span className="text-xs text-muted-foreground">{v.grades}</span>
                    </label>
                  );
                })}
              </FilterGroup>
            );
          })}

          {facets.data?.numeric_attributes.map((attr) => (
            <RangeFilter
              key={attr.attribute_id + params.toString()}
              title={`${attr.name}${attr.unit ? ` (${attr.unit})` : ''}`}
              placeholderMin={String(Number(attr.min))}
              placeholderMax={String(Number(attr.max))}
              initialMin={params.get('num_attr') === attr.attribute_id ? params.get('num_min') : ''}
              initialMax={params.get('num_attr') === attr.attribute_id ? params.get('num_max') : ''}
              onApply={(min, max) =>
                update({
                  num_attr: min || max ? attr.attribute_id : null,
                  num_min: min,
                  num_max: max,
                })
              }
            />
          ))}

          <RangeFilter
            key={`price${params.get('min_price')}${params.get('max_price')}`}
            title="Price (₹/kg)"
            placeholderMin={
              facets.data?.price_min ? String(Math.floor(Number(facets.data.price_min))) : 'Min'
            }
            placeholderMax={
              facets.data?.price_max ? String(Math.ceil(Number(facets.data.price_max))) : 'Max'
            }
            initialMin={params.get('min_price')}
            initialMax={params.get('max_price')}
            onApply={(min, max) => update({ min_price: min, max_price: max })}
          />

          {facets.data && facets.data.states.length > 0 && (
            <FilterGroup title="Seller location">
              {[{ state: '', sellers: 0 }, ...facets.data.states].map((s) => (
                <label key={s.state || 'all'} className="flex items-center gap-2 text-sm">
                  <input
                    type="radio"
                    name="state"
                    checked={(params.get('state') ?? '') === s.state}
                    onChange={() => update({ state: s.state })}
                    className="size-4 accent-[var(--primary)]"
                  />
                  <span className="flex-1">{s.state || 'All India'}</span>
                  {s.state && <span className="text-xs text-muted-foreground">{s.sellers}</span>}
                </label>
              ))}
            </FilterGroup>
          )}

          <FilterGroup title="Seller rating">
            {(
              [
                ['4.5', '★ 4.5 & above'],
                ['4', '★ 4.0 & above'],
                ['', 'Any rating'],
              ] as const
            ).map(([value, label]) => (
              <label key={label} className="flex items-center gap-2 text-sm">
                <input
                  type="radio"
                  name="rating"
                  checked={(params.get('min_rating') ?? '') === value}
                  onChange={() => update({ min_rating: value })}
                  className="size-4 accent-[var(--primary)]"
                />
                {label}
              </label>
            ))}
          </FilterGroup>

          <FilterGroup title="More">
            {(
              [
                ['in_stock', 'In stock now'],
                ['has_tds', 'TDS available'],
              ] as const
            ).map(([key, label]) => (
              <label key={key} className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={params.get(key) === '1'}
                  onChange={(e) => update({ [key]: e.target.checked ? '1' : null })}
                  className="size-4 accent-[var(--primary)]"
                />
                {label}
              </label>
            ))}
          </FilterGroup>
        </aside>

        <section aria-label="Grades" className="min-w-0">
          <div className="mb-4 flex flex-wrap items-center gap-3">
            <Button
              variant="outline"
              size="sm"
              className="lg:hidden"
              onClick={() => setFiltersOpen((o) => !o)}
              aria-expanded={filtersOpen}
            >
              <SlidersHorizontal /> Filters
            </Button>
            <p className="text-sm text-muted-foreground" aria-live="polite">
              {grades.data ? (
                <>
                  Showing <strong className="text-foreground">{grades.data.results.length}</strong>{' '}
                  of <strong className="text-foreground">{total}</strong> grade
                  {total === 1 ? '' : 's'}
                </>
              ) : (
                ' '
              )}
            </p>
            <div className="flex flex-wrap gap-1.5">
              {chips.map((c) => (
                <button
                  key={c.label}
                  type="button"
                  onClick={() => update(c.clear)}
                  className="inline-flex items-center gap-1 rounded-full bg-accent px-2.5 py-0.5 text-xs font-medium text-accent-foreground"
                  aria-label={`Remove filter ${c.label}`}
                >
                  {c.label} <X className="size-3" aria-hidden="true" />
                </button>
              ))}
            </div>
            <label className="ml-auto flex items-center gap-2 text-sm">
              <span className="text-muted-foreground">Sort by</span>
              <select
                value={ordering}
                onChange={(e) => update({ ordering: e.target.value })}
                className="h-9 rounded-md border border-input bg-card px-2 text-sm"
              >
                {SORTS.map((s) => (
                  <option key={s.value} value={s.value}>
                    {s.label}
                  </option>
                ))}
              </select>
            </label>
          </div>

          {grades.isError && <QueryError what="grades" onRetry={grades.refetch} />}
          {grades.isLoading && <GradeGridSkeleton count={6} />}
          {grades.data &&
            (grades.data.results.length === 0 ? (
              <div className="rounded-xl border border-dashed bg-card p-10 text-center">
                <p className="font-medium">No grades match these filters.</p>
                <p className="mt-1 text-sm text-muted-foreground">
                  Try removing a filter, or post a requirement and let our team find a seller.
                </p>
                <Button asChild variant="cta" className="mt-4">
                  <Link to="/post-requirement">Post requirement</Link>
                </Button>
              </div>
            ) : (
              <div
                className={cn(
                  'grid gap-4 sm:grid-cols-2 xl:grid-cols-3',
                  grades.isFetching && 'opacity-60',
                )}
              >
                {grades.data.results.map((g) => (
                  <GradeCard key={g.id} grade={g} />
                ))}
              </div>
            ))}

          {pages > 1 && (
            <nav aria-label="Pagination" className="mt-8 flex items-center justify-center gap-1">
              <Button
                variant="outline"
                size="icon"
                disabled={page <= 1}
                onClick={() => update({ page: String(page - 1) }, true)}
                aria-label="Previous page"
              >
                <ChevronLeft />
              </Button>
              {Array.from({ length: pages }, (_, i) => i + 1).map((p) => (
                <Button
                  key={p}
                  variant={p === page ? 'default' : 'outline'}
                  size="icon"
                  aria-current={p === page ? 'page' : undefined}
                  onClick={() => update({ page: String(p) }, true)}
                >
                  {p}
                </Button>
              ))}
              <Button
                variant="outline"
                size="icon"
                disabled={page >= pages}
                onClick={() => update({ page: String(page + 1) }, true)}
                aria-label="Next page"
              >
                <ChevronRight />
              </Button>
            </nav>
          )}
        </section>
      </div>
    </>
  );
}

function CategoryLinks() {
  const categories = useGetStoreCategoriesQuery();
  return (
    <FilterGroup title="Category">
      <ul className="space-y-1.5 text-sm">
        {categories.data?.results.map((c) => (
          <li key={c.id} className="flex justify-between">
            <Link to={`/materials/${c.slug}`} className="hover:text-primary">
              {c.name}
            </Link>
            <span className="text-xs text-muted-foreground">{c.grade_count}</span>
          </li>
        ))}
      </ul>
    </FilterGroup>
  );
}

function FilterGroup({ title, children }: { title: string; children: ReactNode }) {
  return (
    <fieldset className="space-y-2 border-t pt-4">
      <legend className="mb-2 text-sm font-semibold">{title}</legend>
      {children}
    </fieldset>
  );
}

function RangeFilter(props: {
  title: string;
  placeholderMin: string;
  placeholderMax: string;
  initialMin: string | null;
  initialMax: string | null;
  onApply: (min: string | null, max: string | null) => void;
}) {
  const [min, setMin] = useState(props.initialMin ?? '');
  const [max, setMax] = useState(props.initialMax ?? '');
  function submit(e: FormEvent) {
    e.preventDefault();
    props.onApply(min.trim() || null, max.trim() || null);
  }
  return (
    <FilterGroup title={props.title}>
      <form onSubmit={submit} className="flex items-center gap-1.5">
        <Input
          inputMode="decimal"
          aria-label={`Minimum ${props.title}`}
          placeholder={props.placeholderMin}
          value={min}
          onChange={(e) => setMin(e.target.value)}
          className="h-8"
        />
        <span aria-hidden="true">–</span>
        <Input
          inputMode="decimal"
          aria-label={`Maximum ${props.title}`}
          placeholder={props.placeholderMax}
          value={max}
          onChange={(e) => setMax(e.target.value)}
          className="h-8"
        />
        <Button type="submit" size="sm" variant="soft" className="h-8 px-2">
          Go
        </Button>
      </form>
    </FilterGroup>
  );
}

function activeChips(params: URLSearchParams, facets: CategoryFacets | undefined) {
  const chips: { label: string; clear: Record<string, null> }[] = [];
  const q = params.get('q');
  if (q) chips.push({ label: `“${q}”`, clear: { q: null } });
  const textAttr = facets?.text_attributes.find((a) => a.attribute_id === params.get('text_attr'));
  for (const v of (params.get('text_value') ?? '').split(',').filter(Boolean)) {
    chips.push({
      label: textAttr ? `${textAttr.name}: ${v}` : v,
      clear: { text_attr: null, text_value: null },
    });
  }
  if (params.get('num_attr')) {
    const attr = facets?.numeric_attributes.find((a) => a.attribute_id === params.get('num_attr'));
    chips.push({
      label: `${attr?.name ?? 'Spec'} ${params.get('num_min') ?? ''}–${params.get('num_max') ?? ''}`,
      clear: { num_attr: null, num_min: null, num_max: null },
    });
  }
  if (params.get('min_price') || params.get('max_price')) {
    chips.push({
      label: `₹${params.get('min_price') ?? '0'}–${params.get('max_price') ?? '∞'}/kg`,
      clear: { min_price: null, max_price: null },
    });
  }
  if (params.get('state')) chips.push({ label: params.get('state')!, clear: { state: null } });
  if (params.get('min_rating'))
    chips.push({ label: `★ ${params.get('min_rating')}+`, clear: { min_rating: null } });
  if (params.get('in_stock') === '1') chips.push({ label: 'In stock', clear: { in_stock: null } });
  if (params.get('has_tds') === '1') chips.push({ label: 'TDS', clear: { has_tds: null } });
  return chips;
}
