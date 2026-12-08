import asyncio, sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width":1400,"height":900})
        errs=[]
        pg.on("console", lambda m: errs.append(("console."+m.type, m.text)) if m.type in ("error","warning") else None)
        pg.on("pageerror", lambda e: errs.append(("pageerror", str(e))))
        pg.on("requestfailed", lambda r: errs.append(("reqfail", r.url[:100], r.failure)))
        await pg.goto("file:///workspace/restaurants/us_best_restaurants.html", wait_until="networkidle", timeout=60000)
        await pg.wait_for_timeout(1500)
        info = await pg.evaluate("""()=>({stats:document.getElementById('stats').innerText.replace(/\\n/g,' | '),
          leaderRows:document.querySelectorAll('#t-leader tbody tr').length, cityRows:document.querySelectorAll('#t-city tbody tr').length,
          expRows:document.querySelectorAll('#t-exp tbody tr').length, listRows:document.querySelectorAll('#t-lists tbody tr').length,
          bubbles:document.querySelectorAll('.bub').length, charts:document.querySelectorAll('canvas').length, pg:document.getElementById('exp-pg').textContent})""")
        print(info)
        await pg.screenshot(path="/tmp/shot_top.png")
        # interactions
        await pg.select_option("#f-city", label=[o for o in await pg.eval_on_selector_all("#f-city option","e=>e.map(x=>x.textContent)") if o.startswith("Chicago")][0])
        await pg.wait_for_timeout(500)
        await pg.select_option("#f-min", "2")
        await pg.fill("#f-q","ori")
        await pg.wait_for_timeout(800)
        print(await pg.evaluate("document.getElementById('f-count').textContent"), await pg.evaluate("document.getElementById('m-note').textContent"))
        await pg.click("#f-reset"); await pg.wait_for_timeout(500)
        # zoom into a city by clicking a bubble
        await pg.locator(".bub").first.click(); await pg.wait_for_timeout(2500)
        await pg.screenshot(path="/tmp/shot_zoom.png")
        await pg.evaluate("document.getElementById('charts').scrollIntoView()"); await pg.wait_for_timeout(500)
        await pg.screenshot(path="/tmp/shot_charts.png")
        await pg.evaluate("document.getElementById('leader').scrollIntoView()"); await pg.wait_for_timeout(300)
        await pg.screenshot(path="/tmp/shot_leader.png")
        await pg.set_viewport_size({"width":390,"height":800}); await pg.wait_for_timeout(500)
        await pg.evaluate("window.scrollTo(0,0)"); await pg.screenshot(path="/tmp/shot_mobile.png")
        print("ERRORS:", errs)
        await b.close()
asyncio.run(main())
