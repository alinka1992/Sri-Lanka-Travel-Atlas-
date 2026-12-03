from pathlib import Path
import json
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
out=root/'dist';screens=root/'screenshots';screens.mkdir(exist_ok=True)
report=json.loads((out/'build-report.json').read_text())
assert report['points']==39 and report['links']==63 and report['photos']==39 and not report['photo_errors']
assert report['rail_features']>0 and report['road_features']>0
with sync_playwright() as p:
    browser=p.chromium.launch()
    for width in [1920,1440,1024,768,390]:
        page=browser.new_page(viewport={'width':width,'height':1000},reduced_motion='reduce')
        errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.goto((out/'index.html').as_uri())
        page.wait_for_function("document.querySelectorAll('#catalog article').length===39")
        page.evaluate("document.querySelectorAll('img[loading=lazy]').forEach(x=>x.loading='eager')")
        page.wait_for_function("Array.from(document.querySelectorAll('img')).filter(x=>x.id!=='modalImg').every(x=>x.complete&&x.naturalWidth>0)",timeout=30000)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),width
        assert page.locator('#map polyline').count()>0
        page.screenshot(path=str(screens/f'hero-{width}.png'))
        page.locator('#workspace').scroll_into_view_if_needed()
        page.locator('#map').screenshot(path=str(screens/f'map-{width}.png'))
        assert not errors,errors
        if width==1440:
            page.locator('#layerRail').uncheck()
            page.locator('#layerRail').check()
            page.evaluate("focusPlace('pol')")
            assert 'Полоннарува' in page.locator('#detail').inner_text()
            page.evaluate("toggle('sig')")
            assert page.evaluate("order.includes('sig')")
            page.evaluate("toggle('sig')")
            page.evaluate("setDay('pol',3);move('pol',1)")
            page.locator('#from').select_option('rit')
            page.locator('#to').select_option('pol')
            assert 'км' in page.locator('#pairres').inner_text()
            page.evaluate("resetPlan()")
            with page.expect_download() as dl:page.evaluate("exportPlan()")
            assert dl.value.suggested_filename.endswith('.csv')
        page.close()
    browser.close()
