from pathlib import Path
import re,json
from playwright.sync_api import sync_playwright
root=Path(".").resolve()
data=json.loads(re.search(r"const DATA=(.*?);const P=DATA\.p",(root/"index.html").read_text(),re.S)[1])
assert len(data["p"])==39 and len(data["e"])==63
with sync_playwright() as p:
    browser=p.chromium.launch()
    for w in [1440,390]:
        page=browser.new_page(viewport={"width":w,"height":920},reduced_motion="reduce")
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto((root/"index.html").as_uri())
        page.wait_for_selector("#photo-markers-v4 image")
        assert page.locator("#catalog article.place").count()==31
        assert page.locator('#catalog article[data-id="vey"],#catalog article[data-id="hab"]').count()==0
        assert page.evaluate("order.includes('vey')&&order.includes('hab')")
        assert page.locator('#map g[data-place="vey"]').count()==0
        page.locator("#mapStations").check()
        assert page.locator('#map g[data-place="vey"]').count()==1
        page.locator("#mapStations").uncheck()
        page.locator("#mapPhotos").uncheck()
        assert page.locator("#photo-markers-v4 image").count()==0
        page.locator("#mapPhotos").check()
        assert page.locator("#photo-markers-v4 image").count()>0
        if (root/"assets/terrain-v4.webp").exists():
            page.wait_for_selector("#terrain-v4-image",state="attached")
            assert page.evaluate("document.querySelector('#mapTerrain').checked")
        page.locator('#catalog article[data-id="dam"] button').get_by_text("На карте",exact=True).click() if False else page.locator('#catalog article[data-id="dam"]').get_by_role("button",name="На карте",exact=True).click()
        page.wait_for_timeout(350)
        assert page.evaluate("active==='dam'")
        assert page.evaluate("Math.abs(box[0]+box[2]/2-coords(by.dam)[0])<0.01 && Math.abs(box[1]+box[3]/2-coords(by.dam)[1])<0.01")
        rect=page.locator(".mapbox").bounding_box()
        assert rect["y"]>=-5 and rect["y"]<220,rect
        page.screenshot(path=f"map-v4-{w}.png")
        page.locator('[data-tab="route"]').first.click()
        assert page.locator('.transfer-card[data-from="air"][data-to="vey"]').count()==1
        page.locator('[data-tab="stay"]').first.click()
        assert page.locator("#stay-panel").is_visible()
        page.locator('[data-tab="places"]').first.click()
        assert page.locator("#catalog article.place").count()==31
        assert not errors,errors
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+2"),w
        print("PASS",w,"31 attractions, 8 transit nodes retained, photo markers, exact map focus, terrain and tabs",flush=True)
        page.close()
    browser.close()
