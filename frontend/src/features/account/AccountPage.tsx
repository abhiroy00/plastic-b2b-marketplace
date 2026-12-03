import { zodResolver } from '@hookform/resolvers/zod';
import { CheckCircle2, Loader2 } from 'lucide-react';
import { useEffect, useState, type FormEvent } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import {
  useChangePasswordMutation,
  useConfirmEmailVerificationMutation,
  useGetOrganizationProfileQuery,
  useGetOrganizationsQuery,
  useRequestEmailVerificationMutation,
  useUpdateMeMutation,
  useUpdateOrganizationProfileMutation,
} from '@/api/api';
import { Alert } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input, Label } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import { useAuth } from '@/hooks/useAuth';
import { getErrorMessage } from '@/utils/errors';

function EmailVerificationCard() {
  const { user } = useAuth();
  const [requestOtp, { isLoading: sending, isSuccess: sent }] =
    useRequestEmailVerificationMutation();
  const [confirmOtp, { isLoading: confirming, error }] = useConfirmEmailVerificationMutation();
  const [code, setCode] = useState('');

  if (!user || user.email_verified) return null;

  async function onConfirm(e: FormEvent) {
    e.preventDefault();
    await confirmOtp({ code });
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Verify your email</CardTitle>
        <CardDescription>We&apos;ll send a 6-digit code to {user.email}.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
        {sent && <Alert variant="info">Code sent. Check your inbox.</Alert>}
        <div className="flex flex-wrap items-end gap-3">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => requestOtp()}
            disabled={sending}
          >
            {sending && <Loader2 className="animate-spin" />} Send code
          </Button>
          <form onSubmit={onConfirm} className="flex items-end gap-2">
            <div className="space-y-1.5">
              <Label htmlFor="otp">Code</Label>
              <Input
                id="otp"
                value={code}
                onChange={(e) => setCode(e.target.value)}
                inputMode="numeric"
                className="w-32"
              />
            </div>
            <Button type="submit" size="sm" disabled={confirming || !code}>
              {confirming && <Loader2 className="animate-spin" />} Verify
            </Button>
          </form>
        </div>
      </CardContent>
    </Card>
  );
}

const nameSchema = z.object({ full_name: z.string().min(1, 'Enter your full name').max(150) });
type NameForm = z.infer<typeof nameSchema>;

function AccountDetailsCard() {
  const { user } = useAuth();
  const [updateMe, { isLoading, isSuccess, error }] = useUpdateMeMutation();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<NameForm>({
    resolver: zodResolver(nameSchema),
    values: { full_name: user?.full_name ?? '' },
  });

  return (
    <Card>
      <CardHeader>
        <CardTitle>Account details</CardTitle>
        <CardDescription>
          {user?.public_id} · {user?.email}
        </CardDescription>
      </CardHeader>
      <CardContent>
        {!user ? (
          <Skeleton className="h-10 w-full" />
        ) : (
          <form
            onSubmit={handleSubmit((values) => updateMe(values))}
            className="flex flex-wrap items-end gap-3"
          >
            {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
            <div className="space-y-1.5">
              <Label htmlFor="full_name">Full name</Label>
              <Input id="full_name" className="w-64" {...register('full_name')} />
              {errors.full_name && (
                <p className="text-sm text-destructive">{errors.full_name.message}</p>
              )}
            </div>
            <Button type="submit" size="sm" disabled={isLoading}>
              {isLoading && <Loader2 className="animate-spin" />} Save
            </Button>
            {isSuccess && <CheckCircle2 className="size-5 text-secondary" aria-label="Saved" />}
          </form>
        )}
      </CardContent>
    </Card>
  );
}

const passwordSchema = z.object({
  current_password: z.string().min(1, 'Enter your current password'),
  new_password: z.string().min(12, 'Password must be at least 12 characters').max(128),
});
type PasswordForm = z.infer<typeof passwordSchema>;

function ChangePasswordCard() {
  const [changePassword, { isLoading, isSuccess, error }] = useChangePasswordMutation();
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<PasswordForm>({ resolver: zodResolver(passwordSchema) });

  async function onSubmit(values: PasswordForm) {
    const result = await changePassword(values);
    if (!('error' in result)) reset();
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Change password</CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit(onSubmit)} className="grid max-w-md gap-3">
          {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
          {isSuccess && <Alert variant="info">Password changed.</Alert>}
          <div className="space-y-1.5">
            <Label htmlFor="current_password">Current password</Label>
            <Input
              id="current_password"
              type="password"
              autoComplete="current-password"
              {...register('current_password')}
            />
            {errors.current_password && (
              <p className="text-sm text-destructive">{errors.current_password.message}</p>
            )}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="new_password">New password</Label>
            <Input
              id="new_password"
              type="password"
              autoComplete="new-password"
              {...register('new_password')}
            />
            {errors.new_password && (
              <p className="text-sm text-destructive">{errors.new_password.message}</p>
            )}
          </div>
          <Button type="submit" size="sm" className="w-fit" disabled={isLoading}>
            {isLoading && <Loader2 className="animate-spin" />} Update password
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}

const profileSchema = z.object({
  gst_number: z.string().max(15),
  pan_number: z.string().max(10),
  contact_phone: z.string().max(20),
  registered_address_line1: z.string().max(200),
  registered_address_line2: z.string().max(200),
  registered_city: z.string().max(100),
  registered_state: z.string().max(100),
  registered_postal_code: z.string().max(12),
});
type ProfileForm = z.infer<typeof profileSchema>;

function BusinessProfileCard({ orgId, orgName }: { orgId: string; orgName: string }) {
  const profile = useGetOrganizationProfileQuery(orgId);
  const [save, { isLoading: saving, isSuccess, error }] = useUpdateOrganizationProfileMutation();
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<ProfileForm>({ resolver: zodResolver(profileSchema) });

  useEffect(() => {
    if (profile.data) reset(profile.data);
  }, [profile.data, reset]);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Business profile</CardTitle>
        <CardDescription>GST, PAN and registered address for {orgName}.</CardDescription>
      </CardHeader>
      <CardContent>
        {profile.isLoading && <Skeleton className="h-40 w-full" />}
        {profile.isError && <Alert variant="destructive">{getErrorMessage(profile.error)}</Alert>}
        {profile.data && (
          <form
            onSubmit={handleSubmit((values) => save({ orgId, data: values }))}
            className="grid gap-3 sm:grid-cols-2"
          >
            {error && (
              <div className="sm:col-span-2">
                <Alert variant="destructive">{getErrorMessage(error)}</Alert>
              </div>
            )}
            {isSuccess && (
              <div className="sm:col-span-2">
                <Alert variant="info">Business profile saved.</Alert>
              </div>
            )}
            <div className="space-y-1.5">
              <Label htmlFor="gst_number">GST number</Label>
              <Input id="gst_number" {...register('gst_number')} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="pan_number">PAN</Label>
              <Input id="pan_number" {...register('pan_number')} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="contact_phone">Contact phone</Label>
              <Input id="contact_phone" {...register('contact_phone')} />
            </div>
            <div className="space-y-1.5 sm:col-span-2">
              <Label htmlFor="registered_address_line1">Address line 1</Label>
              <Input id="registered_address_line1" {...register('registered_address_line1')} />
            </div>
            <div className="space-y-1.5 sm:col-span-2">
              <Label htmlFor="registered_address_line2">Address line 2</Label>
              <Input id="registered_address_line2" {...register('registered_address_line2')} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="registered_city">City</Label>
              <Input id="registered_city" {...register('registered_city')} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="registered_state">State</Label>
              <Input id="registered_state" {...register('registered_state')} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="registered_postal_code">Postal code</Label>
              <Input id="registered_postal_code" {...register('registered_postal_code')} />
              {errors.registered_postal_code && (
                <p className="text-sm text-destructive">{errors.registered_postal_code.message}</p>
              )}
            </div>
            <div className="sm:col-span-2">
              <Button type="submit" size="sm" disabled={saving}>
                {saving && <Loader2 className="animate-spin" />} Save business profile
              </Button>
            </div>
          </form>
        )}
      </CardContent>
    </Card>
  );
}

/** Account management (Phase 2): own identity, email verification, password, and the
 * organisation's business profile (GST/address). Bank details and KYC documents are
 * out of scope here and arrive with seller verification (Phase 3). */
export default function AccountPage() {
  const orgs = useGetOrganizationsQuery();
  const myOrg = orgs.data?.results[0];

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Profile &amp; company</h1>
        <p className="text-sm text-muted-foreground">
          Manage your account and your organisation&apos;s business details.
        </p>
      </div>
      <EmailVerificationCard />
      <AccountDetailsCard />
      <ChangePasswordCard />
      {orgs.isLoading && <Skeleton className="h-40 w-full" />}
      {myOrg && <BusinessProfileCard orgId={myOrg.id} orgName={myOrg.name} />}
    </div>
  );
}
