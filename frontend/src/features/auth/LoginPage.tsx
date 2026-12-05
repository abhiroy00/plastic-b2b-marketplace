import { zodResolver } from '@hookform/resolvers/zod';
import { Loader2 } from 'lucide-react';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, Navigate, useLocation } from 'react-router-dom';
import { z } from 'zod';
import { useLoginMutation } from '@/api/api';
import { PageLoader } from '@/components/PageLoader';
import { Alert } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Input, Label } from '@/components/ui/input';
import { useAuth } from '@/hooks/useAuth';
import { AuthLayout, type AuthAudience } from '@/layouts/AuthLayout';
import { cn } from '@/lib/utils';
import { homePathFor } from '@/portals/config';
import { getErrorMessage } from '@/utils/errors';

const loginSchema = z.object({
  email: z.string().min(1, 'Enter your email address').email('Enter a valid email address'),
  password: z.string().min(1, 'Enter your password'),
});
type LoginForm = z.infer<typeof loginSchema>;

const TABS: { key: AuthAudience; label: string }[] = [
  { key: 'buyer', label: 'Buyer' },
  { key: 'seller', label: 'Seller' },
  { key: 'admin', label: 'Admin' },
];

/** Public pages a signed-in user may be sent back to (e.g. after "Post requirement"). */
const PUBLIC_RETURN = ['/post-requirement', '/grades/', '/materials'];

export default function LoginPage() {
  const location = useLocation();
  const initial = (location.state as { audience?: AuthAudience } | null)?.audience ?? 'buyer';
  const [audience, setAudience] = useState<AuthAudience>(initial);
  return (
    <AuthLayout audience={audience}>
      <LoginForm audience={audience} onAudience={setAudience} />
    </AuthLayout>
  );
}

function LoginForm({
  audience,
  onAudience,
}: {
  audience: AuthAudience;
  onAudience: (a: AuthAudience) => void;
}) {
  const auth = useAuth();
  const location = useLocation();
  const [login, { isLoading, error }] = useLoginMutation();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginForm>({ resolver: zodResolver(loginSchema) });

  if (auth.status === 'loading') return <PageLoader />;
  if (auth.status === 'authenticated') {
    const from = (location.state as { from?: string } | null)?.from;
    const home = homePathFor(auth.user.portals);
    // Honour the requested page only inside the user's own portal or a public page.
    const allowed =
      from && (from.startsWith(home) || PUBLIC_RETURN.some((p) => from.startsWith(p)));
    return <Navigate to={allowed ? from : home} replace />;
  }

  const label = TABS.find((t) => t.key === audience)!.label;

  return (
    <div className="rounded-2xl border bg-card p-6 shadow-sm sm:p-8">
      <h1 className="text-2xl font-bold">Sign in</h1>
      <p className="mt-1 text-sm text-muted-foreground">
        Welcome back. Choose your account type to continue.
      </p>

      <div
        role="tablist"
        aria-label="Account type"
        className="mt-5 grid grid-cols-3 gap-1 rounded-lg bg-muted p-1"
      >
        {TABS.map((t) => (
          <button
            key={t.key}
            type="button"
            role="tab"
            aria-selected={audience === t.key}
            onClick={() => onAudience(t.key)}
            className={cn(
              'rounded-md py-2 text-sm font-medium transition',
              audience === t.key
                ? 'bg-card text-primary shadow-sm'
                : 'text-muted-foreground hover:text-foreground',
            )}
          >
            {t.label}
          </button>
        ))}
      </div>

      <form
        noValidate
        onSubmit={handleSubmit((values) => login(values))}
        className="mt-6 space-y-4"
      >
        {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
        <div className="space-y-1.5">
          <Label htmlFor="email">Email</Label>
          <Input
            id="email"
            type="email"
            autoComplete="username"
            placeholder={audience === 'admin' ? 'Admin email' : 'Registered email'}
            aria-invalid={!!errors.email}
            aria-describedby={errors.email ? 'email-error' : undefined}
            {...register('email')}
          />
          {errors.email && (
            <p id="email-error" className="text-sm text-destructive">
              {errors.email.message}
            </p>
          )}
        </div>
        <div className="space-y-1.5">
          <div className="flex items-center justify-between">
            <Label htmlFor="password">Password</Label>
            <Link
              to="/forgot-password"
              className="text-xs font-medium text-primary hover:underline"
            >
              Forgot password?
            </Link>
          </div>
          <Input
            id="password"
            type="password"
            autoComplete="current-password"
            aria-invalid={!!errors.password}
            aria-describedby={errors.password ? 'password-error' : undefined}
            {...register('password')}
          />
          {errors.password && (
            <p id="password-error" className="text-sm text-destructive">
              {errors.password.message}
            </p>
          )}
        </div>
        <Button type="submit" size="lg" className="w-full" disabled={isLoading}>
          {isLoading && <Loader2 className="animate-spin" />} Sign in as {label}
        </Button>
      </form>

      <p className="mt-6 text-sm text-muted-foreground">
        {audience === 'admin' ? (
          'Admin accounts are created by the Super Admin. Every admin action is audit-logged.'
        ) : (
          <>
            New to PolyNexus?{' '}
            <Link
              to={audience === 'seller' ? '/register?type=seller' : '/register'}
              className="font-medium text-primary hover:underline"
            >
              {audience === 'seller'
                ? 'Register as a seller (KYC required)'
                : 'Create a buyer account'}
            </Link>
          </>
        )}
      </p>
    </div>
  );
}
