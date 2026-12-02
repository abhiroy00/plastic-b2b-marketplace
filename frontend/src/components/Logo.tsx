import { cn } from '@/lib/utils';

export function Logo({ className, light = false }: { className?: string; light?: boolean }) {
  return (
    <div className={cn('flex items-center gap-2.5', className)}>
      <svg viewBox="0 0 32 32" className="size-8" aria-hidden="true">
        <rect width="32" height="32" rx="7" fill={light ? '#ffffff' : '#12295a'} />
        <path d="M8 20l8-12 8 12z" fill="#14b8a6" />
        <rect x="8" y="22" width="16" height="3" rx="1.5" fill={light ? '#12295a' : '#ffffff'} />
      </svg>
      <div className="leading-tight">
        <p className={cn('text-sm font-semibold', light && 'text-white')}>Plastic B2B</p>
        <p className={cn('text-xs', light ? 'text-white/70' : 'text-muted-foreground')}>
          Raw Material Marketplace
        </p>
      </div>
    </div>
  );
}
