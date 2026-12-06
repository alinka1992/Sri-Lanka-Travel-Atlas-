/* Map v4. Tourist places and transport are separate presentation layers; original dataset is preserved. */
(function(){
"use strict";
const el=id=>document.getElementById(id), svgNS="http://www.w3.org/2000/svg";
const originalMap=renderMap, originalFocus=focusPlace;
const transit=p=>p.cat==="Транспорт";
const photoPath=p=>LOCAL_PHOTOS[p.id]?.url;
let terrainReady=false,terrainFailed=false;
const img=new Image();
img.onload=()=>{terrainReady=true;renderMap()};
img.onerror=()=>{terrainFailed=true;const c=el("mapTerrain");if(c){c.checked=false;c.disabled=true;c.parentElement.title="Файл рельефа пока недоступен"}};
img.src="assets/terrain-v4.webp";
function s(tag,attrs={},parent){const n=document.createElementNS(svgNS,tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));if(parent)parent.append(n);return n}
function terrainLayer(m){if(!terrainReady||!el("mapTerrain").checked)return;let defs=s("defs");m.prepend(defs);const clip=s("clipPath",{id:"terrainLandClip"},defs);outline.forEach(points=>s("polygon",{points},clip));const l=s("image",{id:"terrain-v4-image",href:"assets/terrain-v4.webp",x:sx(79.5),y:sy(10),width:sx(82)-sx(79.5),height:sy(5.8)-sy(10),preserveAspectRatio:"none","clip-path":"url(#terrainLandClip)","pointer-events":"none"});const firstLabel=[...m.children].find(n=>n.tagName==="text");if(firstLabel)m.insertBefore(l,firstLabel);else m.append(l)}
// One temporary preview, never a permanent photo or a selection badge.
const mapBox=el("map").closest(".mapbox");
const preview=document.createElement("div");
preview.className="map-hover-preview";preview.id="map-hover-preview";preview.hidden=true;
preview.setAttribute("role","tooltip");mapBox.append(preview);
let touchId=null;
function hidePreview(){preview.hidden=true;preview.replaceChildren();touchId=null}
function showPreview(id,marker){if(!el("mapPhotos").checked||!by[id]||transit(by[id])||!photoPath(by[id])){hidePreview();return}
 const p=by[id],asset=LOCAL_PHOTOS[id];
 preview.innerHTML='<img src="'+esc(asset.url)+'" alt="'+esc(p.n)+'"><div><strong>'+esc(p.n)+'</strong><span>'+esc(p.cat)+'</span><small>'+esc(asset.author||"")+' · '+esc(asset.license||"")+'</small></div>';
 preview.hidden=false;const c=marker.querySelector("circle"),r=c.getBoundingClientRect(),m=mapBox.getBoundingClientRect();
 const pw=preview.offsetWidth,ph=preview.offsetHeight;let x=r.left+r.width/2-m.left-pw/2,y=r.top-m.top-ph-12;
 if(y<8)y=r.bottom-m.top+12;
 preview.style.left=Math.max(8,Math.min(x,m.width-pw-8))+"px";
 preview.style.top=Math.max(8,Math.min(y,m.height-ph-8))+"px";
}
function photoMarkers(m){
 hidePreview();
 m.querySelectorAll("g[data-place]").forEach(g=>{
  const id=g.dataset.place; if(!by[id])return;
  // Suppress legacy number badges; the dot color still denotes route selection.
  g.querySelectorAll("text:not([paint-order])").forEach(t=>t.remove());
  g.querySelector("title")?.remove();
  g.setAttribute("onclick","");g.setAttribute("onkeydown","");
  if(transit(by[id]))return;
  g.addEventListener("pointerenter",e=>{if(e.pointerType==="mouse"||e.pointerType==="pen")showPreview(id,g)});
  g.addEventListener("pointerleave",e=>{if(e.pointerType==="mouse"||e.pointerType==="pen")hidePreview()});
  g.addEventListener("focus",()=>showPreview(id,g));g.addEventListener("blur",hidePreview);
  g.addEventListener("click",e=>{e.stopPropagation();if(matchMedia("(hover: none)").matches||e.pointerType==="touch"){if(touchId===id){hidePreview()}else{showPreview(id,g);touchId=id}}});
  g.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();showPreview(id,g)}if(e.key==="Escape")hidePreview()});
 });
}
mapBox.addEventListener("pointerdown",e=>{if(!e.target.closest("g[data-place]"))hidePreview()});
document.addEventListener("keydown",e=>{if(e.key==="Escape")hidePreview()});
window.addEventListener("resize",hidePreview);
renderMap=function(){originalMap();let m=el("map");if(!m||el("workspace").hidden)return;terrainLayer(m);photoMarkers(m);};
function scrollToMap(){const target=el("map").closest(".mapbox"),nav=document.querySelector(".topnav");if(!target)return;const y=target.getBoundingClientRect().top+window.scrollY-(nav?.getBoundingClientRect().height||70)-14;window.scrollTo({top:Math.max(0,y),behavior:matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth"});}
focusPlace=function(id,fromMap=false){if(!by[id])return;if(el("workspace").hidden)window.atlasTab("places",false);active=id;const p=by[id];
 if(transit(p))el("mapStations").checked=true;
 if(el("mapCategory").value!=="Все"&&el("mapCategory").value!==p.cat)el("mapCategory").value="Все";
 if(onlySelected&&!order.includes(id)){onlySelected=false;el("only").textContent="Только выбранные"}
 if(!fromMap){let xy=coords(p);const w=230,h=w*670/560;box=[xy[0]-w/2,xy[1]-h/2,w,h]}
 renderMap();renderDetail();if(!fromMap&&!document.body.classList.contains("map-expanded"))requestAnimationFrame(scrollToMap);
 
};
 // Redraw after panning only; do not destroy markers during a tap.
 let startedDrag=false;
 el("map").addEventListener("pointerdown",e=>{startedDrag=!e.target.closest("g[data-place]")});
 const dragStop=()=>{if(startedDrag&&!el("workspace").hidden)renderMap();startedDrag=false};
 el("map").addEventListener("pointerup",dragStop);el("map").addEventListener("pointercancel",dragStop);
 el("map").addEventListener("wheel",e=>{e.preventDefault();zoomMap(e.deltaY<0?1.18:1/1.18)},{passive:false});
 const mapPanel=document.querySelector(".mapPanel");
 mapPanel.querySelector(".panelhead h2").textContent="Остров и места";
 const hint=mapPanel.querySelector(".map-hint");hint.innerHTML="Наведи курсор на точку, чтобы увидеть фото (на телефоне — нажми). Зелёная точка означает место в маршруте; серая — не выбрано. Вокзалы и аэропорт скрыты по умолчанию. Сплошные линии — обобщённая инфраструктура Natural Earth; пунктир — схема маршрута. <a href='https://registry.opendata.aws/terrain-tiles/' target='_blank' rel='noopener'>Рельеф: Mapzen / AWS Terrain Tiles</a> · <a href='https://github.com/tilezen/joerd/blob/master/docs/attribution.md' target='_blank' rel='noopener'>Источники высот</a>.";
 const legend=mapPanel.querySelector(".legend");legend.insertAdjacentHTML("beforeend",'<span class="terrain-key"><i></i> Низины → горы</span>');
 const catalog=el("catalog-panel");catalog.querySelector(".panelhead h2").textContent="Что хочется увидеть";
 const filter=catalog.querySelector("#filter");[...filter.options].filter(o=>o.value==="Транспорт").forEach(o=>o.remove());
 const transportNote=document.createElement("details");transportNote.className="transit-explanation";transportNote.innerHTML='<summary>Служебные точки: вокзалы и аэропорт</summary><p>Это не достопримечательности. Веянгода, Хабарана, Нану-Оя, Охия, Демодара и Коломбо Fort используются для пересадок. Они остаются в транспортной сети и в ранее выбранном маршруте. Выбирать их ради осмотра не нужно.</p><button type="button" class="transit-open">Перейти к транспорту →</button>';catalog.querySelector(".panelhead").append(transportNote);transportNote.querySelector("button").onclick=()=>window.atlasTab("route");
 renderAll();
})();
