import questions from '../data/questions.json';
import papers from '../data/papers.json';
import topics from '../data/topics.json';
import boardJson from '../data/board.json';

export type Q = (typeof questions)[number];
export type Paper = (typeof papers)[number];
export type Topic = (typeof topics)[number];

/** Everything that differs between the exam boards lives in src/data/board.json (boards/aqa/board.json for the AQA build). */
export const board: any = boardJson;
export const allQuestions: Q[] = questions as Q[];
export const everyQuestion: Q[] = allQuestions;
export const allPapers: Paper[] = papers as Paper[];
export const allTopics: Topic[] = topics as Topic[];

export const byId = new Map(allQuestions.map((q) => [q.id, q]));
export const topicByslug = new Map(allTopics.map((t) => [t.slug, t]));
const paperOrder = (q: Q) => (q.level === 'AS' ? 'Z' : '') + q.paper;
export const byRecency = (a: Q, b: Q) => (a.sample ? 1 : 0) - (b.sample ? 1 : 0) || b.year - a.year || paperOrder(a).localeCompare(paperOrder(b)) || a.number - b.number || a.question.localeCompare(b.question);

export function questionsForTopic(slug: string): Q[] {
  return allQuestions.filter((q) => q.topics.includes(slug)).sort(byRecency);
}

export const MATERIALS: string = board.materialsUrl;
export const FIRST_SERIES: string = board.firstSeries;
export const satPapers = allPapers.filter((p) => p.kind === 'exam');
export const LATEST: string = [...satPapers].sort((a, b) => b.year - a.year)[0].series;
export const yearOf = (series: string) => series.split(' ').pop();

/** Where a topic sits: [group, short badge label, badge colour, motif, where it is examined]. */
export const GROUPS: [string, string, number, string, string][] = board.groups;
export function groupInfo(group: string) {
  const g = GROUPS.find((x) => x[0] === group) || GROUPS[0];
  return { group: g[0], short: g[1], badge: g[2], motif: g[3], where: g[4], area: g[0] };
}
export const TYPES: { slug: string; format: string; chip: string; title: string; intro: string }[] = board.types;
export const typeOf = (format: string) => TYPES.find((t) => t.format === format);

/** The question sentence of a question (the source or extract and the standing instructions are left out). */
export function essayTitle(q: { title?: string; text?: string }): string {
  return (q.title || q.text || '').replace(/\s+/g, ' ').trim();
}
/** "A-level Paper 1" / "AS Paper 2". */
export function paperLabel(q: { level: string; paper: string }): string {
  return `${q.level === 'AS' ? 'AS' : 'A-level'} ${q.paper}`;
}
export const paperInfo = (level: string, paper: string) => board.papers.find((p: any) => p.level === level && p.paper === paper);
