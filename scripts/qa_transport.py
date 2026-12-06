from pathlib import Path
import re,json
from urllib.parse import urlparse,parse_qs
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
        page.wait_for_selector("#trip-count")
        assert page.evaluate("!!window.AtlasRoutes")
        # Validate all ordered pairs, two road modes and both rail directions.
        pairs=page.evaluate("""()=>{let result=[];for(let a of P)for(let b of P){if(a.id===b.id)continue;for(let mode of ['driving','tuk']){let u=new URL(AtlasRoutes.roadURL(a.id,b.id,mode));result.push({a:a.id,b:b.id,mode,host:u.hostname,api:u.searchParams.get('api'),origin:u.searchParams.get('origin'),destination:u.searchParams.get('destination'),travelmode:u.searchParams.get('travelmode'),avoid:u.searchParams.get('avoid')})}}return result}""")
        assert len(pairs)==39*38*2
        for x in pairs:
            assert x["host"]=="www.google.com" and x["api"]=="1" and x["origin"] and x["destination"] and x["travelmode"]=="driving"
            if x["mode"]=="tuk":assert x["avoid"]=="highways,tolls"
        assert page.evaluate("AtlasRoutes.rail('rit','pol').departure==='hab' && AtlasRoutes.rail('rit','pol').arrival==='s_pol'")
        assert page.evaluate("AtlasRoutes.rail('dam','kan')===null && AtlasRoutes.rail('kan','nuw')===null")
        assert page.evaluate("AtlasRoutes.rail('ohi','ell').arrival==='s_ell'")
        assert page.evaluate("AtlasRoutes.road('pol','dam').km===67.4")
        assert page.evaluate("AtlasRoutes.road('rav','uda')===null")
        assert page.evaluate("AtlasRoutes.points.rav[1]==='6.84083,81.05444' && AtlasRoutes.points.uda[1]==='6.4402503,80.8911996'")
        page.locator("#trip-start").fill("2027-02-19")
        page.locator('[data-tab="route"]').first.click()
        assert page.locator(".transfer-card").count()>0
        assert page.locator(".v3-train").count()>0
        assert page.locator('a[href*="trainschedule.lk/schedule/"][href*="/2027-"]').count()>0
        assert page.locator('a[href*="travelmode=transit"]:visible').count()==0
        assert page.locator('.transfer-card[data-from="rit"][data-to="pol"]').get_by_text("Habarana → Polonnaruwa",exact=True).count()>0
        page.locator("#from").select_option("rit")
        page.locator("#to").select_option("pol")
        assert page.locator("#pairres").get_by_text("1. До вокзала").count()==1
        assert page.locator("#pairres").get_by_text("3. От вокзала до места").count()==1
        page.locator("#from").select_option("dam")
        page.locator("#to").select_option("kan")
        assert page.locator("#pairres .v3-train").count()==0
        page.locator('[data-tab="stay"]').first.click()
        assert page.locator("#stay-panel").is_visible()
        page.locator('[data-tab="food"]').first.click()
        assert page.locator("#food-panel").is_visible()
        page.locator('[data-tab="places"]').first.click()
        assert page.locator("#catalog article.place").count()==39
        assert not errors,errors
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+2"),w
        print("PASS",w,"all 2964 road URL parameter combinations; station access, train direction, fallback, tabs and data")
        page.close()
    browser.close()
