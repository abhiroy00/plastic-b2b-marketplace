/** Exact decimal-string conversion (no floating point): "2.5" MT -> "2500" kg. */
export function toKg(value: string, unit: 'MT' | 'kg'): string {
  if (unit === 'kg') return value;
  const [whole = '0', frac = ''] = value.split('.');
  const shifted = `${whole}${frac.padEnd(3, '0').slice(0, 3)}`.replace(/^0+(?=\d)/, '');
  return shifted;
}
