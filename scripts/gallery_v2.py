from pathlib import Path
import json,re,html,io,time,requests
from PIL import Image
root=Path(".")
s=requests.Session()
s.headers["User-Agent"]="SriLankaTravelAtlas/2.0 (personal travel planner; github.com/alinka1992/Sri-Lanka-Travel-Atlas-)"
source=(root/"index.html").read_text()
data=json.loads(re.search(r"const DATA=(.*?);const P=DATA\.p",source,re.S)[1])
main=json.loads((root/"assets/photo-credits.json").read_text())
api="https://commons.wikimedia.org/w/api.php"
queries={
"pol":"Polonnaruwa Vatadage Gal Vihara","dam":"Dambulla cave temple Buddha interior","rit":"Ritigala monastery","sig":"Sigiriya rock fortress gardens","pid":"Pidurangala rock view Sigiriya","anu":"Anuradhapura Ruwanwelisaya","mih":"Mihintale Sri Lanka","min":"Minneriya national park elephants","kan":"Temple of the Tooth Kandy Sri Lanka","bot":"Peradeniya botanical gardens Sri Lanka","ram":"Ramboda Falls Sri Lanka","nuw":"Nuwara Eliya Lake Gregory Sri Lanka","tea":"Pedro tea estate Nuwara Eliya","hor":"Horton Plains World's End Sri Lanka","lip":"Lipton Seat Sri Lanka","ell":"Ella Gap Sri Lanka","bri":"Nine arch bridge Ella","lit":"Little Adam peak Ella Sri Lanka","rav":"Ravana Falls Ella","uda":"Udawalawe national park elephant","yal":"Yala national park leopard","hir":"Hiriketiya beach Sri Lanka","mir":"Mirissa beach Sri Lanka","wh":"Mirissa whale watching Sri Lanka","wel":"Weligama beach Sri Lanka","una":"Unawatuna beach Sri Lanka","gal":"Galle Fort lighthouse Sri Lanka","hik":"Hikkaduwa beach Sri Lanka","ben":"Bentota beach Sri Lanka","neg":"Negombo beach Sri Lanka","col":"Colombo Fort railway station","hab":"Habarana lake Sri Lanka","nan":"Nanu Oya railway station","ohi":"Ohiya railway station","hap":"Haputale Sri Lanka","dem":"Demodara railway station","vey":"Veyangoda railway station","air":"Bandaranaike International Airport"}
terms={"pol":["polonnaruwa","gal vihara","vatadage"],"dam":["dambulla","dhambulla"],"rit":["ritigala","ritigalla"],"pid":["pidurangala"],"min":["minneriya"],"kan":["temple of the tooth","sri dalada","sacred tooth","tooth temple"],"bot":["peradeniya"],"ram":["ramboda"],"tea":["pedro tea","pedro estate"],"hor":["horton plains","world's end"],"lip":["lipton"],"ell":["ella gap","ella rock","ella, sri lanka"],"bri":["nine arch","nine arches","9 arch","nine-arch"],"lit":["adam","mini adam"],"rav":["ravana falls","ravana waterfall","ravana ella falls"],"uda":["udawalawe","udawalawa"],"yal":["yala national"],"hir":["hiriketiya"],"wh":["mirissa whale","whale watching mirissa"],"air":["bandaranaike","katunayake airport"],"col":["colombo fort"],"nan":["nanu oya","nanuoya"],"ohi":["ohiya"],"dem":["demodara"],"vey":["veyangoda"]}
specific={"pol":["File:Vatadage Polonnaruwa 1.jpg","File:Polonnaruwa 01.jpg"],"dam":["File:Dambulla-outside.jpg","File:Dambulla-buddha.jpg","File:Sleeping Buddha SLDCT2019 AS.jpg"],"rit":["File:Ritigala.jpg","File:A resting place in Ritigala.jpg","File:Pathway to Ritigala Monastery -SriLanka.png"],"bri":["File:Nine arch bridge, Ella, Sri lanka.jpg","File:Nine arch bridge Ella.jpg"],"sig":[]}
def get(url,params=None):
    r=s.get(url,params=params,timeout=22);r.raise_for_status();return r
def clean(v):return html.unescape(re.sub(r"<[^>]*>","",v or "")).strip()
def info(title):
    j=get(api,{"action":"query","titles":title,"prop":"imageinfo","iiprop":"url|extmetadata","iiurlwidth":1200,"redirects":1,"format":"json"}).json()
    page=next(iter(j.get("query",{}).get("pages",{}).values()))
    return page.get("title",title),page["imageinfo"][0]
def candidate(pid,title):
    title,i=info(title);m=i["extmetadata"]
    def f(k):return clean(m.get(k,{}).get("value",""))
    lic=f("LicenseShortName");author=f("Artist")
    if not (lic.startswith("CC BY") or lic in ("CC0","Public domain","PDM")):return
    if lic.startswith("CC BY") and not author:return
    if title==main.get(pid,{}).get("file"):return
    raw=get(i.get("thumburl",i["url"])).content
    im=Image.open(io.BytesIO(raw)).convert("RGB")
    if min(im.size)<320:return
    im.thumbnail((1200,1000));return title,i,author,lic,f("LicenseUrl"),im
gallery={}
for p in data["p"]:
    pid=p["id"]
    if pid=="end":continue
    q=queries.get(pid,p["en"]+" Sri Lanka")
    titles=list(specific.get(pid,[]))
    try:
        j=get(api,{"action":"query","list":"search","srnamespace":6,"srsearch":q,"srlimit":15,"format":"json"}).json()
        required=terms.get(pid,[p["en"].split(",")[0].lower()])
        for result in j.get("query",{}).get("search",[]):
            t=result["title"]
            if t.lower().endswith((".jpg",".jpeg",".png",".webp")) and any(v in t.lower() for v in required):titles.append(t)
    except Exception as e:print("search",pid,e,flush=True)
    found=[]
    for title in dict.fromkeys(titles):
        if len(found)>=2:break
        try:
            item=candidate(pid,title)
            if not item:continue
            t,i,author,lic,license_url,im=item
            if any(x["title"]==t for x in found):continue
            path=f"assets/gallery-{pid}-{len(found)+1}.webp";im.save(path,"WEBP",quality=82)
            found.append(dict(url=path,source=i["descriptionurl"],title=t.replace("File:",""),author=author,license=lic,licenseUrl=license_url,modifications="Resized and converted to WebP"))
        except Exception as e:print("photo",pid,title,str(e)[:160],flush=True)
    if found:gallery[pid]=found
    print("GALLERY",pid,len(found),flush=True)
    time.sleep(.15)
gallery["end"]=gallery.get("air",[])
Path("gallery-data.js").write_text("window.ATLAS_GALLERY = "+json.dumps(gallery,ensure_ascii=False).replace("</","<\\/")+";\n")
Path("assets/gallery-credits.json").write_text(json.dumps(gallery,ensure_ascii=False,indent=2))
print("RESULT",len(gallery),sum(map(len,gallery.values())),flush=True)
