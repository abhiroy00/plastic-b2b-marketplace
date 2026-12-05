import { CheckCircle2 } from 'lucide-react';
import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { Logo } from '@/components/Logo';
import { BRAND } from '@/brand';
import { HERO_IMAGE } from '@/lib/materialImages';
import { cn } from '@/lib/utils';

export type AuthAudience = 'buyer' | 'seller' | 'admin';

const HERO: Record<
  AuthAudience,
  {
    portal: string;
    title: string;
    points: string[];
    panel: string;
    tone: 'white' | 'teal' | 'purple';
  }
> = {
  buyer: {
    portal: 'Buyer portal',
    title: 'Source the right grade at the right price.',
    points: [
      'Post requirements and get multiple quotes',
      'Compare verified sellers by rating & stock',
      'Track every order with an ORD ID',
    ],
    panel: 'from-[#0b1736] via-[#12306e] to-[#1d4ed8]',
    tone: 'white',
  },
  seller: {
    portal: 'Seller Central',
    title: 'Receive genuine buyer requirements daily.',
    points: [
      'Manage products, MOQ, price and stock',
      'Accept, reject or quote on requests',
      'Update dispatch & build verified ratings',
    ],
    panel: 'from-[#042f2e] via-[#0b4f4a] to-[#0f766e]',
    tone: 'teal',
  },
  admin: {
    portal: 'Super Admin',
    title: 'Central control of the entire marketplace.',
    points: [
      'Assign requests to suitable sellers',
      'Review quotations, orders & payments',
      'Approve KYC, moderate listings, view reports',
    ],
    panel: 'from-[#1e0b4b] via-[#2e1065] to-[#6d28d9]',
    tone: 'purple',
  },
};

/** Split auth screen: a portal-coloured hero on the left, the form on the right. */
export function AuthLayout({
  children,
  audience = 'buyer',
}: {
  children: ReactNode;
  audience?: AuthAudience;
}) {
  const hero = HERO[audience];
  return (
    <div
      className="grid min-h-screen lg:grid-cols-[1.05fr_1fr]"
      data-portal={audience === 'buyer' ? undefined : audience}
    >
      <aside
        className={cn(
          'relative hidden flex-col justify-between overflow-hidden bg-linear-to-br p-10 text-white lg:flex',
          hero.panel,
        )}
      >
        <img
          src={HERO_IMAGE}
          alt=""
          aria-hidden="true"
          className="absolute inset-0 size-full object-cover opacity-15 mix-blend-luminosity"
        />
        <Link to="/" className="relative" aria-label={`${BRAND.name} home`}>
          <Logo tone={hero.tone} />
        </Link>
        <div className="relative max-w-md space-y-5">
          <p className="text-xs font-semibold tracking-widest text-white/70 uppercase">
            {hero.portal}
          </p>
          <p className="text-3xl leading-tight font-bold">{hero.title}</p>
          <ul className="space-y-2.5 text-white/85">
            {hero.points.map((p) => (
              <li key={p} className="flex items-center gap-2">
                <CheckCircle2 className="size-4 shrink-0 text-white/70" aria-hidden="true" /> {p}
              </li>
            ))}
          </ul>
        </div>
        <p className="relative text-xs text-white/60">
          © {BRAND.name} · Contact details stay private - every trade is admin-mediated.
        </p>
      </aside>
      <main className="flex items-center justify-center bg-background p-6">
        <div className="w-full max-w-md">
          <Link to="/" className="mb-8 inline-block lg:hidden" aria-label={`${BRAND.name} home`}>
            <Logo />
          </Link>
          {children}
        </div>
      </main>
    </div>
  );
}
