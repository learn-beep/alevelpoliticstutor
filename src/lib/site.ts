import site from '../data/site.json';
import board from '../data/board.json';

export const cropsOn = (import.meta.env.CROPS ?? process.env.CROPS ?? 'on') !== 'off';

export function waLink(context: string): string {
  return `https://wa.me/${site.whatsapp}?text=${encodeURIComponent(board.whatsapp)}`;
}

export function pageTitle(t: string): string {
  return `${t} | ${board.qual}`;
}
