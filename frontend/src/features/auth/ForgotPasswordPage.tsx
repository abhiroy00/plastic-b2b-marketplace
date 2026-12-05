import { zodResolver } from '@hookform/resolvers/zod';
import { Loader2 } from 'lucide-react';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate } from 'react-router-dom';
import { z } from 'zod';
import { useRequestPasswordResetMutation } from '@/api/api';
import { Alert } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Input, Label } from '@/components/ui/input';
import { getErrorMessage } from '@/utils/errors';

const schema = z.object({
  email: z.string().min(1, 'Enter your email address').email('Enter a valid email address'),
});
type Form = z.infer<typeof schema>;

export default function ForgotPasswordPage() {
  const navigate = useNavigate();
  const [requestReset, { isLoading, error }] = useRequestPasswordResetMutation();
  const [sent, setSent] = useState(false);
  const {
    register,
    handleSubmit,
    getValues,
    formState: { errors },
  } = useForm<Form>({ resolver: zodResolver(schema) });

  async function onSubmit(values: Form) {
    const result = await requestReset(values);
    if (!('error' in result)) setSent(true);
  }

  if (sent) {
    return (
      <div className="space-y-4">
        <h2 className="text-2xl font-semibold">Check your email</h2>
        <Alert variant="info">
          If an account exists for {getValues('email')}, we&apos;ve sent a 6-digit reset code.
        </Alert>
        <Button className="w-full" onClick={() => navigate('/reset-password')}>
          I have the code
        </Button>
      </div>
    );
  }

  return (
    <div>
      <h2 className="text-2xl font-semibold">Forgot your password?</h2>
      <p className="mt-1 mb-6 text-sm text-muted-foreground">
        Enter your email and we&apos;ll send you a reset code.
      </p>
      <form noValidate onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
        <div className="space-y-1.5">
          <Label htmlFor="email">Email</Label>
          <Input
            id="email"
            type="email"
            autoComplete="username"
            aria-invalid={!!errors.email}
            {...register('email')}
          />
          {errors.email && <p className="text-sm text-destructive">{errors.email.message}</p>}
        </div>
        <Button type="submit" className="w-full" disabled={isLoading}>
          {isLoading && <Loader2 className="animate-spin" />} Send reset code
        </Button>
      </form>
      <p className="mt-6 text-sm text-muted-foreground">
        <Link to="/login" className="font-medium text-primary hover:underline">
          Back to sign in
        </Link>
      </p>
    </div>
  );
}
