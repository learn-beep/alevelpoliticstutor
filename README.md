# alevelpoliticstutor.com

Static Astro site for A-level Politics, deployed on Netlify. Two exam boards on one domain:

- **Pearson Edexcel** A Level 9PL0 and AS 8PL0 at the root (48 papers, 352 questions, 28 topics).
- **AQA** A-level 7152 under `/aqa/` (21 papers, 147 questions, 28 topics).

Built 25 November 2026 from the Law site (lawaleveltutor.com) with the `subject-revision-site` skill.

## Run locally
    npm install
    npm run dev        # http://localhost:4321 (Edexcel only)
    npm run build      # node scripts/build.mjs -> dist/ (241 pages: 138 Edexcel and shared, 103 AQA)

## Deploy
Push to `main` of the linked GitHub repository; Netlify builds with `npm run build` and publishes `dist/`.
Set `CROPS=off` in Netlify's environment to replace every exam-board crop with the question sentence and a link to the board's site.

## How the two boards are built
`scripts/build.mjs` builds the repo as it stands (Edexcel data in `src/data`), then builds a copy of `src/` with the files in `boards/aqa/` laid over `src/data` and moves the result under `dist/aqa/` with its internal links prefixed. Shared pages (tutors, about, privacy, terms, report, thank-you, 404) come from the Edexcel build only, so they are written for both boards. One sitemap covers everything.

The pages are the same for both boards. **Everything that differs is in `board.json`** (`src/data/board.json` for Edexcel, `boards/aqa/board.json` for AQA): names and codes, the topic groups and where each is examined, the question types and their notes, the papers and rubrics, the levels of response used for self-marking, the shapes of the mock papers, the grade-calculator settings and the notes about gaps. `boards/aqa/replace.json` only renames the browser storage keys (`malt-` to `malt-aqa-`) so the two sections keep separate scores and ticks.

## Data
    python3 scripts/export.py --board edexcel --bank "<Dropbox\Teaching\Politics\Edexcel\Question Bank>" [--images]
    python3 scripts/export.py --board aqa     --bank "<Dropbox\Teaching\Politics\AQA\Question Bank>"     [--images]

Reads the bank export (`data\index.js`, `data\img\*.js`) and writes `questions.json`, `papers.json`, `topics.json`, `spec.json`, `weighting.json` (to `src/data` or `boards/aqa/data`) and, with `--images`, lossless WebP crops under `public/img/<paper>/` (Edexcel, 1,000 crops) or `public/img/aqa/<paper>/` (AQA, 378 crops); 90 MB in all. `--only <paper id>` rewrites the data files with a single paper: always follow it with the full run.

What the export does beyond copying:
- **Topics** are set in the script (`EDEXCEL`, `AQA`). Edexcel: one topic per specification section, with each political idea's three sections (ideas, tensions, thinkers) merged into one topic. AQA: one per section, with the six comparative sections merged into "Comparing the UK and USA" and the three comparative theories kept as their own topic.
- A question on the comparative sections (Edexcel USA.6 and GLO.6, AQA 3.2.2) also appears under the topics of its context tags, so a US and UK rights comparison shows on the Supreme Court page too.
- **Section letters** for Edexcel come from the paper's fixed shape, because the bank's section note is blank on some papers. The bank's "choose between Q1(\1), Q1(\1)" note is rebuilt as "Answer 1(a) or 1(b)".
- **Title** is the question sentence without the source or extract and without the standing instructions.
- Notes that only make sense with the PDFs (page numbers of candidate scripts) are dropped.
- AQA June 2025 Paper 1 (not published by AQA) is flagged `fromMs`; extracts AQA leaves out are flagged `extractRemoved`. Neither kind of extract question is used in a mock or as question of the day.

`python3 scripts/make_decks.py` writes the key-term decks for both boards (8 decks, 80 cards each, all `"checked": false`).

## Facts used, and where from (checked 25 November 2026)
- **Exam dates, summer 2027.** Edexcel: 9PL0/01 Wed 12 May am, 9PL0/02 Mon 24 May pm, 9PL0/3A and 3B Tue 15 June pm; 8PL0/01 Wed 12 May am, 8PL0/02 Thu 20 May am (Pearson's FINAL GCE timetable, read from a school's copy of Pearson's PDF). AQA: 7152/1 Wed 12 May am, 7152/2 Mon 24 May pm, 7152/3 Tue 15 June pm (AQA's May/June 2027 timetable PDF).
- **Grade boundaries.** Edexcel A level (both routes) and AS for June 2024, 2025 and 2026 from Pearson's own boundary PDFs; 2019, 2022 and 2023 not added (not checked). AQA June 2026 from AQA's PDF; June 2019 to June 2025 as compiled by Save My Exams, **not yet checked against AQA's PDFs** (the page says so).
- **Specification.** Edexcel: Pearson amended the specification for first teaching September 2026 (A level Issue 4, AS Issue 3); first A-level exams on it are summer 2028, so 2027 candidates are on the earlier issue. The bank and checklist use Issue 4 and the checklist says so. AQA: version 1.3 (August 2026), no change of content.
- **Levels of response** used for self-marking (`levels` in each `board.json`) are from the mark schemes: Edexcel 30 marks in five levels of six, 24 marks 1–4/5–9/10–14/15–19/20–24, 12 marks in four levels of three, AS 10 marks 1–3/4–7/8–10; AQA 25 marks in five levels of five, 9 marks in three levels of three.

## Content that needs a Politics tutor's check
- The 16 key-term decks (`src/data/decks/`, `boards/aqa/decks/`).
- The question-type notes and the level summary on the essays page (`types` and `essayLevelNote` in each `board.json`).
- The topic tags (made with the banks; only the pilot papers were checked closely).

## Tutor
`src/data/tutors.json` is empty, so the tutor page and lead block show the generic version ("A-level Politics tutoring", "Fee on enquiry"). To name a tutor, add one record: `slug`, `name`, `title`, `photo` (or null), `bio` (list of paragraphs), `offers` (list), `reviews` (list), `reviewSource`, `fee`, `pronoun`.

## Tests
`python3 scripts/test_site.py` (Playwright) drives 60 pages and every tool on both boards at 390 px against `dist/` served on port 8765 (`cd dist && python3 -m http.server 8765`).

## Known gaps
- Edexcel: no examiners' reports for the sample papers or the October 2020 AS papers (Pearson published none). June 2026 to add when Pearson releases it.
- AQA: June 2025 Paper 1 question paper unpublished; no reports for November 2020, November 2021 or the specimens; nothing before November 2020; no AS. June 2026 to add when AQA publishes it.
