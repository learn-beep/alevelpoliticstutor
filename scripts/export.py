#!/usr/bin/env python3
"""
Politics export: question bank app export (data/index.js + data/img/*.js) -> site data files, for either board.

    python3 scripts/export.py --board edexcel --bank "<Politics\\Edexcel\\Question Bank>" [--images]
    python3 scripts/export.py --board aqa     --bank "<Politics\\AQA\\Question Bank>"     [--images]

Edexcel is the root site: data go to src/data, crops to public/img/<bundle>/.
AQA is the /aqa/ section: data go to boards/aqa/data, crops to public/img/aqa/<bundle>/.
Crops are written as lossless WebP (the bank's PNGs are few-colour scans: lossless is a third of the size of quality 72).
"""
import argparse, base64, io, json, pathlib, re
from collections import defaultdict

# slug, name, group, [spec section codes]
EDEXCEL = [
    ("democracy-and-participation", "Democracy and participation", "UK politics", ["UKP.1"]),
    ("political-parties", "Political parties", "UK politics", ["UKP.2"]),
    ("electoral-systems", "Electoral systems", "UK politics", ["UKP.3"]),
    ("voting-behaviour-and-the-media", "Voting behaviour and the media", "UK politics", ["UKP.4"]),
    ("conservatism", "Conservatism", "Core political ideas", ["CI.Con1", "CI.Con2", "CI.Con3"]),
    ("liberalism", "Liberalism", "Core political ideas", ["CI.Lib1", "CI.Lib2", "CI.Lib3"]),
    ("socialism", "Socialism", "Core political ideas", ["CI.Soc1", "CI.Soc2", "CI.Soc3"]),
    ("uk-constitution", "The constitution", "UK government", ["UKG.1"]),
    ("parliament", "Parliament", "UK government", ["UKG.2"]),
    ("prime-minister-and-executive", "Prime Minister and executive", "UK government", ["UKG.3"]),
    ("relations-between-the-branches", "Relations between the branches", "UK government", ["UKG.4"]),
    ("anarchism", "Anarchism", "Non-core political ideas", ["NCI.Ana1", "NCI.Ana2", "NCI.Ana3"]),
    ("ecologism", "Ecologism", "Non-core political ideas", ["NCI.Eco1", "NCI.Eco2", "NCI.Eco3"]),
    ("feminism", "Feminism", "Non-core political ideas", ["NCI.Fem1", "NCI.Fem2", "NCI.Fem3"]),
    ("multiculturalism", "Multiculturalism", "Non-core political ideas", ["NCI.Mul1", "NCI.Mul2", "NCI.Mul3"]),
    ("nationalism", "Nationalism", "Non-core political ideas", ["NCI.Nat1", "NCI.Nat2", "NCI.Nat3"]),
    ("us-constitution-and-federalism", "US Constitution and federalism", "USA", ["USA.1"]),
    ("us-congress", "US Congress", "USA", ["USA.2"]),
    ("us-presidency", "US presidency", "USA", ["USA.3"]),
    ("us-supreme-court-and-civil-rights", "US Supreme Court and civil rights", "USA", ["USA.4"]),
    ("us-democracy-and-participation", "US democracy and participation", "USA", ["USA.5"]),
    ("comparing-the-usa-and-uk", "Comparing the USA and UK", "USA", ["USA.6"]),
    ("the-state-and-globalisation", "The state and globalisation", "Global politics", ["GLO.1"]),
    ("global-governance-political-and-economic", "Global governance: political and economic", "Global politics", ["GLO.2"]),
    ("global-governance-human-rights-and-environmental", "Global governance: human rights and environmental", "Global politics", ["GLO.3"]),
    ("power-and-developments", "Power and developments", "Global politics", ["GLO.4"]),
    ("regionalism-and-the-eu", "Regionalism and the European Union", "Global politics", ["GLO.5"]),
    ("realism-and-liberalism", "Comparative theories: realism and liberalism", "Global politics", ["GLO.6"]),
]
AQA = [
    ("british-constitution", "The British constitution", "UK government", ["3.1.1.1"]),
    ("parliament", "Parliament", "UK government", ["3.1.1.2"]),
    ("prime-minister-and-cabinet", "The Prime Minister and cabinet", "UK government", ["3.1.1.3"]),
    ("judiciary", "The judiciary", "UK government", ["3.1.1.4"]),
    ("devolution", "Devolution", "UK government", ["3.1.1.5"]),
    ("democracy-and-participation", "Democracy and participation", "UK politics", ["3.1.2.1"]),
    ("elections-and-referendums", "Elections and referendums", "UK politics", ["3.1.2.2"]),
    ("political-parties", "Political parties", "UK politics", ["3.1.2.3"]),
    ("pressure-groups", "Pressure groups", "UK politics", ["3.1.2.4"]),
    ("european-union", "The European Union", "UK politics", ["3.1.2.5"]),
    ("us-constitution", "The US Constitution", "US government and politics", ["3.2.1.1"]),
    ("congress", "Congress", "US government and politics", ["3.2.1.2"]),
    ("president", "The President", "US government and politics", ["3.2.1.3"]),
    ("us-supreme-court", "The US Supreme Court", "US government and politics", ["3.2.1.4"]),
    ("us-elections-and-direct-democracy", "US elections and direct democracy", "US government and politics", ["3.2.1.5"]),
    ("us-political-parties", "US political parties", "US government and politics", ["3.2.1.6"]),
    ("us-pressure-groups", "US pressure groups", "US government and politics", ["3.2.1.7"]),
    ("us-civil-rights", "US civil rights", "US government and politics", ["3.2.1.8"]),
    ("comparative-theories", "Comparative theories: structural, rational and cultural", "Comparative politics", ["3.2.2.0"]),
    ("comparing-the-uk-and-usa", "Comparing the UK and USA", "Comparative politics", ["3.2.2.1", "3.2.2.2", "3.2.2.3", "3.2.2.4", "3.2.2.5", "3.2.2.6"]),
    ("liberalism", "Liberalism", "Core ideologies", ["3.3.1.1"]),
    ("conservatism", "Conservatism", "Core ideologies", ["3.3.1.2"]),
    ("socialism", "Socialism", "Core ideologies", ["3.3.1.3"]),
    ("nationalism", "Nationalism", "Other ideologies", ["3.3.2.1"]),
    ("feminism", "Feminism", "Other ideologies", ["3.3.2.2"]),
    ("multiculturalism", "Multiculturalism", "Other ideologies", ["3.3.2.3"]),
    ("anarchism", "Anarchism", "Other ideologies", ["3.3.2.4"]),
    ("ecologism", "Ecologism", "Other ideologies", ["3.3.2.5"]),
]
# sections whose questions also sit under the topics of their context tags (the comparison questions draw on a US or global topic)
ALSO_CONTEXT = {"edexcel": {"USA.6", "GLO.6"}, "aqa": {"3.2.2.0", "3.2.2.1", "3.2.2.2", "3.2.2.3", "3.2.2.4", "3.2.2.5", "3.2.2.6"}}
FMT = {"Describe (10 marks)": "Describe", "Source question": "Source question", "Essay": "Essay", "Political ideas essay": "Political ideas essay",
       "Comparative question (12 marks)": "Comparative question", "Short question (9 marks)": "Short question", "Extract question": "Extract question"}
DROP_NOTE = re.compile(r"^(Source question|Comparative|Specimen paper|Sample (assessment|paper)|Candidate answers with examiner comments|Extract question: compare)", re.I)
BOILER = re.compile(r"\s+(In your response you must|You must consider|You must use appropriate thinkers|In your answer,? you (must|should)|You will not (gain|be rewarded)).*$", re.S)

def title_of(text):
    """The question sentence, without the source or extract and without the standing instructions."""
    t = (text or "").replace("‑", "-").strip()
    hits = list(re.finditer(r"Using (?:the |both |[Ss]ource|[Ss]ources)|Analyse, evaluate and compare", t))
    if hits: t = t[hits[-1].start():]
    else: t = [x.strip() for x in t.split("\n") if x.strip()][-1] if t else ""
    t = BOILER.sub("", " ".join(t.split()))
    t = re.sub(r"^([A-Z][a-z]+)\s+(?=[‘'])", "", t)   # AQA Paper 3 prints the ideology before the quotation
    return t.strip()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--board", required=True, choices=["edexcel", "aqa"]); ap.add_argument("--bank", required=True)
    ap.add_argument("--images", action="store_true"); ap.add_argument("--only")
    a = ap.parse_args()
    root = pathlib.Path(__file__).resolve().parent.parent
    edx = a.board == "edexcel"
    out = root / ("src/data" if edx else "boards/aqa/data"); out.mkdir(parents=True, exist_ok=True)
    img_url = "/img/" if edx else "/img/aqa/"
    img_out = root / "public" / img_url.strip("/")
    topics_def = EDEXCEL if edx else AQA
    bank = pathlib.Path(a.bank)
    js = (bank / "data" / "index.js").read_text(encoding="utf-8"); assert js.startswith("window.QB="), "unexpected index.js"
    QB = json.loads(js[len("window.QB="):].rstrip(";\n"))
    papers = {p["id"]: p for p in QB["papers"]}
    sec_of = {st["id"]: s["code"] for s in QB["spec"] for st in s["st"]}
    sec = {s["code"]: s for s in QB["spec"]}
    slug_of_sec = {c: t[0] for t in topics_def for c in t[3]}
    assert set(slug_of_sec) == {s["code"] for s in QB["spec"] if s["st"]}, "a spec section has no topic"
    al_only = {st["id"]: bool(s.get("al")) for s in QB["spec"] for st in s["st"]}
    has_as = any(p["qual"] == "AS" for p in QB["papers"])

    def pname(p):
        return f"Paper {p['pcode'].lstrip('0')}"

    # siblings for the choice line
    by_paper = defaultdict(list)
    for q in QB["q"]: by_paper[q["p"]].append(q)

    def sec_letter(q):
        if edx:   # the bank's section line is blank on some papers, so the letter comes from the paper's fixed shape
            p = papers[q["p"]]; n = int(re.match(r"0*(\d+)", q["L"]).group(1))
            if p["qual"] == "AS": return "A" if n == 1 else "B" if n <= 3 else "C"
            if p["pcode"].startswith("3"): return "ABC"[min(n, 3) - 1]
            return "A" if n <= 2 else "B"
        m = next((re.match(r"Section\s+([A-C])", x) for x in q.get("mc") or [] if str(x).startswith("Section")), None)
        return m.group(1) if m else ""

    def choice_line(q):
        if "optional" not in (q.get("fl") or []): return ""
        num = re.match(r"0*(\d+)", q["L"]).group(1); L = sec_letter(q)
        if edx:
            sibs = [x["L"] for x in by_paper[q["p"]] if re.match(r"0*(\d+)", x["L"]).group(1) == num]
            p = papers[q["p"]]
            if len(sibs) == 3: return "Answer two of " + ", ".join(sibs[:-1]) + " and " + sibs[-1]
            if p["pcode"] == "02" and p["qual"] != "AS" and L == "B": return f"Answer {sibs[0]} or {sibs[-1]} if this is the non-core idea you studied"
            return f"Answer {sibs[0]} or {sibs[-1]}"
        sibs = [x["L"] for x in by_paper[q["p"]] if sec_letter(x) == L and "optional" in (x.get("fl") or [])]
        if len(sibs) > 2: return "Answer the question on the ideology you studied"
        return "Answer one of Q" + " or Q".join(x.lstrip("0") for x in sibs)

    questions, per_paper, weighting = [], defaultdict(list), defaultdict(lambda: defaultdict(float))
    tc = defaultdict(lambda: {"parts": 0, "marks": 0, "papers": set(), "levels": set(), "essays": 0, "types": defaultdict(int)})
    for q in QB["q"]:
        p = papers[q["p"]]
        bundle = p["id"]
        if a.only and bundle != a.only: continue
        A = [s for s, r in q["st"] if r == "A"]; C = [s for s, r in q["st"] if r == "C"]
        slugs = [slug_of_sec[sec_of[s]] for s in (A or C)]
        if A and all(sec_of[s] in ALSO_CONTEXT[a.board] for s in A):
            slugs += [slug_of_sec[sec_of[s]] for s in C]
        slugs = list(dict.fromkeys(slugs))
        flags = q.get("fl") or []
        level = "AS" if p["qual"] == "AS" else "A level"
        fmt = FMT.get(q["fmt"], q["fmt"])
        section, ao_marks, notes = "", None, []
        for m in q.get("mc") or []:
            m = str(m)
            if m.startswith("Marks:"): ao_marks = ",".join(f"{x}={n}" for x, n in re.findall(r"(AO\d)\s+(\d+)", m))
            elif m.startswith("Section"): section = re.sub(r"\s*\(choose.*$", "", m).strip()
            elif not DROP_NOTE.match(m): notes.append(m)
        if "qp_from_ms" in flags: notes.append("AQA has not published this question paper, so the question is shown as AQA reprints it in the mark scheme.")
        stitle = section.split(":", 1)[1].strip() if ":" in section else ""
        if stitle.isupper() or stitle.islower(): stitle = stitle.capitalize()
        stitle = re.sub(r"\b(uk|us)\b", lambda m: m.group(1).upper(), stitle, flags=re.I)
        qlabel = q["L"].lstrip("0") if not edx else q["L"]
        focus = notes[0] if notes else ""
        rec = {"id": q["id"], "paperId": p["id"], "bundle": bundle, "series": p["series"], "year": p["year"], "spec": p["spec"],
               "paper": pname(p), "paperName": p.get("name"), "question": qlabel, "number": int(re.match(r"\d+", qlabel).group(0)),
               "section": f"Section {sec_letter(q)}" if sec_letter(q) else "", "sectionTitle": stitle, "sectionLetter": sec_letter(q),
               "choice": choice_line(q), "optional": "optional" in flags, "popular": next((n.split(" (")[0] for n in notes if n.startswith(("Popular choice", "Less popular choice"))), ""),
               "title": title_of(q.get("qt", "")), "focus": focus, "hasSource": "has_scenario" in flags,
               "fromMs": "qp_from_ms" in flags, "extractRemoved": "figure_removed_copyright" in flags,
               "marks": q["m"], "level": level, "difficulty": None,
               "topics": slugs, "statements": A, "context": C,
               "ao": q.get("ao"), "aoText": ao_marks, "format": fmt, "commands": q.get("cmd", []),
               "mistakes": notes, "text": q.get("qt", ""), "erText": q.get("et") or "",
               "stemCrop": None,
               "crop": f"{img_url}{bundle}/{pathlib.Path(q['qi']).stem}.webp" if q.get("qi") else None,
               "msCrop": f"{img_url}{bundle}/{pathlib.Path(q['mi']).stem}.webp" if q.get("mi") else None,
               "erCrop": f"{img_url}{bundle}/{pathlib.Path(q['ei']).stem}.webp" if q.get("ei") else None,
               "notCurrentSpec": False, "mcqAnswers": None, "sample": p.get("src") != "exam"}
        questions.append(rec); per_paper[p["id"]].append(rec["id"])
        for s in slugs:
            t = tc[s]; t["parts"] += 1; t["marks"] += q["m"]; t["papers"].add(f"{'AS ' if level == 'AS' else ''}{rec['paper']}"); t["levels"].add(level); t["types"][fmt] += 1
            if q["m"] >= 24: t["essays"] += 1
        prim = list(dict.fromkeys(slug_of_sec[sec_of[s]] for s in A)) or slugs[:1]
        for s in prim: weighting[p["id"]][s] += q["m"] / len(prim)
    (out / "questions.json").write_text(json.dumps(questions, ensure_ascii=False), encoding="utf-8")

    paper_recs = []
    for pid, p in papers.items():
        if a.only and not per_paper.get(pid): continue
        sample = p.get("src") != "exam"
        series = "Sample paper" if (sample and edx) else "Specimen paper" if sample else p["series"]
        paper_recs.append({"id": pid, "bundle": pid, "series": series, "year": p["year"], "qual": "AS" if p["qual"] == "AS" else "A level", "spec": p["spec"],
            "paperNo": p["pcode"].lstrip("0"), "code": f"{p['spec']}/{p['pcode']}", "paper": pname(p), "name": p.get("name"), "total": p.get("total"), "kind": "exam" if not sample else "specimen",
            "hasReport": bool(p.get("er")) and any(x.get("ei") for x in by_paper[pid]),
            "slug": f"{series.lower().replace(' ', '-')}-{p['spec'].lower()}-{p['pcode'].lstrip('0').lower()}", "questions": per_paper.get(pid, [])})
    for r in questions:
        if r["sample"]: r["series"] = "Sample paper" if edx else "Specimen paper"
    (out / "questions.json").write_text(json.dumps(questions, ensure_ascii=False), encoding="utf-8")
    order = lambda r: (0 if r["kind"] == "exam" else 1, -r["year"], 0 if r["qual"] != "AS" else 1, r["paperNo"])
    paper_recs.sort(key=order)
    (out / "papers.json").write_text(json.dumps(paper_recs, ensure_ascii=False, indent=0), encoding="utf-8")

    stmt = {st["id"]: st for s in QB["spec"] for st in s["st"]}
    assessed = {s for q in QB["q"] for s, r in q["st"] if r == "A"}
    topic_recs = []
    for slug, name, group, codes in topics_def:
        c = tc[slug]; ids = [st["id"] for code in codes for st in sec[code]["st"]]
        terms = []
        for code in codes:
            for g in sec[code].get("g") or []:
                if g.startswith("Key terminology:") or g.startswith("Key concepts and terminology:"):
                    terms += [x.strip() for x in g.split(":", 1)[1].split(",") if x.strip() and not x.strip().lower().startswith("definitions of")]
        topic_recs.append({"slug": slug, "name": name, "group": group, "code": codes[0] if len(codes) == 1 else (codes[0][:-1] if edx else f"{codes[0]} to {codes[-1]}"),
            "sections": [{"code": code, "title": sec[code]["title"], "statements": [st["id"] for st in sec[code]["st"]]} for code in codes],
            "statements": ids, "statementText": {i: stmt[i]["t"] for i in ids}, "assessed": [i for i in ids if i in assessed],
            "asStatements": [i for i in ids if has_as and not al_only.get(i)], "keyTerms": list(dict.fromkeys(terms)),
            "parts": c["parts"], "marks": c["marks"], "essays": c["essays"], "types": dict(c["types"]), "papers": sorted(c["papers"]),
            "asOrA": "A level" if not has_as else "A level only" if all(al_only.get(i) for i in ids) else "AS and A level"})
    (out / "topics.json").write_text(json.dumps(topic_recs, ensure_ascii=False, indent=0), encoding="utf-8")

    mains = {s["code"]: s["title"] for s in QB["spec"] if not s["st"]}
    def main_of(code):
        return code.split(".")[0] if edx else ".".join(code.split(".")[:2])
    spec_recs = [{"code": s["code"], "title": s["title"], "mainCode": main_of(s["code"]), "main": mains.get(main_of(s["code"]), ""),
                  "sectionGuidance": s.get("g") or [], "aLevelOnly": bool(s.get("al")) and has_as, "topic": slug_of_sec[s["code"]],
                  "statements": [{"id": st["id"], "text": st["t"], "as": has_as and not al_only.get(st["id"]), "asked": st["id"] in assessed} for st in s["st"]]}
                 for s in QB["spec"] if s["st"]]
    (out / "spec.json").write_text(json.dumps(spec_recs, ensure_ascii=False, indent=0), encoding="utf-8")
    (out / "weighting.json").write_text(json.dumps({"areas": {t[0]: t[1] for t in topics_def}, "byPaper": {k: {x: round(m, 1) for x, m in v.items()} for k, v in weighting.items()}}, ensure_ascii=False), encoding="utf-8")
    print(f"{a.board}: questions {len(questions)} ({sum(1 for x in questions if not x['topics'])} without a topic), papers {len(paper_recs)}, topics {len(topic_recs)} -> {out}")

    if a.images:
        from PIL import Image
        n = 0
        for f in sorted((bank / "data" / "img").glob("*.js")):
            if a.only and f.stem != a.only: continue
            m = re.match(r'QBIMG_LOADED\("([^"]+)",(\{.*\})\);?\s*$', f.read_text(encoding="utf-8"), re.S)
            if not m: print("skip", f.name); continue
            dest = img_out / f.stem; dest.mkdir(parents=True, exist_ok=True)
            for name, data in json.loads(m.group(2)).items():
                target = dest / (pathlib.Path(name).stem + ".webp")
                if not target.exists():
                    Image.open(io.BytesIO(base64.b64decode(data.split(",", 1)[1]))).save(target, "WEBP", lossless=True, method=6)
                n += 1
        print(f"images: {n}")

if __name__ == "__main__":
    main()
