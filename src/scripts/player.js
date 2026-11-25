// Shared client code for the practice player, mock builder, essays and question of the day (A-level Politics, either board).
import { iconSvg } from '../lib/icons.js';
export const SCORES_KEY = 'malt-scores';
let BANK = null;
export async function loadBank() { if (!BANK) { const r = await fetch('/data/practice.json'); BANK = await r.json(); } return BANK; }
export function loadScores() { try { return JSON.parse(localStorage.getItem(SCORES_KEY) || '{}'); } catch { return {}; } }
export function saveScore(topics, earned, total, id) {
  const s = loadScores();
  for (const t of topics) { const row = s[t] || { earned: 0, total: 0, n: 0, ids: [] }; if (row.ids.includes(id)) continue; row.earned += earned; row.total += total; row.n += 1; row.ids.push(id); s[t] = row; }
  try { localStorage.setItem(SCORES_KEY, JSON.stringify(s)); } catch {}
  return s;
}
export function clearScores() { try { localStorage.removeItem(SCORES_KEY); } catch {} }
export function shuffle(a) { for (let k = a.length - 1; k > 0; k--) { const j = Math.floor(Math.random() * (k + 1)); [a[k], a[j]] = [a[j], a[k]]; } return a; }
export function esc(s) { return String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); }

/** The mark saved for each level of a question: the board's level bands are in board.json (`levels`), keyed "level|marks".
 *  Each figure is a mark from the upper half of that level's band. */
export function levelMarks(q) {
  const L = (BANK && BANK.levels) || {};
  return L[`${q.l}|${q.m}`] || L[`A level|${q.m}`] || [Math.round(q.m * 0.25), Math.round(q.m * 0.55), Math.round(q.m * 0.85)];
}

/** Question card. opts.mark adds self-marking by level of response. */
export function card(q, opts = {}) {
  const el = document.createElement('article');
  el.className = 'qcard'; el.dataset.id = q.id;
  const levels = levelMarks(q);
  const bands = BANK && BANK.bands && BANK.bands[String(q.m)];
  el.innerHTML = `
    <div class="meta"><strong>${esc(q.s)} · ${q.l === 'AS' ? 'AS ' : ''}${esc(q.p)} · Q${esc(q.q)}</strong><span>${q.m} marks</span>${q.ao ? `<span>${esc(q.ao)}</span>` : ''}${q.f ? `<span>${esc(q.f)}</span>` : ''}</div>
    ${q.c ? `<img class="crop" src="${q.c}" alt="${esc(q.ti || `Question ${q.q}`)}" decoding="async">` : `<p class="qtext">${esc(q.ti)}</p>`}
    <div class="actions">
      ${q.ms ? `<button class="btn" type="button" data-reveal="ms" aria-expanded="false">${iconSvg('check')}Mark scheme</button>` : ''}
      ${q.e ? `<button class="btn" type="button" data-reveal="er" aria-expanded="false">${iconSvg('comment')}Examiner's comment</button>` : ''}
    </div>
    ${q.ms ? `<div class="reveal" data-panel="ms" hidden><h4>Mark scheme</h4><div class="ms-wrap"><img class="crop" data-src="${q.ms}" alt="Mark scheme" decoding="async"></div>
      ${opts.mark ? `<div class="markrow"><span>Level you'd award:</span>${levels.map((mk, i) => `<button class="chip" type="button" data-mark="${mk}">Level ${i + 1} (≈${mk})</button>`).join('')}<button class="chip" type="button" data-mark="0">0</button></div>${bands ? `<p class="muted small-text" style="padding:0 .9rem .6rem">For ${q.m} marks, ${esc(bands)}.</p>` : ''}` : ''}</div>` : ''}
    ${q.e ? `<div class="reveal" data-panel="er" hidden><h4>Examiner's comment</h4><p>${esc(q.e)}${q.e.endsWith('…') ? ` <a href="/questions/${q.t[0]}/#${q.id}">Read the full comment</a>` : ''}</p></div>` : ''}`;
  el.querySelectorAll('[data-reveal]').forEach((btn) => btn.addEventListener('click', () => {
    const panel = el.querySelector(`[data-panel="${btn.dataset.reveal}"]`);
    const img = panel.querySelector('img[data-src]'); if (img) { img.src = img.dataset.src; img.removeAttribute('data-src'); }
    const open = panel.hasAttribute('hidden'); panel.toggleAttribute('hidden', !open); btn.setAttribute('aria-expanded', String(open));
  }));
  el.querySelectorAll('[data-mark]').forEach((b) => b.addEventListener('click', () => {
    el.querySelectorAll('[data-mark]').forEach((x) => x.setAttribute('aria-pressed', 'false')); b.setAttribute('aria-pressed', 'true');
    opts.onMark && opts.onMark(Number(b.dataset.mark));
  }));
  return el;
}
export function fmtTime(s) { const m = Math.floor(s / 60), r = s % 60; return `${m}:${String(r).padStart(2, '0')}`; }
