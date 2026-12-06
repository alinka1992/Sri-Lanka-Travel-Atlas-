from pathlib import Path
from playwright.sync_api import sync_playwright
import re,json
root=Path(".").resolve()
d=json.loads(re.search(r"const DATA=(.*?);const P=DATA\.p",(root/"index.html").read_text(),re.S)[1])
assert len(d["p"])==39 and len(d["e"])==63
with sync_playwright() as p:
    browser=p.chromium.launch()
    for mobile in [False,True]:
        page=browser.new_page(viewport={"width":390 if mobile else 1440,"height":920},has_touch=mobile,is_mobile=mobile,reduced_motion="reduce")
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto((root/"index.html").as_uri())
        page.wait_for_selector("#map-hover-preview",state="attached")
        assert page.locator("#catalog article.place").count()==31
        assert not page.locator("#detail").is_visible()
        assert not page.locator("#map-hover-preview").is_visible()
        assert page.locator("#map g[data-photo-place]").count()==0
        assert page.locator("#map g[data-place] text:not([paint-order])").count()==0
        page.locator("#catalog article[data-id=pol]").get_by_role("button",name="На карте",exact=True).click()
        page.wait_for_timeout(250)
        assert page.evaluate("active==='pol'&&Math.abs(box[0]+box[2]/2-coords(by.pol)[0])<0.01")
        assert not page.locator("#map-hover-preview").is_visible()
        marker=page.locator('#map g[data-place="pol"] circle')
        if mobile:marker.tap()
        else:marker.hover()
        page.wait_for_selector("#map-hover-preview",state="visible")
        assert page.locator("#map-hover-preview strong").inner_text()=="Полоннарува"
        page.wait_for_function("document.querySelector('#map-hover-preview img').naturalWidth>0")
        assert "✓" not in page.locator("#map-hover-preview").inner_text()
        page.screenshot(path="hover-"+str(mobile)+".png")
        if mobile:marker.tap()
        else:page.mouse.move(2,2)
        assert not page.locator("#map-hover-preview").is_visible()
        page.locator('[data-tab="route"]').first.click()
        assert page.locator(".transfer-card").count()>0
        assert not errors,errors
        print("PASS",mobile,"full-width map, no permanent cards/badges, transient photo preview and preserved transport",flush=True)
        page.close()
    browser.close()
