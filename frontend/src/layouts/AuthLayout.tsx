import { ShieldCheck } from 'lucide-react';
import type { ReactNode } from 'react';
import { Logo } from '@/components/Logo';

export function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-[1.1fr_1fr]">
      <aside className="hidden flex-col justify-between bg-primary p-10 text-primary-foreground lg:flex">
        <Logo light />
        <div className="max-w-md space-y-4">
          <h1 className="text-3xl leading-tight font-semibold">
            Procure plastic raw materials with confidence.
          </h1>
          <p className="text-primary-foreground/80">
            A quotation-driven B2B marketplace connecting industrial buyers with verified sellers,
            managed end to end by the platform.
          </p>
          <p className="flex items-center gap-2 text-sm text-primary-foreground/80">
            <ShieldCheck className="size-4 text-teal-300" aria-hidden="true" />
            Seller and customer identities stay protected by the platform.
          </p>
        </div>
        <p className="text-xs text-primary-foreground/60">Innovative AI Solutions</p>
      </aside>
      <main className="flex items-center justify-center p-6">
        <div className="w-full max-w-sm">
          <Logo className="mb-8 lg:hidden" />
          {children}
        </div>
      </main>
    </div>
  );
}
