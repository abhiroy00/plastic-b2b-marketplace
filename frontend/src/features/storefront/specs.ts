import type { PublicGrade } from '@/types/api';

/** The first one or two specifications, e.g. "MFI 11 g/10 min". */
export function keySpecs(grade: PublicGrade, max = 1): string[] {
  return grade.specifications.slice(0, max).map((s) => {
    const raw = s.value_number ?? s.value_text;
    const value = s.value_number ? String(Number(s.value_number)) : raw;
    return `${s.name} ${value}${s.unit ? ` ${s.unit}` : ''}`;
  });
}
