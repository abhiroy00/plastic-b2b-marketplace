import { zodResolver } from '@hookform/resolvers/zod';
import { Loader2 } from 'lucide-react';
import { useForm } from 'react-hook-form';
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom';
import { z } from 'zod';
import { useRegisterMutation } from '@/api/api';
import { PageLoader } from '@/components/PageLoader';
import { Alert } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Input, Label } from '@/components/ui/input';
import { useAuth } from '@/hooks/useAuth';
import { homePathFor } from '@/portals/config';
import { getErrorMessage } from '@/utils/errors';

const registerSchema = z.object({
  full_name: z.string().min(1, 'Enter your full name').max(150),
  email: z.string().min(1, 'Enter your email address').email('Enter a valid email address'),
  role: z.enum(['customer', 'seller']),
  organization_name: z.string().min(1, 'Enter your business/company name').max(200),
  password: z
    .string()
    .min(12, 'Password must be at least 12 characters')
    .max(128, 'Password is too long'),
});
type RegisterForm = z.infer<typeof registerSchema>;

export default function RegisterPage() {
  const auth = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const initialRole = params.get('type') === 'seller' ? 'seller' : 'customer';
  const [register, { isLoading, error }] = useRegisterMutation();
  const {
    register: field,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterForm>({
    resolver: zodResolver(registerSchema),
    defaultValues: { role: initialRole },
  });

  if (auth.status === 'loading') return <PageLoader />;
  if (auth.status === 'authenticated') {
    return <Navigate to={homePathFor(auth.user.portals)} replace />;
  }

  async function onSubmit(values: RegisterForm) {
    const result = await register(values);
    if (!('error' in result)) navigate('/', { replace: true });
  }

  return (
    <div>
      <h2 className="text-2xl font-semibold">Create your account</h2>
      <p className="mt-1 mb-6 text-sm text-muted-foreground">
        For industrial buyers and plastic raw material sellers.
      </p>
      <form noValidate onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}

        <div className="space-y-1.5">
          <Label>I am a</Label>
          <div className="grid grid-cols-2 gap-2" role="radiogroup" aria-label="Account type">
            {(['customer', 'seller'] as const).map((role) => (
              <label
                key={role}
                className="flex cursor-pointer items-center justify-center gap-2 rounded-md border border-input px-3 py-2 text-sm font-medium has-checked:border-primary has-checked:bg-accent"
              >
                <input
                  type="radio"
                  value={role}
                  className="sr-only"
                  {...field('role')}
                  defaultChecked={role === initialRole}
                />
                {role === 'customer' ? 'Customer (buyer)' : 'Seller'}
              </label>
            ))}
          </div>
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="full_name">Full name</Label>
          <Input
            id="full_name"
            autoComplete="name"
            aria-invalid={!!errors.full_name}
            {...field('full_name')}
          />
          {errors.full_name && (
            <p className="text-sm text-destructive">{errors.full_name.message}</p>
          )}
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="organization_name">Company / business name</Label>
          <Input
            id="organization_name"
            autoComplete="organization"
            aria-invalid={!!errors.organization_name}
            {...field('organization_name')}
          />
          {errors.organization_name && (
            <p className="text-sm text-destructive">{errors.organization_name.message}</p>
          )}
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="email">Email</Label>
          <Input
            id="email"
            type="email"
            autoComplete="username"
            aria-invalid={!!errors.email}
            {...field('email')}
          />
          {errors.email && <p className="text-sm text-destructive">{errors.email.message}</p>}
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="password">Password</Label>
          <Input
            id="password"
            type="password"
            autoComplete="new-password"
            aria-invalid={!!errors.password}
            {...field('password')}
          />
          {errors.password && <p className="text-sm text-destructive">{errors.password.message}</p>}
          <p className="text-xs text-muted-foreground">At least 12 characters.</p>
        </div>

        <Button type="submit" className="w-full" disabled={isLoading}>
          {isLoading && <Loader2 className="animate-spin" />} Create account
        </Button>
      </form>
      <p className="mt-6 text-sm text-muted-foreground">
        Already have an account?{' '}
        <Link to="/login" className="font-medium text-primary hover:underline">
          Sign in
        </Link>
      </p>
    </div>
  );
}
