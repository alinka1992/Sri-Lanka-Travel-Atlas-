from pathlib import Path
from playwright.sync_api import sync_playwright
import re,json
root=Path(".").resolve()
s=(root/"index.html").read_text()
data=json.loads(re.search(r"const DATA=(.*?);const P=DATA\.p",s,re.S)[1])
assert len(data["p"])==39 and len(data["e"])==63
with sync_playwright() as p:
    browser=p.chromium.launch()
    for w in [1440,390]:
        page=browser.new_page(viewport={"width":w,"height":920},reduced_motion="reduce")
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto((root/"index.html").as_uri())
        page.wait_for_selector("#trip-count strong")
        assert page.locator("#catalog article.place").count()==39
        assert page.locator("#workspace").is_visible()
        assert not page.locator("#stay-panel").is_visible()
        assert page.locator("#catalog [data-duration]").count()==39
        page.locator("#trip-start").fill("2027-02-19")
        page.locator('#catalog article[data-id="pol"] [data-duration]').select_option("1")
        page.locator("[data-build]").first.click()
        assert page.locator("#route-cards-panel").is_visible()
        assert not page.locator("#workspace").is_visible()
        assert page.locator(".transfer-card").count()>0
        assert page.locator(".train-segment").count()>0
        page.locator('[data-tab="stay"]').first.click()
        assert page.locator("#stay-panel").is_visible()
        assert page.locator(".destination-block:visible").count()>0
        assert page.locator('#stay-cards a[href*="checkin=2027-"]').count()>0
        page.locator('[data-tab="food"]').first.click()
        assert page.locator("#food-panel").is_visible()
        assert page.locator(".food-card:visible").count()>0
        page.locator('[data-tab="places"]').first.click()
        assert page.locator("#workspace").is_visible()
        page.locator("#map").scroll_into_view_if_needed()
        assert page.locator("#map polyline").count()>0
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+2"),w
        assert not errors,errors
        print("PASS",w,"all four tabs, duration, dates, train cards, stays and food")
        for tab in ["places","route","stay","food"]:
            page.locator('[data-tab="'+tab+'"]').first.click()
            page.screenshot(path="qa-"+tab+"-"+str(w)+".png")
        page.close()
    browser.close()
