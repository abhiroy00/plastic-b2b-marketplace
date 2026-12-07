/**
 * Illustrative product photos for catalog cards. Categories and grades are data
 * (never hard-coded), so a photo is *chosen* from the name: a few keywords pick a
 * matching look (black, colourful, recycled), anything else gets a stable natural
 * granule photo derived from a hash of its ID. Admin-uploaded photos can replace this
 * later without touching the pages.
 */
import granules01 from '@/assets/materials/granules-01.jpg';
import granules02 from '@/assets/materials/granules-02.jpg';
import granules03 from '@/assets/materials/granules-03.jpg';
import granules04 from '@/assets/materials/granules-04.jpg';
import granules05 from '@/assets/materials/granules-05.jpg';
import granules06 from '@/assets/materials/granules-06.jpg';
import granulesDark from '@/assets/materials/granules-07.jpg';
import granulesColour from '@/assets/materials/granules-08.jpg';
import granules09 from '@/assets/materials/granules-09.jpg';
import granules10 from '@/assets/materials/granules-10.jpg';
import granules11 from '@/assets/materials/granules-11.jpg';
import granules12 from '@/assets/materials/granules-12.jpg';
import granules13 from '@/assets/materials/granules-13.jpg';
import granulesMixed from '@/assets/materials/granules-14.jpg';
import hero from '@/assets/materials/hero.jpg';

const NATURAL = [
  granules01,
  granules02,
  granules03,
  granules04,
  granules05,
  granules06,
  granules09,
  granules10,
  granules11,
  granules12,
  granules13,
];

export const HERO_IMAGE = hero;
export const COLOUR_IMAGE = granulesColour;
export const NATURAL_IMAGES = NATURAL;

function hash(text: string): number {
  let h = 0;
  for (let i = 0; i < text.length; i++) h = (h * 31 + text.charCodeAt(i)) | 0;
  return Math.abs(h);
}

export function materialImage(name: string, key: string = name): string {
  const n = name.toLowerCase();
  if (/(colou?r|masterbatch)/.test(n) && !/black|white/.test(n)) return granulesColour;
  if (/(black|carbon|polycarbonate|engineering|nylon|pbt)/.test(n)) return granulesDark;
  if (/recycl/.test(n)) return granulesMixed;
  return NATURAL[hash(key) % NATURAL.length]!;
}
