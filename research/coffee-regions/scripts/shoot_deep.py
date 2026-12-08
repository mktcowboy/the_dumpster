"""Headless screenshots of the v3 deep panels and the countries table. Usage: python3 scripts/shoot_deep.py [out_dir]"""
import asyncio, sys
from pathlib import Path
from playwright.async_api import async_playwright
ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'shots-deep'; OUT.mkdir(exist_ok=True)
ARGS = ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
SETTLE = """() => new Promise(res => { const m = window.__map; let ok = 0; const t = setInterval(() => { if (!m.isMoving() && m.loaded() && m.areTilesLoaded()) ok++; else ok = 0; if (ok >= 4) { clearInterval(t); res(true); } }, 400); setTimeout(() => { clearInterval(t); res(false); }, 45000); })"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel='chrome', args=ARGS)
        pg = await b.new_page(viewport={'width': 1440, 'height': 1000})
        log = []
        pg.on('console', lambda m: log.append(m.type + ' ' + m.text[:200]) if m.type in ('error', 'warning') else None)
        pg.on('pageerror', lambda e: log.append('PAGEERROR ' + str(e)))
        await pg.goto('file://' + str(ROOT / 'coffee-regions.html'))
        await pg.wait_for_function("window.__map && window.__map.loaded()", timeout=60000)
        async def view(name):
            await pg.evaluate("document.querySelector('#map-gl').scrollIntoView({block:'center'})")
            await pg.evaluate(SETTLE); await pg.wait_for_timeout(1000)
            await pg.locator('#map .map-body').screenshot(path=str(OUT / (name + '_map.png')))
        async def panel(name):
            await pg.evaluate("document.getElementById('map-panel').style.maxHeight='none'")
            await pg.wait_for_timeout(300)
            await pg.locator('#map-panel').screenshot(path=str(OUT / (name + '_panel.png')))
            await pg.evaluate("document.getElementById('map-panel').style.maxHeight=''")
        async def search(v):
            await pg.fill('#region-search', v); await pg.dispatch_event('#region-search', 'change'); await pg.evaluate("document.getElementById('region-search').value=''")
        for c, nm in (('Colombia', '01_colombia'), ('Ethiopia', '02_ethiopia'), ('Brazil', '03_brazil')):
            await pg.select_option('#country-select', c); await view(nm); await panel(nm)
        await pg.click('#map-panel [data-rk="ha"]'); await pg.wait_for_timeout(300); await panel('04_brazil_ranked_by_area')
        for r, nm in (('Huila — Colombia', '05_huila'), ('Sul de Minas — Brazil', '06_sul_de_minas'), ('Yirgacheffe (Gedeo) — Ethiopia', '07_yirgacheffe'), ('Kodagu (Coorg) — India', '08_kodagu')):
            await search(r); await view(nm); await panel(nm)
        await pg.select_option('#country-select', 'India'); await pg.wait_for_timeout(500); await panel('09_india')
        await pg.select_option('#country-select', 'Costa Rica'); await pg.wait_for_timeout(500); await panel('10_costa_rica')
        sec = pg.locator('#countries')
        await pg.evaluate("document.querySelector('header.top').style.display='none'")
        await pg.evaluate("document.querySelector('#countries .table-wrap').style.maxHeight='none'")
        await sec.scroll_into_view_if_needed(); await pg.wait_for_timeout(400)
        await sec.screenshot(path=str(OUT / '11_world_table_by_volume.png'))
        await pg.evaluate("document.querySelector('#cty-table thead [data-sort=\"ac\"] button').click()"); await pg.wait_for_timeout(300)
        await sec.screenshot(path=str(OUT / '12_world_table_by_acres.png'))
        await pg.evaluate("document.querySelector('#cty-table thead [data-sort=\"lb\"] button').click()"); await pg.wait_for_timeout(300)
        await sec.screenshot(path=str(OUT / '13_world_table_by_yield.png'))
        await pg.evaluate("document.querySelector('header.top').style.display=''")
        n = await pg.evaluate("""() => { const A = window.__atlas; let n = 0; Object.keys(JSON.parse(document.getElementById('meta-data').textContent).countries).forEach(c => { A.selectCountry(c, false); n++; }); A.R.forEach(r => { A.selectRegion(r, false); n++; }); return n; }""")
        print('panels rendered:', n)
        await pg.set_viewport_size({'width': 390, 'height': 844}); await pg.select_option('#country-select', 'Colombia'); await pg.wait_for_timeout(1500)
        await pg.evaluate("document.getElementById('map-panel').scrollIntoView()"); await pg.wait_for_timeout(500)
        await pg.screenshot(path=str(OUT / '14_mobile_colombia_panel.png'))
        print('\n'.join(log[:30]) or 'no console errors')
        await b.close()
asyncio.run(main())
