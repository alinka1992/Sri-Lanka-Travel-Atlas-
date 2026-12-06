from pathlib import Path
import json,re,html,io,requests,time,shutil
from PIL import Image
root=Path(".")
old=next(Path("/tmp/atlas-old").rglob("photo-credits.json"))
past=json.loads(old.read_text())
main=json.loads(Path("assets/photo-credits.json").read_text())
g=json.loads(Path("assets/gallery-credits.json").read_text())
def append(pid,item):
    if item["source"]==main.get(pid,{}).get("source") or any(x["source"]==item["source"] for x in g.get(pid,[])):return
    g.setdefault(pid,[]).append(item)
for pid in ["pol","pid","min","uda","yal","ell"]:
    x=past.get(pid)
    if not x or x["source"]==main.get(pid,{}).get("source"):continue
    dest=f"assets/gallery-{pid}-past.webp"
    shutil.copyfile(old.parent/(pid+".webp"),dest)
    append(pid,dict(url=dest,source=x["source"],title=x["file"].removeprefix("File:"),author=x["author"],license=x["license"],licenseUrl=x.get("licenseUrl",""),modifications="Resized and converted to WebP"))
def save():
    Path("gallery-data.js").write_text("window.ATLAS_GALLERY = "+json.dumps(g,ensure_ascii=False).replace("</","<\\/")+";\n")
    Path("assets/gallery-credits.json").write_text(json.dumps(g,ensure_ascii=False,indent=2))
    print("GALLERY_TOTAL",sum(len(v) for k,v in g.items() if k!="end"),"PLACES",sum(bool(v) for k,v in g.items() if k!="end"),flush=True)
save()
titles={"pol":["Polonnaruwa 01.jpg"],"dam":["Dambulla-outside.jpg","Dambulla-buddha.jpg","Sleeping Buddha SLDCT2019 AS.jpg"],"rit":["Ritigala.jpg","A resting place in Ritigala.jpg","Pathway to Ritigala Monastery -SriLanka.png"],"bri":["Nine arch bridge, Ella, Sri lanka.jpg","Nine arch bridge Ella.jpg"]}
lookup={"File:"+t:pid for pid,ls in titles.items() for t in ls}
s=requests.Session()
s.headers["User-Agent"]="SriLankaTravelAtlas/2.1 (personal travel planner; github.com/alinka1992/Sri-Lanka-Travel-Atlas-)"
try:
    r=s.get("https://commons.wikimedia.org/w/api.php",params={"action":"query","titles":"|".join(lookup),"prop":"imageinfo","iiprop":"url|extmetadata","iiurlwidth":1200,"redirects":1,"format":"json"},timeout=30)
    if r.status_code==429:
        print("Wikimedia rate limit: stopping additional requests",flush=True)
    else:
        r.raise_for_status()
        for p in r.json().get("query",{}).get("pages",{}).values():
            title=p.get("title","");pid=lookup.get(title)
            if not pid or not p.get("imageinfo"):continue
            i=p["imageinfo"][0];m=i["extmetadata"]
            def f(k):return html.unescape(re.sub(r"<[^>]*>","",m.get(k,{}).get("value",""))).strip()
            lic=f("LicenseShortName");author=f("Artist")
            if not (lic.startswith("CC BY") or lic in ("CC0","Public domain","PDM")) or (lic.startswith("CC BY") and not author):continue
            try:
                time.sleep(2)
                rr=s.get(i.get("thumburl",i["url"]),timeout=30)
                if rr.status_code==429:print("Image rate limit: stopping",flush=True);break
                rr.raise_for_status()
                im=Image.open(io.BytesIO(rr.content)).convert("RGB")
                if min(im.size)<320:continue
                im.thumbnail((1200,1000));dest=f"assets/gallery-{pid}-extra-{len(g.get(pid,[]))+1}.webp";im.save(dest,"WEBP",quality=82)
                append(pid,dict(url=dest,source=i["descriptionurl"],title=title.removeprefix("File:"),author=author,license=lic,licenseUrl=f("LicenseUrl"),modifications="Resized and converted to WebP"))
            except Exception as exc:print(title,str(exc)[:160],flush=True)
except Exception as exc:print("Batch error",str(exc)[:160],flush=True)
save()
