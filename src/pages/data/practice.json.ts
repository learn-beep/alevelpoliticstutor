import { allQuestions, allTopics, board } from '../../lib/data';
export function GET() {
  const q = allQuestions.map((x) => ({
    id: x.id, t: x.topics, s: x.series, y: x.year, p: x.paper, l: x.level, q: x.question, m: x.marks, f: x.format, ao: x.aoText && x.aoText.replace(/=/g, ' ').replace(/,/g, ', '),
    c: x.crop, ms: x.msCrop, pid: x.paperId, sc: x.sectionLetter, n: x.number, ti: x.title, ch: x.choice, sam: x.sample ? 1 : 0, x: (x.fromMs && x.format === 'Extract question') || x.extractRemoved ? 1 : 0,
    e: ((t) => t && t.length > 280 ? t.slice(0, 277).replace(/\s+\S*$/, '') + '…' : t)(x.erText || ''),
  }));
  const topics = allTopics.map((t) => ({ slug: t.slug, name: t.name, group: t.group, parts: t.parts }));
  return new Response(JSON.stringify({ q, topics, levels: board.levels, bands: board.levelBands, mock: board.mock }), { headers: { 'Content-Type': 'application/json' } });
}
