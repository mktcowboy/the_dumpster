import asyncio, sys
from playwright.async_api import async_playwright
ARGS=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']
import os
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'))
OUT=ROOT+'/screenshots/'
SETTLE="""() => new Promise(res => { const m = window.__map; let ok = 0; const t = setInterval(() => { if (!m.isMoving() && m.loaded() && m.areTilesLoaded()) ok++; else ok = 0; if (ok >= 4) { clearInterval(t); res(true); } }, 400); setTimeout(() => { clearInterval(t); res(false); }, 45000); })"""
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(channel='chrome',args=ARGS)
        pg=await b.new_page(viewport={'width':1400,'height':1000})
        log=[]
        pg.on('console',lambda m:log.append(m.type+' '+m.text[:160]) if m.type in('error','warning') else None); pg.on('pageerror',lambda e:log.append('PE '+str(e)))
        await pg.goto('file://'+ROOT+'/coffee-regions.html')
        await pg.wait_for_function("window.__map && window.__map.loaded()", timeout=60000)
        async def shot(name, wait=True):
            await pg.evaluate("document.querySelector('#map-gl').scrollIntoView({block:'center'})")
            if wait:
                ok = await pg.evaluate(SETTLE); 
            await pg.wait_for_timeout(1200)
            st = await pg.evaluate("(()=>{const m=window.__map;const c=m.getCenter();return {z:+m.getZoom().toFixed(2),pitch:Math.round(m.getPitch()),c:[+c.lng.toFixed(3),+c.lat.toFixed(3)],tiles:m.areTilesLoaded()}})()")
            await pg.screenshot(path=OUT+name+'.png'); print(name, st)
        async def search(v):
            await pg.fill('#region-search', v); await pg.dispatch_event('#region-search','change'); await pg.evaluate("document.getElementById('region-search').value=''")
        await shot('01_world')
        await search('Yirgacheffe (Gedeo) — Ethiopia'); await shot('02_yirgacheffe_region')
        await pg.evaluate("window.__map.jumpTo({center:[38.2,6.165],zoom:14.6})"); await shot('03_yirgacheffe_hillside')
        await search('Huila — Colombia'); await shot('04_huila_region')
        await pg.evaluate("window.__map.jumpTo({center:[-76.07,1.86],zoom:12.2})"); await shot('05_huila_pitalito')
        await pg.evaluate("window.__map.jumpTo({center:[-76.0505,1.8365],zoom:17.4})"); await shot('06_huila_farm_zoom')
        await pg.select_option('#country-select','Colombia'); await shot('07_colombia_country_panel')
        await pg.check('#map-layers input[data-layer="alt"]') if False else None
        await pg.evaluate("document.querySelector('#map-layers').open=true")
        await pg.click('#map-layers input[data-layer="alt"]'); await shot('08_colombia_altitude_layer')
        await pg.click('#map-layers input[data-layer="alt"]')
        await search('Huila — Colombia'); await pg.wait_for_timeout(2500)
        await pg.click('#map-layers input[data-layer="terrain"]'); await pg.wait_for_timeout(2500); await shot('09_huila_3d_terrain')
        await pg.click('#map-layers input[data-layer="terrain"]'); await pg.wait_for_timeout(1500)
        await pg.click('#map-regions .chip:nth-child(1)'); await shot('10_world_again')
        await pg.click('#map-layers input[data-layer="globe"]'); await pg.wait_for_timeout(2500); await shot('11_globe')
        await pg.click('#map-layers input[data-layer="globe"]'); await pg.wait_for_timeout(1000)
        await search('Kona (Hawaii Island) — United States'); await shot('12_kona_point')
        await pg.click('#map-layers input[data-layer="ref"]'); await shot('13_kona_with_place_names')
        await pg.click('#theme'); await pg.click('#map-regions .chip:nth-child(2)'); await shot('14_africa_dark_theme')
        await pg.set_viewport_size({'width':390,'height':844}); await pg.wait_for_timeout(1000); await pg.click('#theme'); await shot('15_mobile')
        print('\n'.join(log[:20]) or 'no console errors')
        await b.close()
asyncio.run(main())
