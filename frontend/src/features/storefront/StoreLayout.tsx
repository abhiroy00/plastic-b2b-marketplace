import { Search, ShieldCheck, UserRound } from 'lucide-react';
import { Suspense, useState, type FormEvent } from 'react';
import { Link, NavLink, Outlet, useNavigate, useSearchParams } from 'react-router-dom';
import { useGetStoreCategoriesQuery } from '@/api/api';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { Logo } from '@/components/Logo';
import { PageLoader } from '@/components/PageLoader';
import { Button } from '@/components/ui/button';
import { BRAND } from '@/brand';
import { useAuth } from '@/hooks/useAuth';
import { cn } from '@/lib/utils';
import { homePathFor } from '@/portals/config';

/** Public storefront shell (buyer-facing): top bar, search header, category strip, footer. */
export function StoreLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-background">
      <StoreHeader />
      <main className="flex-1">
        <ErrorBoundary>
          <Suspense fallback={<PageLoader />}>
            <Outlet />
          </Suspense>
        </ErrorBoundary>
      </main>
      <StoreFooter />
    </div>
  );
}

function StoreHeader() {
  const auth = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const categories = useGetStoreCategoriesQuery();
  const [q, setQ] = useState(params.get('q') ?? '');
  const [category, setCategory] = useState('');

  function onSearch(event: FormEvent) {
    event.preventDefault();
    const search = new URLSearchParams();
    if (q.trim()) search.set('q', q.trim());
    navigate(`/materials${category ? `/${category}` : ''}${search.size ? `?${search}` : ''}`);
  }

  const cats = categories.data?.results ?? [];

  return (
    <header className="sticky top-0 z-30 bg-card shadow-sm">
      <div className="bg-navy text-xs text-white/80">
        <div className="container-page flex h-8 items-center justify-between gap-4">
          <p className="flex items-center gap-1.5 truncate">
            <ShieldCheck className="size-3.5 text-teal-300" aria-hidden="true" />
            {BRAND.tagline} · Admin-monitored trades
          </p>
          <nav aria-label="Utility" className="hidden shrink-0 gap-4 sm:flex">
            <Link to="/register?type=seller" className="hover:text-white">
              Sell on {BRAND.name}
            </Link>
            <a href="/#how-it-works" className="hover:text-white">
              How it works
            </a>
          </nav>
        </div>
      </div>

      <div className="container-page flex flex-wrap items-center gap-3 py-3 md:flex-nowrap md:gap-6">
        <Link to="/" aria-label={`${BRAND.name} home`} className="shrink-0">
          <Logo />
        </Link>

        <form
          role="search"
          onSubmit={onSearch}
          className="order-3 flex h-11 w-full overflow-hidden rounded-lg border-2 border-primary md:order-none md:flex-1"
        >
          <label htmlFor="store-category" className="sr-only">
            Category
          </label>
          <select
            id="store-category"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="hidden max-w-44 border-r bg-muted px-3 text-sm sm:block"
          >
            <option value="">All materials</option>
            {cats.map((c) => (
              <option key={c.id} value={c.slug}>
                {c.name}
              </option>
            ))}
          </select>
          <label htmlFor="store-search" className="sr-only">
            Search materials
          </label>
          <input
            id="store-search"
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search grade, e.g. PP homopolymer MFI 11, HDPE blow…"
            className="min-w-0 flex-1 px-3 text-sm outline-none"
          />
          <button
            type="submit"
            className="flex items-center gap-1.5 bg-primary px-4 text-sm font-medium text-primary-foreground hover:bg-primary/90"
          >
            <Search className="size-4" aria-hidden="true" />
            <span className="hidden sm:inline">Search</span>
          </button>
        </form>

        <div className="ml-auto flex shrink-0 items-center gap-2 md:ml-0">
          {auth.status === 'authenticated' ? (
            <Button asChild variant="ghost" size="sm">
              <Link to={homePathFor(auth.user.portals)}>
                <UserRound aria-hidden="true" />
                <span className="hidden flex-col items-start leading-tight sm:flex">
                  <span className="text-[11px] text-muted-foreground">{auth.user.public_id}</span>
                  <span>My dashboard</span>
                </span>
              </Link>
            </Button>
          ) : (
            <Button asChild variant="ghost" size="sm">
              <Link to="/login">
                <UserRound aria-hidden="true" /> Login / Register
              </Link>
            </Button>
          )}
          <Button asChild variant="cta" size="sm" className="h-10">
            <Link to="/post-requirement">Post Requirement</Link>
          </Button>
        </div>
      </div>

      {cats.length > 0 && (
        <nav aria-label="Material categories" className="border-t">
          <ul className="container-page flex gap-1 overflow-x-auto py-1.5 text-sm">
            {cats.map((c) => (
              <li key={c.id} className="shrink-0">
                <NavLink
                  to={`/materials/${c.slug}`}
                  className={({ isActive }) =>
                    cn(
                      'block rounded-md px-3 py-1.5 font-medium text-muted-foreground hover:bg-accent hover:text-accent-foreground',
                      isActive && 'bg-accent text-accent-foreground',
                    )
                  }
                >
                  {c.name}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
      )}
    </header>
  );
}

function StoreFooter() {
  const columns: { title: string; links: { label: string; to: string }[] }[] = [
    {
      title: 'Buyers',
      links: [
        { label: 'Browse materials', to: '/materials' },
        { label: 'Post requirement', to: '/post-requirement' },
        { label: 'Track order', to: '/customer/orders' },
      ],
    },
    {
      title: 'Sellers',
      links: [
        { label: 'Register as seller', to: '/register?type=seller' },
        { label: 'Seller dashboard', to: '/seller' },
        { label: 'KYC verification', to: '/seller/business-verification' },
      ],
    },
    {
      title: 'Company',
      links: [
        { label: 'How it works', to: '/#how-it-works' },
        { label: 'Sign in', to: '/login' },
      ],
    },
  ];
  return (
    <footer className="mt-16 bg-navy text-white/75">
      <div className="container-page grid gap-8 py-12 md:grid-cols-[1.5fr_1fr_1fr_1fr]">
        <div className="space-y-3">
          <Logo tone="white" />
          <p className="max-w-xs text-sm">{BRAND.footerBlurb}</p>
        </div>
        {columns.map((col) => (
          <div key={col.title}>
            <h2 className="mb-3 text-sm font-semibold text-white">{col.title}</h2>
            <ul className="space-y-2 text-sm">
              {col.links.map((l) => (
                <li key={l.label}>
                  <Link to={l.to} className="hover:text-white">
                    {l.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <div className="border-t border-white/10">
        <p className="container-page py-4 text-xs">
          © {new Date().getFullYear()} {BRAND.name}. Seller and buyer contact details are never
          shared - every trade is mediated by the platform.
        </p>
      </div>
    </footer>
  );
}
