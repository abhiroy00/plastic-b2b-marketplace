import { BRAND } from '@/brand';
import { cn } from '@/lib/utils';

/** PolyNexus mark: a rounded tile with three linked "granules", plus the wordmark. */
export function LogoMark({ className, tone = 'blue' }: { className?: string; tone?: Tone }) {
  return (
    <span
      className={cn(
        'inline-flex size-9 shrink-0 items-center justify-center rounded-lg',
        TONES[tone].tile,
        className,
      )}
      aria-hidden="true"
    >
      <svg viewBox="0 0 24 24" className="size-5" fill="none" stroke="currentColor" strokeWidth="2">
        <circle cx="8.5" cy="8.5" r="3.5" />
        <circle cx="15.5" cy="8.5" r="3.5" />
        <circle cx="12" cy="15" r="3.5" />
      </svg>
    </span>
  );
}

type Tone = 'blue' | 'teal' | 'purple' | 'white';

const TONES: Record<Tone, { tile: string; first: string; second: string }> = {
  blue: { tile: 'bg-[#1d4ed8] text-white', first: 'text-foreground', second: 'text-[#1d4ed8]' },
  teal: { tile: 'bg-teal-500 text-white', first: 'text-white', second: 'text-teal-300' },
  purple: { tile: 'bg-violet-500 text-white', first: 'text-white', second: 'text-violet-300' },
  white: { tile: 'bg-white text-[#1d4ed8]', first: 'text-white', second: 'text-white' },
};

export function Logo({
  className,
  light = false,
  tone,
}: {
  className?: string;
  /** Kept for existing callers: white wordmark on dark backgrounds. */
  light?: boolean;
  tone?: Tone;
}) {
  const t = tone ?? (light ? 'white' : 'blue');
  const [first, second] = BRAND.wordmark;
  return (
    <span className={cn('flex items-center gap-2.5', className)}>
      <LogoMark tone={t} />
      <span className="text-xl font-bold tracking-tight">
        <span className={TONES[t].first}>{first}</span>
        <span className={TONES[t].second}>{second}</span>
      </span>
    </span>
  );
}
