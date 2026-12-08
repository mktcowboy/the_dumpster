"""Headless screenshots of the v4 additions (growing zones, producers, history). Usage: python3 scripts/shoot_v4.py [out_dir]
Needs playwright and Google Chrome (WebGL through SwiftShader). Saves JPEGs."""
import asyncio, io, sys
from pathlib import Path
from PIL import Image
from playwright.async_api import async_playwright
ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'screenshots' / 'v4'; OUT.mkdir(parents=True, exist_ok=True)
ARGS = ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
SETTLE = """() => new Promise(res => { const m = window.__map; let ok = 0; const t = setInterval(() => { if (!m.isMoving() && m.loaded() && m.areTilesLoaded()) ok++; else ok = 0; if (ok >= 4) { clearInterval(t); res(true); } }, 400); setTimeout(() => { clearInterval(t); res(false); }, 45000); })"""

def jpg(png, name):
    Image.open(io.BytesIO(png)).convert('RGB').save(OUT / (name + '.jpg'), quality=82, optimize=True)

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
            await pg.evaluate(SETTLE); await pg.wait_for_timeout(1200)
            jpg(await pg.locator('#map .map-body').screenshot(), name + '_map')
        async def panel(name):
            await pg.evaluate("document.getElementById('map-panel').style.maxHeight='none'"); await pg.wait_for_timeout(300)
            jpg(await pg.locator('#map-panel').screenshot(), name + '_panel')
            await pg.evaluate("document.getElementById('map-panel').style.maxHeight=''")
        A = "window.__atlas"
        def reg(c, n): return f"{A}.R.filter(r => r.country === {c!r} && r.name === {n!r})[0]"
        def prod(n): return f"{A}.P.filter(p => p.name === {n!r})[0]"
        await view('01_world')
        for c, n, nm in (('Ethiopia', 'Yirgacheffe (Gedeo)', '02_yirgacheffe_zone'), ('Colombia', 'Huila', '03_huila_zone'),
                         ('United States', 'Kona (Hawaii Island)', '04_kona_zone'), ('India', 'Shevaroys (Yercaud)', '05_shevaroys_zone'),
                         ('Mexico', 'Chiapas', '06_chiapas_zone')):
            await pg.evaluate(f"{A}.selectRegion({reg(c, n)}, true)"); await view(nm); await panel(nm)
        await pg.evaluate(f"{A}.selectProducer({prod('Hacienda La Esmeralda')}, true)"); await pg.wait_for_timeout(2500); await view('07_esmeralda_producer'); await panel('07_esmeralda_producer')
        await pg.evaluate(f"{A}.selectProducer({prod('Cooxupé')}, true)"); await pg.wait_for_timeout(2500); await view('08_cooxupe_producer')
        for c, nm in (('Mexico', '09_mexico'), ('Honduras', '10_honduras'), ('Vietnam', '11_vietnam')):
            await pg.select_option('#country-select', c); await pg.wait_for_timeout(600); await panel(nm)
        await pg.select_option('#country-select', 'Colombia'); await view('12_colombia_producers')
        await pg.evaluate("document.querySelector('header.top').style.display='none'")
        sec = pg.locator('#producer-list'); await sec.scroll_into_view_if_needed(); await pg.wait_for_timeout(400)
        jpg(await sec.screenshot(), '13_producer_table')
        await pg.evaluate("document.querySelector('header.top').style.display=''")
        n = await pg.evaluate("""() => { const A = window.__atlas; let n = 0; Object.keys(JSON.parse(document.getElementById('meta-data').textContent).countries).forEach(c => { A.selectCountry(c, false); n++; });
            A.R.forEach(r => { A.selectRegion(r, false); n++; }); A.P.forEach(p => { A.selectProducer(p, false); n++; }); return n; }""")
        print('panels rendered:', n)
        await pg.set_viewport_size({'width': 390, 'height': 844})
        await pg.evaluate(f"{A}.selectRegion({reg('Ethiopia', 'Yirgacheffe (Gedeo)')}, true)"); await pg.wait_for_timeout(2500)
        jpg(await pg.screenshot(), '14_mobile_yirgacheffe')
        print('\n'.join(log[:30]) or 'no console errors')
        await b.close()
asyncio.run(main())
