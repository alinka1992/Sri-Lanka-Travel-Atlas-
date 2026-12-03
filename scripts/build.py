from pathlib import Path
import re,json,html,time,requests,hashlib,io,zipfile,subprocess,sys
from PIL import Image
root=Path(__file__).resolve().parents[1]
src=(root/'src/atlas-original.html').read_text(encoding='utf-8')
match=re.search(r'const DATA=(.*?);const P=DATA\.p',src,re.S)
data=json.loads(match[1])
assert len(data['p'])==39 and len(data['e'])==63
out=root/'dist';out.mkdir(exist_ok=True)
assets=out/'assets';assets.mkdir(exist_ok=True)
s=requests.Session()
s.headers['User-Agent']='SriLankaTravelAtlas/1.0 (personal atlas; https://github.com/alinka1992/Sri-Lanka-Travel-Atlas-)'
def get(url,params=None):
    for i in range(3):
        try:
            r=s.get(url,params=params,timeout=45);r.raise_for_status();return r
        except requests.RequestException:
            if i==2:raise
            time.sleep(2**i)
wiki='https://en.wikipedia.org/w/api.php'
commons='https://commons.wikimedia.org/w/api.php'
known={'pol':'File:Vatadage Polonnaruwa 1.jpg','dam':'File:Dhambulla Cave Interior 9.JPG','rit':'File:Ritigala path.jpg','bri':'File:The nine arch.jpg','ohi':'File:Ohiya train station.jpg','lip':'File:Lipton-seat Sri Lanka.jpg'}
photos={};errors=[]
def plain(v):return html.unescape(re.sub(r'<[^>]+>','',v or '')).strip()
def photo(p):
    try:return photo_candidate(p)
    except Exception as exc:print('Lead image rejected:',p['id'],str(exc),flush=True)
    queries={'kan':'Temple of the Tooth Kandy','ram':'Ramboda Falls Sri Lanka','tea':'Pedro Tea Estate Nuwara Eliya','ohi':'Ohiya railway station','lit':"Little Adam's Peak Ella Sri Lanka",'rav':'Ravana Falls Sri Lanka','dem':'Demodara railway station','hir':'Hiriketiya beach Sri Lanka','wh':'Mirissa harbour Sri Lanka'}
    q=queries.get(p['id'],p['en'])
    j=get(commons,{'action':'query','list':'search','srnamespace':6,'srsearch':q,'srlimit':20,'format':'json'}).json()
    for result in j.get('query',{}).get('search',[]):
        title=result['title']
        if not title.lower().endswith(('.jpg','.jpeg','.png','.webp')):continue
        try:return photo_candidate(p,title)
        except Exception as exc:print('Candidate rejected:',title,str(exc),flush=True)
    raise ValueError('No suitable photo found for '+q)
def photo_candidate(p,explicit=None):
    title=explicit or known.get(p['id'])
    if not title:
        j=get(wiki,{'action':'query','prop':'pageimages','piprop':'name','redirects':1,'titles':p['en'],'format':'json'}).json()
        page=next(iter(j.get('query',{}).get('pages',{}).values()))
        name=page.get('pageimage')
        if not name:raise ValueError('No article lead photo for '+p['en'])
        title='File:'+name
    j=get(commons,{'action':'query','titles':title,'redirects':1,'prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':1440,'format':'json'}).json()
    page=next(iter(j['query']['pages'].values()))
    inf=page['imageinfo'][0];meta=inf['extmetadata']
    def field(k):return plain(meta.get(k,{}).get('value',''))
    license=field('LicenseShortName');author=field('Artist')
    if not (license.startswith('CC BY') or license in ('CC0','Public domain','PDM')):raise ValueError('Unsupported license '+license)
    if not author and license.startswith('CC BY'):raise ValueError('Missing artist')
    im=Image.open(io.BytesIO(get(inf.get('thumburl',inf['url'])).content)).convert('RGB');im.thumbnail((1440,1100))
    if min(im.size)<200:raise ValueError('Photo too small')
    name=p['id']+'.webp';im.save(assets/name,'WEBP',quality=83)
    return dict(url='assets/'+name,source=inf['descriptionurl'],author=author,license=license,licenseUrl=field('LicenseUrl'),file=page['title'],modifications='Resized and converted to WebP')
for p in data['p']:
    if p['id']=='end' and 'air' in photos:photos['end']=photos['air'];continue
    try:photos[p['id']]=photo(p);print('PHOTO',p['id'],photos[p['id']]['file'],flush=True)
    except Exception as exc:errors.append(p['id']+': '+str(exc));print('PHOTO FAILED',errors[-1],flush=True)
    time.sleep(.25)
(assets/'photo-credits.json').write_text(json.dumps(photos,ensure_ascii=False,indent=2))
# Regional OSM extract, no large live Overpass query.
subprocess.run([sys.executable,'-m','pip','install','pyshp'],check=True)
import shapefile
url='https://download.geofabrik.de/asia/sri-lanka-latest-free.shp.zip'
archive=root/'sri-lanka-shapes.zip'
with s.get(url,stream=True,timeout=(30,180)) as res:
    res.raise_for_status()
    with archive.open('wb') as f:
        for chunk in res.iter_content(1024*1024):f.write(chunk)
geo=[]
with zipfile.ZipFile(archive) as z:
    for kind,layer in [('road','gis_osm_roads_free_1'),('rail','gis_osm_railways_free_1')]:
        names=[n for n in z.namelist() if n.endswith(layer+'.shp')]
        if len(names)!=1:raise ValueError('Missing layer '+layer)
        stem=names[0][:-4]
        reader=shapefile.Reader(shp=io.BytesIO(z.read(stem+'.shp')),shx=io.BytesIO(z.read(stem+'.shx')),dbf=io.BytesIO(z.read(stem+'.dbf')),encoding='utf-8')
        for sr in reader.iterShapeRecords():
            rec=sr.record.as_dict()
            if kind=='road' and rec.get('fclass') not in ('motorway','motorway_link','trunk','trunk_link','primary','primary_link'):continue
            if kind=='rail' and rec.get('fclass') not in ('rail','light_rail','narrow_gauge'):continue
            sh=sr.shape
            starts=list(sh.parts)+[len(sh.points)]
            for a,b in zip(starts,starts[1:]):
                pts=[[round(x,5),round(y,5)] for x,y in sh.points[a:b]]
                if len(pts)>1:geo.append(dict(id=rec.get('osm_id',''),kind=kind,name=rec.get('name') or rec.get('ref') or '',points=pts))
        print('GEO',kind,sum(x['kind']==kind for x in geo),flush=True)
archive.unlink()
if not any(x['kind']=='rail' for x in geo) or not any(x['kind']=='road' for x in geo):raise RuntimeError('No validated network data; do not deploy')
(assets/'network.json').write_text(json.dumps(geo,ensure_ascii=False,separators=(',',':')))
h=src
h=re.sub(r'<link rel="preconnect"[^>]+>|<link rel="stylesheet" href="https://fonts.googleapis.com[^>]+>','',h)
h=re.sub(r'<div class="hero-fallback".*?</div>(?=<img id="heroPhoto")','',h,flags=re.S)
h=re.sub(r'(<img id="heroPhoto"[^>]*?src=")[^"]+',r'\g<1>assets/bri.webp',h)
h=h.replace('Подробная карта OSM','Карта OSM в новом окне').replace('onclick="toggleRealMap()"','onclick="window.open(\'https://www.openstreetmap.org/#map=8/7.8/80.75\',\'_blank\',\'noopener\')"')
h=h.replace('Схема связей · нажми на линию, чтобы сравнить транспорт. Реальные рельсы и дороги — в режиме OSM.','Реальная сеть OSM — сплошные линии. Пунктир — плановые связи, не навигационная трасса. Наличие рельсов не означает действующее пассажирское сообщение.')
h=h.replace('Фото загружаются из внешних источников, в том числе Wikimedia/Wikipedia; для загрузки нужен интернет. Если фотография недоступна, есть ссылка на фотогалерею.','Фотографии хранятся локально. Авторство и лицензии указаны в карточках и реестре фотографий. Геометрия транспортной сети: © OpenStreetMap contributors, ODbL 1.0.')
pjs=json.dumps(photos,ensure_ascii=False).replace('</','<\\/')
gjs=json.dumps(geo,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
start=h.index('const cache={};const promises={};');end=h.index('function renderCatalog()',start)
h=h[:start]+'''const LOCAL_PHOTOS=PHOTOS_JSON, GEO=GEO_JSON;
function photoHTML(p){let x=LOCAL_PHOTOS[p.id];return x?'<figure class="photo"><button class="photo-open" onclick="openLocalPhoto(\\''+p.id+'\\')" aria-label="Увеличить фото"><img loading="lazy" decoding="async" alt="'+esc(p.n)+'" src="'+esc(x.url)+'"></button><span class="tag">'+esc(p.cat)+'</span><figcaption><a href="'+esc(x.source)+'" target="_blank" rel="noopener">'+esc(x.author)+' · '+esc(x.license)+'</a></figcaption></figure>':'<p class="photo-error">Фото не получено; требуется проверка.</p>'}
function openLocalPhoto(id){let p=by[id],x=LOCAL_PHOTOS[id];$('modalImg').src=x.url;$('modalImg').alt=p.n;$('modalTitle').textContent=p.n+' · '+x.author+' · '+x.license;$('modalSource').href=x.source;$('modal').showModal()}
function observePhotos(){}
function localNetwork(){return GEO.filter(w=>w.kind==='rail'?$('layerRail').checked:$('layerRoad').checked).map(w=>'<polyline points="'+w.points.map(([x,y])=>sx(x)+','+sy(y)).join(' ')+'" fill="none" stroke="'+(w.kind==='rail'?'#14604a':'#c89668')+'" stroke-width="'+(w.kind==='rail'?2.2:.8)+'" opacity="'+(w.kind==='rail'?.9:.55)+'" vector-effect="non-scaling-stroke"><title>'+esc(w.name|| (w.kind==='rail'?'Железнодорожная инфраструктура':'Автомобильная дорога'))+'</title></polyline>').join('')}
'''.replace('PHOTOS_JSON',pjs).replace('GEO_JSON',gjs)+h[end:]
needle='ШРИ-ЛАНКА</text>'+chr(36)+'{lines}'
assert needle in h
h=h.replace(needle,'ШРИ-ЛАНКА</text>'+chr(36)+'{localNetwork()}'+chr(36)+'{lines}')
h=h.replace('id="layerAll" type="checkbox" checked','id="layerAll" type="checkbox"')
h=h.replace(' Все связи</label>',' Схема всех связей</label>').replace(' Мой маршрут</label>',' Мой маршрут (схема)</label>')
h=h.replace('<footer>','<footer><a href="assets/photo-credits.json">Авторство фотографий</a> · <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors · ODbL 1.0</a><br>')
css='''body{background:#f5f2e9;color:#18392f}.topnav{border-radius:8px}header.hero{display:block!important;position:relative;min-height:min(760px,85vh);max-width:1600px;border-radius:4px;background:#18392f;isolation:isolate;color:#fff}.hero-visual{position:absolute!important;inset:0;z-index:-1;margin:0!important;height:100%;min-height:0!important}.hero-visual img{width:100%;height:100%;object-fit:cover;opacity:1!important;animation:heroMotion 15s cubic-bezier(.22,1,.36,1) both}.hero-visual:after{background:#122c2170!important}.hero-copy{position:relative;z-index:1;min-height:min(760px,85vh);max-width:850px;padding:clamp(24px,6vw,96px)!important;justify-content:center}.hero-copy h1{font-size:clamp(48px,8vw,112px)!important;line-height:.98!important;letter-spacing:-.055em!important;color:#fff!important}.hero-copy h1::first-line{color:#fff!important}.hero-copy p,.hero-copy .kicker,.hero-numbers span,.hero-numbers b{color:#fff!important}.hero-cta{background:#e8c981!important;color:#16382d!important}.workspace{display:block!important}.mapPanel{position:relative!important;top:auto!important;margin-bottom:32px}.mapbox{height:clamp(490px,78vh,850px)!important;background:#dce9e5}.map-hint{padding:10px 24px}.detail{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,.9fr);column-gap:24px;padding:24px!important}.detail .photo{grid-row:span 5}.catalog{max-height:none!important;grid-template-columns:repeat(3,minmax(0,1fr))!important;background:transparent!important;gap:24px!important;padding:24px!important}.place{border-radius:4px!important;display:flex;flex-direction:column}.place .body{padding:24px!important}.photo{margin:0!important;height:auto!important;aspect-ratio:4/3;min-height:0!important;position:relative;background:#e5e9dd!important;overflow:hidden}.photo-open{display:block;position:absolute;inset:0;width:100%;height:100%;border:0!important;padding:0!important;border-radius:0!important}.photo-open img{display:block;width:100%;height:100%;object-fit:cover;transition:transform .65s cubic-bezier(.22,1,.36,1)}.photo-open:hover img{transform:scale(1.04)}.photo figcaption{position:absolute;bottom:0;right:0;max-width:95%;background:#102e24bf;padding:4px 8px;font-size:10px;color:white}.photo figcaption a{color:white;overflow-wrap:anywhere}.photo .tag{z-index:1}.panel{border-radius:4px!important}.panelhead h2{font-size:clamp(28px,3vw,48px)!important;letter-spacing:-.035em}.panelhead{padding:24px!important}.sections .panel{margin-top:24px}.rail-motion{animation:railDash 2s linear infinite}@keyframes heroMotion{from{transform:scale(1)}to{transform:scale(1.06)}}@keyframes railDash{to{stroke-dashoffset:-24}}@media(max-width:1024px){.catalog{grid-template-columns:repeat(2,minmax(0,1fr))!important}}@media(max-width:650px){.catalog{grid-template-columns:1fr!important;padding:12px!important}.detail{display:block!important;padding:16px!important}.detail .photo{margin:12px 0!important}.mapbox{height:520px!important}.hero-copy{min-height:600px;padding:24px!important}.hero-numbers{flex-wrap:wrap}.hero-visual{height:100%!important}.photo-open{width:100%}.panelhead{padding:16px!important}}@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}'''
h=h.replace('</style></head>',css+'</style></head>')
assert re.search(r'const DATA=(.*?);const P=DATA\.p',h,re.S)[1]==match[1]
(out/'index.html').write_text(h,encoding='utf-8')
(out/'.nojekyll').touch()
(out/'build-report.json').write_text(json.dumps({'points':39,'links':63,'data_sha256':hashlib.sha256(match[1].encode()).hexdigest(),'photos':len(photos),'photo_errors':errors,'rail_features':sum(x['kind']=='rail' for x in geo),'road_features':sum(x['kind']=='road' for x in geo)},ensure_ascii=False,indent=2))
if errors:raise RuntimeError('Some photographs are missing: build is not ready for deployment')
,title,re.I):continue
        try:return photo_candidate(p,title)
        except Exception as exc:print('Candidate rejected:',title,str(exc),flush=True)
    raise ValueError('No suitable photo found for '+q)
def photo_candidate(p,explicit=None):
    title=known.get(p['id'])
    if not title:
        j=get(wiki,{'action':'query','prop':'pageimages','piprop':'name','redirects':1,'titles':p['en'],'format':'json'}).json()
        page=next(iter(j.get('query',{}).get('pages',{}).values()))
        name=page.get('pageimage')
        if not name:raise ValueError('No article lead photo for '+p['en'])
        title='File:'+name
    j=get(commons,{'action':'query','titles':title,'redirects':1,'prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':1440,'format':'json'}).json()
    page=next(iter(j['query']['pages'].values()))
    inf=page['imageinfo'][0];meta=inf['extmetadata']
    def field(k):return plain(meta.get(k,{}).get('value',''))
    license=field('LicenseShortName');author=field('Artist')
    if not (license.startswith('CC BY') or license in ('CC0','Public domain','PDM')):raise ValueError('Unsupported license '+license)
    if not author and license.startswith('CC BY'):raise ValueError('Missing artist')
    im=Image.open(io.BytesIO(get(inf.get('thumburl',inf['url'])).content)).convert('RGB');im.thumbnail((1440,1100))
    if min(im.size)<200:raise ValueError('Photo too small')
    name=p['id']+'.webp';im.save(assets/name,'WEBP',quality=83)
    return dict(url='assets/'+name,source=inf['descriptionurl'],author=author,license=license,licenseUrl=field('LicenseUrl'),file=page['title'])
for p in data['p']:
    if p['id']=='end' and 'air' in photos:photos['end']=photos['air'];continue
    try:photos[p['id']]=photo(p);print('PHOTO',p['id'],photos[p['id']]['file'],flush=True)
    except Exception as exc:errors.append(p['id']+': '+str(exc));print('PHOTO FAILED',errors[-1],flush=True)
    time.sleep(.25)
(assets/'photo-credits.json').write_text(json.dumps(photos,ensure_ascii=False,indent=2))
query='[out:json][timeout:120];(way["railway"~"^(rail|light_rail|narrow_gauge)$"](5.8,79.5,10,82);way["highway"~"^(motorway|trunk|primary)$"](5.8,79.5,10,82););out geom;'
geo=None
for url in ['https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter']:
    try:
        g=get(url,{'data':query}).json()
        if len(g.get('elements',[]))<50:raise ValueError('Incomplete network')
        geo=[]
        for w in g['elements']:
            pts=[[round(n['lon'],5),round(n['lat'],5)] for n in w.get('geometry',[])]
            if len(pts)>1:
                tags=w.get('tags',{})
                geo.append({'id':w['id'],'kind':'rail' if 'railway' in tags else 'road','name':tags.get('name:en',tags.get('name',tags.get('ref',''))),'points':pts})
        if not any(x['kind']=='rail' for x in geo) or not any(x['kind']=='road' for x in geo):raise ValueError('Missing network class')
        break
    except Exception as exc:print('GEO',str(exc),flush=True);geo=None
if geo is None:raise RuntimeError('No validated network data; do not deploy')
(assets/'network.json').write_text(json.dumps(geo,ensure_ascii=False,separators=(',',':')))
h=src
h=re.sub(r'<link rel="preconnect"[^>]+>|<link rel="stylesheet" href="https://fonts.googleapis.com[^>]+>','',h)
h=re.sub(r'<div class="hero-fallback".*?</div>(?=<img id="heroPhoto")','',h,flags=re.S)
h=re.sub(r'(<img id="heroPhoto"[^>]*?src=")[^"]+',r'\g<1>assets/bri.webp',h)
h=h.replace('Подробная карта OSM','Карта OSM в новом окне').replace('onclick="toggleRealMap()"','onclick="window.open(\'https://www.openstreetmap.org/#map=8/7.8/80.75\',\'_blank\',\'noopener\')"')
h=h.replace('Схема связей · нажми на линию, чтобы сравнить транспорт. Реальные рельсы и дороги — в режиме OSM.','Реальная сеть OSM — сплошные линии. Пунктир — плановые связи, не навигационная трасса. Наличие рельсов не означает действующее пассажирское сообщение.')
h=h.replace('Фото загружаются из внешних источников, в том числе Wikimedia/Wikipedia; для загрузки нужен интернет. Если фотография недоступна, есть ссылка на фотогалерею.','Фотографии хранятся локально. Авторство и лицензии указаны в карточках и реестре фотографий. Геометрия транспортной сети: © OpenStreetMap contributors, ODbL 1.0.')
pjs=json.dumps(photos,ensure_ascii=False).replace('</','<\\/')
gjs=json.dumps(geo,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
start=h.index('const cache={};const promises={};');end=h.index('function renderCatalog()',start)
h=h[:start]+'''const LOCAL_PHOTOS=PHOTOS_JSON, GEO=GEO_JSON;
function photoHTML(p){let x=LOCAL_PHOTOS[p.id];return x?'<figure class="photo"><button class="photo-open" onclick="openLocalPhoto(\\''+p.id+'\\')" aria-label="Увеличить фото"><img loading="lazy" decoding="async" alt="'+esc(p.n)+'" src="'+esc(x.url)+'"></button><span class="tag">'+esc(p.cat)+'</span><figcaption><a href="'+esc(x.source)+'" target="_blank" rel="noopener">'+esc(x.author)+' · '+esc(x.license)+'</a></figcaption></figure>':'<p class="photo-error">Фото не получено; требуется проверка.</p>'}
function openLocalPhoto(id){let p=by[id],x=LOCAL_PHOTOS[id];$('modalImg').src=x.url;$('modalImg').alt=p.n;$('modalTitle').textContent=p.n+' · '+x.author+' · '+x.license;$('modalSource').href=x.source;$('modal').showModal()}
function observePhotos(){}
function localNetwork(){return GEO.filter(w=>w.kind==='rail'?$('layerRail').checked:$('layerRoad').checked).map(w=>'<polyline points="'+w.points.map(([x,y])=>sx(x)+','+sy(y)).join(' ')+'" fill="none" stroke="'+(w.kind==='rail'?'#14604a':'#c89668')+'" stroke-width="'+(w.kind==='rail'?2.2:.8)+'" opacity="'+(w.kind==='rail'?.9:.55)+'" vector-effect="non-scaling-stroke"><title>'+esc(w.name|| (w.kind==='rail'?'Железнодорожная инфраструктура':'Автомобильная дорога'))+'</title></polyline>').join('')}
'''.replace('PHOTOS_JSON',pjs).replace('GEO_JSON',gjs)+h[end:]
needle='ШРИ-ЛАНКА</text>'+chr(36)+'{lines}'
assert needle in h
h=h.replace(needle,'ШРИ-ЛАНКА</text>'+chr(36)+'{localNetwork()}'+chr(36)+'{lines}')
h=h.replace('id="layerAll" type="checkbox" checked','id="layerAll" type="checkbox"')
h=h.replace(' Все связи</label>',' Схема всех связей</label>').replace(' Мой маршрут</label>',' Мой маршрут (схема)</label>')
h=h.replace('<footer>','<footer><a href="assets/photo-credits.json">Авторство фотографий</a> · <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors · ODbL 1.0</a><br>')
css='''body{background:#f5f2e9;color:#18392f}.topnav{border-radius:8px}header.hero{display:block!important;position:relative;min-height:min(760px,85vh);max-width:1600px;border-radius:4px;background:#18392f;isolation:isolate;color:#fff}.hero-visual{position:absolute!important;inset:0;z-index:-1;margin:0!important;height:100%;min-height:0!important}.hero-visual img{width:100%;height:100%;object-fit:cover;opacity:1!important;animation:heroMotion 15s cubic-bezier(.22,1,.36,1) both}.hero-visual:after{background:#122c2170!important}.hero-copy{position:relative;z-index:1;min-height:min(760px,85vh);max-width:850px;padding:clamp(24px,6vw,96px)!important;justify-content:center}.hero-copy h1{font-size:clamp(48px,8vw,112px)!important;line-height:.98!important;letter-spacing:-.055em!important;color:#fff!important}.hero-copy h1::first-line{color:#fff!important}.hero-copy p,.hero-copy .kicker,.hero-numbers span,.hero-numbers b{color:#fff!important}.hero-cta{background:#e8c981!important;color:#16382d!important}.workspace{display:block!important}.mapPanel{position:relative!important;top:auto!important;margin-bottom:32px}.mapbox{height:clamp(490px,78vh,850px)!important;background:#dce9e5}.map-hint{padding:10px 24px}.detail{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,.9fr);column-gap:24px;padding:24px!important}.detail .photo{grid-row:span 5}.catalog{max-height:none!important;grid-template-columns:repeat(3,minmax(0,1fr))!important;background:transparent!important;gap:24px!important;padding:24px!important}.place{border-radius:4px!important;display:flex;flex-direction:column}.place .body{padding:24px!important}.photo{margin:0!important;height:auto!important;aspect-ratio:4/3;min-height:0!important;position:relative;background:#e5e9dd!important;overflow:hidden}.photo-open{display:block;position:absolute;inset:0;width:100%;height:100%;border:0!important;padding:0!important;border-radius:0!important}.photo-open img{display:block;width:100%;height:100%;object-fit:cover;transition:transform .65s cubic-bezier(.22,1,.36,1)}.photo-open:hover img{transform:scale(1.04)}.photo figcaption{position:absolute;bottom:0;right:0;max-width:95%;background:#102e24bf;padding:4px 8px;font-size:10px;color:white}.photo figcaption a{color:white;overflow-wrap:anywhere}.photo .tag{z-index:1}.panel{border-radius:4px!important}.panelhead h2{font-size:clamp(28px,3vw,48px)!important;letter-spacing:-.035em}.panelhead{padding:24px!important}.sections .panel{margin-top:24px}.rail-motion{animation:railDash 2s linear infinite}@keyframes heroMotion{from{transform:scale(1)}to{transform:scale(1.06)}}@keyframes railDash{to{stroke-dashoffset:-24}}@media(max-width:1024px){.catalog{grid-template-columns:repeat(2,minmax(0,1fr))!important}}@media(max-width:650px){.catalog{grid-template-columns:1fr!important;padding:12px!important}.detail{display:block!important;padding:16px!important}.detail .photo{margin:12px 0!important}.mapbox{height:520px!important}.hero-copy{min-height:600px;padding:24px!important}.hero-numbers{flex-wrap:wrap}.hero-visual{height:100%!important}.photo-open{width:100%}.panelhead{padding:16px!important}}@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}'''
h=h.replace('</style></head>',css+'</style></head>')
assert re.search(r'const DATA=(.*?);const P=DATA\.p',h,re.S)[1]==match[1]
(out/'index.html').write_text(h,encoding='utf-8')
(out/'.nojekyll').touch()
(out/'build-report.json').write_text(json.dumps({'points':39,'links':63,'data_sha256':hashlib.sha256(match[1].encode()).hexdigest(),'photos':len(photos),'photo_errors':errors,'rail_features':sum(x['kind']=='rail' for x in geo),'road_features':sum(x['kind']=='road' for x in geo)},ensure_ascii=False,indent=2))
if errors:raise RuntimeError('Some photographs are missing: build is not ready for deployment')
