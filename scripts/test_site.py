import asyncio, json, sys
from playwright.async_api import async_playwright
BASE="http://127.0.0.1:8765"
PAGES=["/","/questions/","/questions/parliament/","/questions/liberalism/","/questions/comparing-the-usa-and-uk/","/questions/us-congress/","/questions/parliament/print/","/questions/liberalism/terms/",
 "/questions/type/source-questions/","/questions/type/essays/","/questions/type/political-ideas-essays/","/questions/type/comparative-questions/","/questions/type/describe-questions/",
 "/past-papers/","/past-papers/june-2025-9pl0-1/","/past-papers/june-2024-9pl0-3a/","/past-papers/june-2019-8pl0-2/","/past-papers/sample-paper-9pl0-2/",
 "/practice/","/essays/","/mock/","/specification/","/analysis/","/timeline/","/what-came-up/","/today/","/flashcards/","/grade-boundaries/","/exam-dates/","/planner/","/tutors/","/about/","/privacy/","/terms/","/report/","/thank-you/",
 "/aqa/","/aqa/questions/","/aqa/questions/parliament/","/aqa/questions/comparing-the-uk-and-usa/","/aqa/questions/us-civil-rights/","/aqa/questions/liberalism/terms/","/aqa/questions/type/nine-mark-questions/","/aqa/questions/type/extract-questions/","/aqa/questions/type/essays/",
 "/aqa/past-papers/","/aqa/past-papers/june-2025-7152-1/","/aqa/past-papers/specimen-paper-7152-3/","/aqa/practice/","/aqa/essays/","/aqa/mock/","/aqa/specification/","/aqa/analysis/","/aqa/timeline/","/aqa/what-came-up/","/aqa/today/","/aqa/flashcards/","/aqa/grade-boundaries/","/aqa/exam-dates/","/aqa/planner/"]
async def main():
    probs=[]
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={"width":390,"height":844}); page=await ctx.new_page()
        cur=[""]
        page.on("console", lambda m: probs.append(("console",cur[0],m.text)) if m.type=="error" else None)
        page.on("pageerror", lambda e: probs.append(("pageerror",cur[0],str(e))))
        page.on("requestfailed", lambda r: probs.append(("reqfailed",cur[0],r.url)))
        page.on("response", lambda r: probs.append(("http",cur[0],f"{r.status} {r.url}")) if r.status>=400 else None)
        for u in PAGES:
            cur[0]=u
            await page.goto(BASE+u, wait_until="networkidle")
            # reveal all lazy panels on card pages (first 3 cards)
            for btn in (await page.query_selector_all(".qcard [data-reveal]"))[:6]:
                await btn.click()
            await page.wait_for_timeout(250)
            r=await page.evaluate("""async()=>{ const imgs=[...document.images].filter(i=>i.src&&i.loading!=='lazy'||i.complete); await Promise.all(imgs.slice(0,40).map(i=>i.decode().catch(()=>0)));
              return {bad:[...document.images].filter(i=>i.complete&&i.src&&i.naturalWidth===0).map(i=>i.src).slice(0,5), over: document.documentElement.scrollWidth-innerWidth, h1:(document.querySelector('h1')||{}).textContent, title:document.title, cards:document.querySelectorAll('.qcard').length} }""")
            if r["bad"]: probs.append(("img",u,r["bad"]))
            if r["over"]>2 and "/print/" not in u: probs.append(("overflow",u,r["over"]))
            print(f"{u:55} cards {r['cards']:3}  {r['title'][:70]}")
        # ---- tools, both boards
        for pre in ["","/aqa"]:
            # practice
            cur[0]=pre+"/practice/ tool"; await page.goto(BASE+pre+"/practice/", wait_until="networkidle")
            await page.wait_for_function("document.getElementById('count').textContent.includes('match')")
            print(pre,"practice count:", await page.inner_text("#count"))
            await page.click("[data-topic]"); print("  after topic:", await page.inner_text("#count"))
            await page.click("#start"); await page.wait_for_selector("#card .qcard")
            for k in range(3):
                await page.click("#card [data-reveal=ms]"); await page.wait_for_timeout(150)
                marks=await page.query_selector_all("#card [data-mark]"); await marks[min(2,len(marks)-1)].click()
                await page.click("#next"); await page.wait_for_timeout(200)
            print("  summary:", (await page.inner_text("#summary"))[:120].replace("\n"," | "))
            # mock: every paper, full
            cur[0]=pre+"/mock/ tool"; await page.goto(BASE+pre+"/mock/", wait_until="networkidle")
            chips=await page.query_selector_all("[data-group=paper] .chip")
            for i in range(len(chips)):
                await page.goto(BASE+pre+"/mock/", wait_until="networkidle")
                chips=await page.query_selector_all("[data-group=paper] .chip"); await chips[i].click()
                opt=await page.query_selector_all("#optchips .chip")
                if opt and await page.is_visible("#optwrap"): await opt[-1].click()
                await page.click("#build"); await page.wait_for_selector("#cards .qcard")
                heads=await page.eval_on_selector_all("#cards .meta strong","e=>e.map(x=>x.textContent.replace(/Question \\d+ \\(from /,'').replace(')',''))")
                print("  mock:", await page.inner_text("#title"), "| timer", await page.inner_text("#timer"), "|", heads)
                vis=await page.is_visible("#setup"); 
                if vis: probs.append(("mock setup still visible",pre,i))
            # one section only
            await page.goto(BASE+pre+"/mock/", wait_until="networkidle"); await (await page.query_selector_all("#partchips .chip"))[0].click(); print("  shape:", await page.inner_text("#shape")); await page.click("#build"); await page.wait_for_selector("#cards .qcard"); print("  section mock:", await page.inner_text("#title"))
            # essays
            cur[0]=pre+"/essays/ tool"; await page.goto(BASE+pre+"/essays/", wait_until="networkidle"); await page.wait_for_timeout(300); await page.click("#draw"); await page.wait_for_selector("#card .qcard"); print("  essay:", await page.inner_text("#which"), await page.inner_text("#timer")); await page.click("[data-level='4']")
            # topic filter
            cur[0]=pre+"/questions/parliament/ filter"; await page.goto(BASE+pre+"/questions/parliament/", wait_until="networkidle"); ch=await page.query_selector_all(".chip[data-filter]"); await ch[1].click(); print("  filter:", await ch[1].inner_text(), "->", await page.inner_text("#count")); print("  score note:", (await page.inner_text("#myscore"))[:80] if await page.is_visible("#myscore") else "(none)")
            # grade calc
            cur[0]=pre+"/grade-boundaries/ tool"; await page.goto(BASE+pre+"/grade-boundaries/", wait_until="networkidle")
            for i,v in enumerate([55,52,50]): await page.fill(f"#p{i+1}", str(v))
            print("  calc:", await page.inner_text("#result"), "|", await page.inner_text("#next"))
            # checklist
            cur[0]=pre+"/specification/ tool"; await page.goto(BASE+pre+"/specification/", wait_until="networkidle"); bx=await page.query_selector_all("input[data-spec]"); await bx[0].check(); await bx[5].check(); print("  ticks:", await page.inner_text("#done"), "of", len(bx))
            # flashcards
            cur[0]=pre+"/terms tool"; await page.goto(BASE+pre+"/questions/liberalism/terms/", wait_until="networkidle"); await page.click("#card"); await page.click("#knew"); print("  deck:", await page.inner_text("#progress"))
            # search
            cur[0]=pre+"/ search"; await page.goto(BASE+pre+"/", wait_until="networkidle"); await page.click("#search-toggle"); await page.fill("#site-search","parliament"); await page.wait_for_timeout(400); print("  search hits:", await page.eval_on_selector_all("#search-results a","e=>e.slice(0,3).map(x=>x.getAttribute('href'))")); print("  progress box:", (await page.inner_text("#progress")).replace("\n"," ")[:110] if await page.is_visible("#progress") else "hidden")
            await page.fill("#topic-search","lib"); print("  topic search:", await page.eval_on_selector_all("#topic-list a","e=>e.map(x=>x.getAttribute('href'))"))
            # countdown, today, planner
            await page.goto(BASE+pre+"/exam-dates/", wait_until="networkidle"); print("  countdown:", await page.inner_text("#countdown"))
            cur[0]=pre+"/today"; await page.goto(BASE+pre+"/today/", wait_until="networkidle"); await page.wait_for_selector("#card .qcard"); print("  today:", await page.inner_text("#card .meta strong"))
            cur[0]=pre+"/planner"; await page.goto(BASE+pre+"/planner/", wait_until="networkidle"); await page.click("#all"); await page.click("#build"); print("  planner:", await page.inner_text("#plantitle"))
        # screenshots
        for u,f in [("/","home"),("/questions/parliament/","topic"),("/aqa/","aqahome"),("/aqa/past-papers/june-2025-7152-1/","aqapaper"),("/mock/","mock"),("/tutors/","tutors")]:
            await page.goto(BASE+u, wait_until="networkidle"); await page.screenshot(path=f"/tmp/shot_{f}.png", full_page=False)
        await b.close()
    print("PROBLEMS",len(probs)); [print(" ",x) for x in probs[:40]]
asyncio.run(main())
