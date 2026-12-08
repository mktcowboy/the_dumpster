"""Headless Chrome smoke test for us_best_restaurants.html: no JS errors, every chapter renders, explorer + map focus work.
Usage: python3 test_html.py [path-to-chrome]   (screenshots go to $TMPDIR/restaurants_shots)"""
import asyncio, os, sys, tempfile
from playwright.async_api import async_playwright
H = os.path.dirname(os.path.abspath(__file__))
CHROME = sys.argv[1] if len(sys.argv) > 1 else "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT = os.path.join(tempfile.gettempdir(), "restaurants_shots"); os.makedirs(OUT, exist_ok=True)
CHAPTERS = ["cover","summary","consensus","map-sec","cities","profile","critics","cuisine","explorer","method"]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME if os.path.exists(CHROME) else None)
        pg = await b.new_page(viewport={"width":1440,"height":900})
        errs = []
        pg.on("console", lambda m: errs.append(("console."+m.type, m.text)) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(("pageerror", str(e))))
        await pg.goto("file://" + os.path.join(H, "us_best_restaurants.html"), wait_until="networkidle", timeout=60000)
        info = await pg.evaluate("""()=>({findings:document.querySelectorAll('.finding').length, podium:document.querySelectorAll('.pick').length,
          runners:document.querySelectorAll('#runners li').length, heat:document.querySelectorAll('#c-heat .c').length,
          cityBars:document.querySelectorAll('#c-cons .row').length, expRows:document.querySelectorAll('#t-exp tbody tr').length,
          listRows:document.querySelectorAll('#t-lists tbody tr').length, bubbles:document.querySelectorAll('.bub').length})""")
        print(info)
        for sid in CHAPTERS:
            await pg.evaluate(f"document.getElementById('{sid}').scrollIntoView({{behavior:'instant'}})")
            await pg.wait_for_timeout(700); await pg.screenshot(path=f"{OUT}/{sid}.png")
        await pg.fill("#f-q", "kasama"); await pg.wait_for_timeout(400)
        print(await pg.evaluate("document.getElementById('f-count').innerText"))
        await pg.click("#t-exp tr.click"); await pg.wait_for_timeout(2500)
        await pg.screenshot(path=f"{OUT}/focus.png")
        await pg.set_viewport_size({"width":390,"height":844}); await pg.evaluate("window.scrollTo(0,0)"); await pg.wait_for_timeout(500)
        await pg.screenshot(path=f"{OUT}/mobile_cover.png")
        print("screenshots:", OUT)
        print("ERRORS:", errs)
        await b.close()
        sys.exit(1 if errs else 0)
asyncio.run(main())
