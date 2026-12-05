/**
 * Display formatting. Amounts arrive from the API as decimal strings and are only ever
 * formatted here - never used for arithmetic that is sent back to the server.
 */

const INR = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 0 });
const INR_2 = new Intl.NumberFormat('en-IN', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});
const NUM = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 });

function toNumber(value: string | number | null | undefined): number | null {
  if (value === null || value === undefined || value === '') return null;
  const n = typeof value === 'number' ? value : Number(value);
  return Number.isFinite(n) ? n : null;
}

/** ₹98 (whole rupees) - for per-kg prices. */
export function rupees(value: string | number | null | undefined): string {
  const n = toNumber(value);
  return n === null ? '—' : `₹${INR.format(n)}`;
}

/** ₹28,91,000.00 - Indian digit grouping for totals. */
export function rupeesExact(value: string | number | null | undefined): string {
  const n = toNumber(value);
  return n === null ? '—' : `₹${INR_2.format(n)}`;
}

/** ₹4.82 Cr / ₹7.23 L / ₹12,345 - compact Indian units for KPI tiles. */
export function rupeesCompact(value: string | number | null | undefined): string {
  const n = toNumber(value);
  if (n === null) return '—';
  if (Math.abs(n) >= 1e7) return `₹${(n / 1e7).toFixed(2)} Cr`;
  if (Math.abs(n) >= 1e5) return `₹${(n / 1e5).toFixed(2)} L`;
  return `₹${INR.format(n)}`;
}

/** 25 MT / 500 kg - quantities are stored in kg (D-15); show MT from one tonne up. */
export function quantity(kg: string | number | null | undefined): string {
  const n = toNumber(kg);
  if (n === null) return '—';
  if (n >= 1000) return `${NUM.format(n / 1000)} MT`;
  return `${NUM.format(n)} kg`;
}

export function rating(value: string | number | null | undefined): string | null {
  const n = toNumber(value);
  return n === null ? null : n.toFixed(1);
}

export function shortDate(iso: string | null | undefined): string {
  if (!iso) return '—';
  return new Date(iso).toLocaleDateString('en-IN', {
    day: '2-digit',
    month: 'short',
    timeZone: 'Asia/Kolkata',
  });
}

export function longDate(iso: string | null | undefined): string {
  if (!iso) return '—';
  return new Date(iso).toLocaleDateString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    timeZone: 'Asia/Kolkata',
  });
}

export function timeAgo(iso: string, now: Date = new Date()): string {
  const minutes = Math.round((now.getTime() - new Date(iso).getTime()) / 60000);
  if (minutes < 1) return 'just now';
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} hr${hours === 1 ? '' : 's'} ago`;
  const days = Math.round(hours / 24);
  if (days === 1) return 'Yesterday';
  return `${days} days ago`;
}

export function initials(text: string): string {
  const words = text
    .replace(/\(.*?\)/g, '')
    .trim()
    .split(/\s+/)
    .filter(Boolean);
  return ((words[0]?.[0] ?? '') + (words[1]?.[0] ?? '')).toUpperCase() || '?';
}

/** "in_transit" -> "In transit" */
export function humanize(value: string): string {
  const text = value.replace(/_/g, ' ');
  return text.charAt(0).toUpperCase() + text.slice(1);
}
