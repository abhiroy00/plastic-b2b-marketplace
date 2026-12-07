import { zodResolver } from '@hookform/resolvers/zod';
import { CheckCircle2, Loader2, Lock, ShieldCheck, UserRound, Users } from 'lucide-react';
import type { ReactNode } from 'react';
import { useForm, useWatch } from 'react-hook-form';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { z } from 'zod';
import {
  useGetStoreCategoriesQuery,
  useGetStoreGradeOffersQuery,
  useGetStoreGradeQuery,
  useGetStoreGradesQuery,
  useSubmitRequirementMutation,
} from '@/api/api';
import { PageLoader } from '@/components/PageLoader';
import { Alert } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Input, Label } from '@/components/ui/input';
import { useAuth } from '@/hooks/useAuth';
import { quantity, rupees } from '@/lib/format';
import { toKg } from '@/lib/quantity';
import { cn } from '@/lib/utils';
import type { PublicGrade, PublicOffer, Requirement, User } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';
import { RatingPill, SellerAvatar, StockBadge } from './parts';

const DECIMAL = /^\d+(\.\d{1,3})?$/;
const PRICE = /^\d+(\.\d{1,2})?$/;

const schema = z.object({
  category: z.string().min(1, 'Choose a material'),
  grade: z.string(),
  quantity: z
    .string()
    .min(1, 'Enter the quantity')
    .regex(DECIMAL, 'Enter a number, up to 3 decimals')
    .refine((v) => Number(v) > 0, 'Quantity must be more than zero'),
  unit: z.enum(['MT', 'kg']),
  delivery_city: z.string().trim().min(1, 'Enter the delivery city').max(100),
  delivery_state: z.string().trim().min(1, 'Enter the delivery state').max(100),
  target_price: z
    .string()
    .refine((v) => v === '' || PRICE.test(v), 'Enter a price like 98 or 98.50'),
  notes: z.string().max(1000, 'Keep notes under 1000 characters'),
});
type FormValues = z.infer<typeof schema>;

export default function PostRequirementPage() {
  const auth = useAuth();
  const location = useLocation();

  if (auth.status === 'loading') return <PageLoader />;
  if (auth.status !== 'authenticated') {
    return (
      <Gate
        icon={Lock}
        title="Sign in as a buyer to post a requirement"
        text="Browsing is open to everyone. To request quotations we need your buyer account - your phone and email are never shared with sellers."
      >
        <Button asChild>
          <Link to="/login" state={{ from: location.pathname + location.search }}>
            Sign in
          </Link>
        </Button>
        <Button asChild variant="outline">
          <Link to="/register">Create a buyer account</Link>
        </Button>
      </Gate>
    );
  }
  if (auth.user.role !== 'customer') {
    return (
      <Gate
        icon={UserRound}
        title="Requirements are posted from a buyer account"
        text={`You are signed in as ${auth.user.public_id}, which is not a buyer account.`}
      >
        <Button asChild variant="outline">
          <Link to="/materials">Back to materials</Link>
        </Button>
      </Gate>
    );
  }
  return <RequirementForm user={auth.user} />;
}

function Gate(props: { icon: typeof Lock; title: string; text: string; children: ReactNode }) {
  const Icon = props.icon;
  return (
    <div className="container-page py-16">
      <div className="mx-auto max-w-lg rounded-2xl border bg-card p-8 text-center shadow-sm">
        <Icon className="mx-auto size-10 text-primary" aria-hidden="true" />
        <h1 className="mt-3 text-2xl font-bold">{props.title}</h1>
        <p className="mt-2 text-sm text-muted-foreground">{props.text}</p>
        <div className="mt-6 flex justify-center gap-3">{props.children}</div>
      </div>
    </div>
  );
}

function RequirementForm({ user }: { user: User }) {
  const [params] = useSearchParams();
  const gradeId = params.get('grade') ?? '';
  const preGrade = useGetStoreGradeQuery(gradeId, { skip: !gradeId });
  const categories = useGetStoreCategoriesQuery();
  // The form's initial values (and its category options) must exist before it mounts.
  if ((gradeId && preGrade.isLoading) || categories.isLoading) return <PageLoader />;
  return <RequirementFormBody user={user} preGrade={preGrade.data} />;
}

function RequirementFormBody({ user, preGrade }: { user: User; preGrade?: PublicGrade }) {
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const gradeId = params.get('grade') ?? '';
  const listingId = params.get('listing') ?? '';
  const modeB = Boolean(listingId && gradeId);

  const offers = useGetStoreGradeOffersQuery({ id: gradeId, ordering: 'rating' }, { skip: !modeB });
  const offer = offers.data?.results.find((o) => o.id === listingId);
  const categories = useGetStoreCategoriesQuery();
  const [submit, { data: created, isLoading, error, reset }] = useSubmitRequirementMutation();

  const {
    register,
    handleSubmit,
    control,
    setValue,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    // Built once: the pre-selected grade is loaded before this form mounts, so a late
    // response can never reset the form (and wipe validation errors) under the user.
    defaultValues: {
      category: preGrade?.category ?? '',
      grade: preGrade?.id ?? '',
      quantity: '',
      unit: 'MT',
      delivery_city: '',
      delivery_state: '',
      target_price: '',
      notes: '',
    },
  });
  const categoryId = useWatch({ control, name: 'category' });
  const category = categories.data?.results.find((c) => c.id === categoryId);
  const grades = useGetStoreGradesQuery(
    { category: category?.slug, page_size: 100, ordering: 'sellers' },
    { skip: !category },
  );

  if (created)
    return (
      <Submitted requirement={created} sellerId={modeB ? offer?.seller_public_id : undefined} />
    );

  function setMode(next: 'A' | 'B') {
    const p = new URLSearchParams(params);
    if (next === 'A') p.delete('listing');
    setParams(p, { replace: true });
  }

  function onSubmit(v: FormValues) {
    reset();
    void submit({
      category: v.grade ? undefined : v.category,
      grade: v.grade || null,
      quantity_kg: toKg(v.quantity, v.unit),
      target_price_per_kg: v.target_price || null,
      delivery_city: v.delivery_city.trim(),
      delivery_state: v.delivery_state.trim(),
      notes: v.notes.trim(),
      ...(modeB ? { listing: listingId } : {}),
    });
  }

  const g = preGrade;
  const recipient = modeB ? (offer?.seller_public_id ?? 'the seller') : 'admin';

  return (
    <div className="container-page py-8">
      <ol aria-label="Progress" className="mb-6 flex items-center gap-3 text-sm">
        {['Requirement', 'Review', 'Submitted'].map((s, i) => (
          <li key={s} className="flex items-center gap-2">
            <span
              className={cn(
                'flex size-7 items-center justify-center rounded-full text-xs font-bold',
                i === 0 ? 'bg-primary text-primary-foreground' : 'bg-muted text-muted-foreground',
              )}
            >
              {i + 1}
            </span>
            <span className={i === 0 ? 'font-semibold' : 'text-muted-foreground'}>{s}</span>
            {i < 2 && <span className="h-px w-8 bg-border" aria-hidden="true" />}
          </li>
        ))}
      </ol>

      <div className="grid gap-6 lg:grid-cols-[1fr_22rem]">
        <form
          noValidate
          onSubmit={handleSubmit(onSubmit)}
          className="space-y-6 rounded-2xl border bg-card p-6 shadow-sm"
        >
          <div>
            <h1 className="text-2xl font-bold">Post your requirement</h1>
            <p className="text-sm text-muted-foreground">
              Tell us what you need. Choose how sellers should be selected.
            </p>
          </div>

          <div role="radiogroup" aria-label="Booking mode" className="grid gap-3 md:grid-cols-2">
            <ModeOption
              checked={!modeB}
              onSelect={() => setMode('A')}
              icon={Users}
              title="Mode A — Admin assigns sellers"
              text="Admin reviews your requirement and assigns one or more suitable sellers. Best when you want multiple quotes."
            />
            <ModeOption
              checked={modeB}
              onSelect={() => {
                if (!modeB) {
                  // Mode B needs a seller: pick one on the grade page's compare table.
                  void navigate(gradeId ? `/grades/${gradeId}#compare-sellers` : '/materials');
                }
              }}
              icon={UserRound}
              title="Mode B — Send to a seller I choose"
              text="Your request goes directly to the selected seller's dashboard. Admin monitors it."
            />
          </div>

          {modeB && <SelectedSeller offer={offer} loading={offers.isLoading} gradeId={gradeId} />}

          <fieldset className="space-y-4">
            <legend className="mb-2 font-semibold">Material details</legend>
            <div className="grid gap-4 md:grid-cols-2">
              <Field label="Material *" id="category" error={errors.category?.message}>
                <select
                  id="category"
                  disabled={modeB}
                  className="h-10 w-full rounded-md border border-input bg-card px-3 text-sm disabled:opacity-70"
                  {...register('category', {
                    onChange: () => setValue('grade', ''),
                  })}
                >
                  <option value="">Select material…</option>
                  {categories.data?.results.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </Field>
              <Field label="Grade / application" id="grade">
                <select
                  id="grade"
                  disabled={modeB || !category}
                  className="h-10 w-full rounded-md border border-input bg-card px-3 text-sm disabled:opacity-70"
                  {...register('grade')}
                >
                  <option value="">Any grade in this material</option>
                  {(grades.data?.results ?? (g ? [g] : [])).map((gr) => (
                    <option key={gr.id} value={gr.id}>
                      {gr.name}
                    </option>
                  ))}
                </select>
              </Field>
            </div>
          </fieldset>

          <fieldset className="space-y-4">
            <legend className="mb-2 font-semibold">Quantity & delivery</legend>
            <div className="grid gap-4 md:grid-cols-3">
              <Field label="Quantity *" id="quantity" error={errors.quantity?.message}>
                <div className="flex">
                  <Input
                    id="quantity"
                    inputMode="decimal"
                    className="rounded-r-none"
                    aria-invalid={!!errors.quantity}
                    {...register('quantity')}
                  />
                  <select
                    aria-label="Quantity unit"
                    className="rounded-r-md border border-l-0 border-input bg-muted px-2 text-sm"
                    {...register('unit')}
                  >
                    <option value="MT">MT</option>
                    <option value="kg">kg</option>
                  </select>
                </div>
              </Field>
              <Field
                label="Delivery city *"
                id="delivery_city"
                error={errors.delivery_city?.message}
              >
                <Input
                  id="delivery_city"
                  autoComplete="address-level2"
                  aria-invalid={!!errors.delivery_city}
                  {...register('delivery_city')}
                />
              </Field>
              <Field
                label="Delivery state *"
                id="delivery_state"
                error={errors.delivery_state?.message}
              >
                <Input
                  id="delivery_state"
                  autoComplete="address-level1"
                  aria-invalid={!!errors.delivery_state}
                  {...register('delivery_state')}
                />
              </Field>
              <Field
                label="Target price ₹/kg (optional)"
                id="target_price"
                error={errors.target_price?.message}
              >
                <Input
                  id="target_price"
                  inputMode="decimal"
                  aria-invalid={!!errors.target_price}
                  {...register('target_price')}
                />
              </Field>
            </div>
          </fieldset>

          <Field
            label={modeB ? `Notes for seller ${recipient}` : 'Notes for admin & sellers'}
            id="notes"
            error={errors.notes?.message}
          >
            <textarea
              id="notes"
              rows={4}
              placeholder="e.g. Need consistent MFI across lots. 25 kg bags. Unloading Mon–Sat, 9am–6pm."
              className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
              {...register('notes')}
            />
          </Field>

          {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}

          <div className="flex flex-wrap justify-end gap-3 border-t pt-4">
            <Button asChild variant="ghost">
              <Link to={g ? `/grades/${g.id}` : '/materials'}>Cancel</Link>
            </Button>
            <Button type="submit" variant="cta" disabled={isLoading || (modeB && !offer)}>
              {isLoading && <Loader2 className="animate-spin" />}
              {modeB ? `Send request to ${recipient} →` : 'Submit to admin →'}
            </Button>
          </div>
        </form>

        <aside className="space-y-4">
          {g && (
            <div className="rounded-2xl border bg-card p-5 shadow-sm">
              <p className="eyebrow">Your requirement</p>
              <p className="mt-2 font-semibold">{g.name}</p>
              {g.seller_count > 0 && (
                <p className="text-sm text-muted-foreground">
                  Market range {rupees(g.min_price)} – {rupees(g.max_price)}/kg · {g.seller_count}{' '}
                  seller{g.seller_count === 1 ? '' : 's'}
                </p>
              )}
            </div>
          )}
          <div className="rounded-2xl border bg-card p-5 shadow-sm">
            <p className="font-semibold">What happens next</p>
            <ol className="mt-3 space-y-3 text-sm">
              {(modeB
                ? [
                    `Request appears on ${recipient}'s dashboard`,
                    'Seller accepts, rejects or sends a quotation',
                    'Admin reviews the quote and can intervene or reassign',
                    'You approve the quote to confirm the order',
                  ]
                : [
                    'Admin reviews your requirement',
                    'Suitable sellers are assigned based on grade, stock, location & rating',
                    'Sellers accept and send quotations',
                    'You compare reviewed quotes and approve one',
                  ]
              ).map((t, i) => (
                <li key={t} className="flex gap-3">
                  <span className="flex size-6 shrink-0 items-center justify-center rounded-full bg-accent text-xs font-bold text-accent-foreground">
                    {i + 1}
                  </span>
                  {t}
                </li>
              ))}
            </ol>
          </div>
          <p className="flex gap-2 rounded-2xl border border-teal-200 bg-teal-50 p-4 text-sm text-teal-900">
            <ShieldCheck className="size-4 shrink-0 translate-y-0.5" aria-hidden="true" />
            <span>
              <strong>Privacy:</strong> sellers see you only as <strong>{user.public_id}</strong>.
              Your phone and email are never shared.
            </span>
          </p>
        </aside>
      </div>
    </div>
  );
}

function ModeOption(props: {
  checked: boolean;
  onSelect: () => void;
  icon: typeof Users;
  title: string;
  text: string;
}) {
  const Icon = props.icon;
  return (
    <button
      type="button"
      role="radio"
      aria-checked={props.checked}
      onClick={props.onSelect}
      className={cn(
        'rounded-xl border-2 p-4 text-left transition',
        props.checked ? 'border-primary bg-accent/60' : 'hover:border-input',
      )}
    >
      <Icon className="size-5 text-primary" aria-hidden="true" />
      <p className="mt-2 font-semibold">{props.title}</p>
      <p className="mt-1 text-xs text-muted-foreground">{props.text}</p>
    </button>
  );
}

function SelectedSeller({
  offer,
  loading,
  gradeId,
}: {
  offer: PublicOffer | undefined;
  loading: boolean;
  gradeId: string;
}) {
  if (loading) return <div className="h-16 animate-pulse rounded-xl bg-muted" />;
  if (!offer) {
    return (
      <Alert variant="destructive">
        This seller's offer is no longer available.{' '}
        <Link to={`/grades/${gradeId}#compare-sellers`} className="font-medium underline">
          Choose another seller
        </Link>
      </Alert>
    );
  }
  return (
    <div className="flex flex-wrap items-center gap-3 rounded-xl border bg-muted/50 p-3">
      <SellerAvatar id={offer.seller_public_id} />
      <div className="min-w-0 flex-1">
        <p className="font-semibold">
          {offer.seller_public_id} ·{' '}
          {[offer.seller_city, offer.seller_state].filter(Boolean).join(', ')}
        </p>
        <p className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
          <RatingPill value={offer.seller_rating} className="text-xs" />
          <StockBadge status={offer.stock_status} />
          Indicative {rupees(offer.price_per_kg)}/kg · MOQ {quantity(offer.moq_kg)}
        </p>
      </div>
      <Button asChild variant="outline" size="sm">
        <Link to={`/grades/${gradeId}#compare-sellers`}>Change seller</Link>
      </Button>
    </div>
  );
}

function Field(props: { label: string; id: string; error?: string; children: ReactNode }) {
  return (
    <div className="space-y-1.5">
      <Label htmlFor={props.id}>{props.label}</Label>
      {props.children}
      {props.error && (
        <p className="text-sm text-destructive" role="alert">
          {props.error}
        </p>
      )}
    </div>
  );
}

function Submitted({ requirement, sellerId }: { requirement: Requirement; sellerId?: string }) {
  return (
    <div className="container-page py-16">
      <div className="mx-auto max-w-lg rounded-2xl border bg-card p-8 text-center shadow-sm">
        <CheckCircle2 className="mx-auto size-12 text-success" aria-hidden="true" />
        <h1 className="mt-3 text-2xl font-bold">Requirement submitted</h1>
        <p className="mt-2 text-sm text-muted-foreground">
          Your request ID is <strong className="text-foreground">{requirement.public_id}</strong>.{' '}
          {sellerId
            ? `It is now on ${sellerId}'s dashboard; the admin team monitors it.`
            : 'Our admin team will assign suitable sellers and share reviewed quotations.'}
        </p>
        <p className="mt-1 text-sm text-muted-foreground">
          {requirement.grade_name || requirement.category_name} ·{' '}
          {quantity(requirement.quantity_kg)}
        </p>
        <div className="mt-6 flex justify-center gap-3">
          <Button asChild>
            <Link to="/customer/my-rfqs">Track my requirements</Link>
          </Button>
          <Button asChild variant="outline">
            <Link to="/materials">Keep browsing</Link>
          </Button>
        </div>
      </div>
    </div>
  );
}
