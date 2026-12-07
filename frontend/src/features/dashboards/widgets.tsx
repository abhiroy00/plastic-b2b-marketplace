import type { LucideIcon } from 'lucide-react';
import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { humanize } from '@/lib/format';
import { cn } from '@/lib/utils';
import type { OrderStatus } from '@/types/api';

export function KpiTile({
  icon: Icon,
  label,
  value,
  hint,
  loading,
  tone = 'primary',
}: {
  icon: LucideIcon;
  label: string;
  value: ReactNode;
  hint?: ReactNode;
  loading?: boolean;
  tone?: 'primary' | 'cta' | 'success' | 'warning';
}) {
  const tones = {
    primary: 'bg-accent text-primary',
    cta: 'bg-orange-50 text-cta',
    success: 'bg-success-soft text-success',
    warning: 'bg-warning-soft text-warning',
  };
  return (
    <div className="rounded-xl border bg-card p-4 shadow-sm">
      <div className="flex items-start justify-between gap-2">
        <p className="text-sm text-muted-foreground">{label}</p>
        <span className={cn('rounded-lg p-2', tones[tone])}>
          <Icon className="size-4" aria-hidden="true" />
        </span>
      </div>
      {loading ? (
        <Skeleton className="mt-2 h-8 w-20" />
      ) : (
        <p className="mt-1 text-2xl font-bold">{value}</p>
      )}
      {hint && <p className="mt-1 text-xs text-muted-foreground">{hint}</p>}
    </div>
  );
}

export function Panel({
  title,
  description,
  action,
  children,
  className,
}: {
  title: string;
  description?: ReactNode;
  action?: { label: string; to: string };
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={cn('rounded-xl border bg-card shadow-sm', className)}>
      <header className="flex items-start justify-between gap-3 border-b px-5 py-4">
        <div>
          <h2 className="font-semibold">{title}</h2>
          {description && <p className="text-xs text-muted-foreground">{description}</p>}
        </div>
        {action && (
          <Link
            to={action.to}
            className="shrink-0 text-sm font-medium text-primary hover:underline"
          >
            {action.label}
          </Link>
        )}
      </header>
      <div className="p-5">{children}</div>
    </section>
  );
}

/** Uniform loading / error / empty handling for a dashboard panel body. */
export function PanelState({
  loading,
  error,
  empty,
  emptyText,
  onRetry,
  children,
}: {
  loading: boolean;
  error: boolean;
  empty: boolean;
  emptyText: string;
  onRetry: () => void;
  children: ReactNode;
}) {
  if (loading) {
    return (
      <div className="space-y-2" aria-busy="true">
        <Skeleton className="h-10" />
        <Skeleton className="h-10" />
      </div>
    );
  }
  if (error) {
    return (
      <div role="alert" className="text-sm">
        <p className="text-destructive">Couldn't load this section.</p>
        <Button variant="outline" size="sm" className="mt-2" onClick={onRetry}>
          Try again
        </Button>
      </div>
    );
  }
  if (empty) return <p className="py-4 text-center text-sm text-muted-foreground">{emptyText}</p>;
  return <>{children}</>;
}

const ORDER_TONE: Record<OrderStatus, 'success' | 'warning' | 'danger' | 'info' | 'neutral'> = {
  confirmed: 'info',
  payment_pending: 'warning',
  payment_failed: 'danger',
  processing: 'info',
  dispatched: 'info',
  in_transit: 'info',
  delivered: 'success',
  delivery_failed: 'danger',
  completed: 'success',
  cancelled: 'neutral',
};

export function OrderStatusBadge({ status }: { status: OrderStatus }) {
  return <Badge variant={ORDER_TONE[status]}>{humanize(status)}</Badge>;
}

export function PageTitle({
  title,
  subtitle,
  actions,
}: {
  title: string;
  subtitle?: ReactNode;
  actions?: ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-2xl font-bold">{title}</h1>
        {subtitle && <p className="text-sm text-muted-foreground">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </div>
  );
}
