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
function photoMarkers(m){
 if(!el("mapPhotos").checked)return;
 const scale=box[2]/560, W=64*scale,H=49*scale, gap=7*scale, occupied=[];
 let nodes=[...m.querySelectorAll("g[data-place]")].map(g=>{const p=by[g.dataset.place],c=g.querySelector("circle");return {g,p,x:+c.getAttribute("cx"),y:+c.getAttribute("cy"),r:+c.getAttribute("r")}}).filter(x=>!transit(x.p)&&photoPath(x.p));
 const centerPriority=["pol","dam","rit","kan","nuw","hor","ell","uda","mir","gal","hik","anu","sig","pid","bri","hap","yal","hir"];
 nodes.sort((a,b)=>(b.p.id===active)-(a.p.id===active)||order.includes(b.p.id)-order.includes(a.p.id)||(centerPriority.indexOf(a.p.id)<0?99:centerPriority.indexOf(a.p.id))-(centerPriority.indexOf(b.p.id)<0?99:centerPriority.indexOf(b.p.id)));
 const defs=s("defs");m.prepend(defs);const layer=s("g",{id:"photo-markers-v4"},m);
 const allNodes=[...m.querySelectorAll("g[data-place]")].map(g=>{let c=g.querySelector("circle");return{x:+c.getAttribute("cx"),y:+c.getAttribute("cy"),r:+c.getAttribute("r")}});
 const intersects=(a,b)=>a.x<b.x+b.w+gap&&a.x+a.w+gap>b.x&&a.y<b.y+b.h+gap&&a.y+a.h+gap>b.y;
 const visible=n=>n.x>=box[0]&&n.x<=box[0]+box[2]&&n.y>=box[1]&&n.y<=box[1]+box[3];
 const limit=box[2]>400?14:box[2]>220?20:30;
 for(const n of nodes){if(!visible(n)||occupied.length>=limit)continue;
   let rect=null;
   const dirs=n.x<box[0]+box[2]/2?[[-1,0],[1,0],[-1,-1],[1,-1],[-1,1],[1,1],[0,-1],[0,1]]:[[1,0],[-1,0],[1,-1],[-1,-1],[1,1],[-1,1],[0,-1],[0,1]];
   for(const ring of [1,2,3,4]){
    for(const [dx,dy] of dirs){let rx=n.x+(dx===0?-W/2:dx>0?(12+(ring-1)*23)*scale:-W-(12+(ring-1)*23)*scale),ry=n.y+(dy===0?-H/2:dy>0?(12+(ring-1)*18)*scale:-H-(12+(ring-1)*18)*scale);let q={x:rx,y:ry,w:W,h:H};
      if(rx<box[0]+4*scale||ry<box[1]+4*scale||rx+W>box[0]+box[2]-4*scale||ry+H>box[1]+box[3]-4*scale)continue;
      if(occupied.some(o=>intersects(q,o))||allNodes.some(o=>o.x>rx-gap&&o.x<rx+W+gap&&o.y>ry-gap&&o.y<ry+H+gap))continue;rect=q;break;
    }if(rect)break;
   }
   if(!rect)continue;occupied.push(rect);
   const p=n.p, selected=order.includes(p.id),current=active===p.id;
   const g=s("g",{"data-photo-place":p.id,role:"button",tabindex:0,"aria-label":p.n+" — фото на карте",class:"photo-pin-v4"},layer);
   const t=s("title",{},g);t.textContent=p.n;
   const gx=Math.max(rect.x,Math.min(n.x,rect.x+W)),gy=Math.max(rect.y,Math.min(n.y,rect.y+H));
   s("line",{x1:n.x,y1:n.y,x2:gx,y2:gy,stroke:current?"#a96b36":"#789083","stroke-width":1.1,"vector-effect":"non-scaling-stroke","pointer-events":"none"},g);
   const id="photo-clip-"+p.id;
   const cp=s("clipPath",{id},defs);s("rect",{x:rect.x+2*scale,y:rect.y+2*scale,width:W-4*scale,height:H-4*scale,rx:4*scale},cp);
   s("rect",{x:rect.x,y:rect.y,width:W,height:H,rx:5*scale,fill:"#fcfaf1",stroke:current?"#bd7837":selected?"#22644c":"#fff","stroke-width":current?3:2,"vector-effect":"non-scaling-stroke",class:"pin-frame"},g);
   s("image",{href:photoPath(p),x:rect.x+2*scale,y:rect.y+2*scale,width:W-4*scale,height:H-4*scale,preserveAspectRatio:"xMidYMid slice","clip-path":"url(#"+id+")","pointer-events":"none"},g);
   if(selected){s("circle",{cx:rect.x+W-8*scale,cy:rect.y+8*scale,r:5*scale,fill:"#24624d",stroke:"white","stroke-width":1,"vector-effect":"non-scaling-stroke"},g);const check=s("text",{x:rect.x+W-8*scale,y:rect.y+10.2*scale,"text-anchor":"middle",fill:"#fff","font-size":7*scale},g);check.textContent="✓"}
   const label=s("text",{x:rect.x+W/2,y:rect.y+H+10*scale,"font-size":9*scale,"font-weight":600,"text-anchor":"middle",fill:"#264437",stroke:"#f6f7ee","stroke-width":2.5*scale,"paint-order":"stroke"},g);label.textContent=p.n.split(" · ")[0].length>17?p.n.split(" · ")[0].slice(0,16)+"…":p.n.split(" · ")[0];
   n.g.querySelector("text[paint-order]")?.setAttribute("visibility","hidden");
   g.addEventListener("click",e=>{e.stopPropagation();focusPlace(p.id,true)});
   g.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();focusPlace(p.id,true)}});
 }
}
renderMap=function(){originalMap();let m=el("map");if(!m||el("workspace").hidden)return;terrainLayer(m);photoMarkers(m);};
function scrollToMap(){const target=el("map").closest(".mapbox"),nav=document.querySelector(".topnav");if(!target)return;const y=target.getBoundingClientRect().top+window.scrollY-(nav?.getBoundingClientRect().height||70)-14;window.scrollTo({top:Math.max(0,y),behavior:matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth"});}
focusPlace=function(id,fromMap=false){if(!by[id])return;if(el("workspace").hidden)window.atlasTab("places",false);active=id;const p=by[id];
 if(transit(p))el("mapStations").checked=true;
 if(el("mapCategory").value!=="Все"&&el("mapCategory").value!==p.cat)el("mapCategory").value="Все";
 if(onlySelected&&!order.includes(id)){onlySelected=false;el("only").textContent="Только выбранные"}
 if(!fromMap){let xy=coords(p);const w=230,h=w*670/560;box=[xy[0]-w/2,xy[1]-h/2,w,h]}
 renderMap();renderDetail();if(!fromMap&&!document.body.classList.contains("map-expanded"))requestAnimationFrame(scrollToMap);
 if(fromMap&&innerWidth<900&&!document.body.classList.contains("map-expanded")){el("detail").scrollIntoView({block:"nearest",behavior:matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth"})}
};
 // Existing SVG markers should not re-center the map while browsing it.
 const orig=renderMap;renderMap=function(){orig();el("map").querySelectorAll("g[data-place]").forEach(g=>{g.setAttribute("onclick","focusPlace('"+g.dataset.place+"',true)");g.setAttribute("onkeydown","if(event.key==='Enter'||event.key===' '){event.preventDefault();focusPlace('"+g.dataset.place+"',true)}")})};
 const dragStop=()=>{if(!el("workspace").hidden)renderMap()};el("map").addEventListener("pointerup",dragStop);el("map").addEventListener("pointercancel",dragStop);
 el("map").addEventListener("wheel",e=>{e.preventDefault();zoomMap(e.deltaY<0?1.18:1/1.18)},{passive:false});
 const mapPanel=document.querySelector(".mapPanel");
 mapPanel.querySelector(".panelhead h2").textContent="Остров и места";
 const hint=mapPanel.querySelector(".map-hint");hint.innerHTML="Фотопревью — достопримечательности. Вокзалы и аэропорт скрыты по умолчанию. Сплошные линии — обобщённая инфраструктура Natural Earth; пунктир — схема маршрута. <a href='https://registry.opendata.aws/terrain-tiles/' target='_blank' rel='noopener'>Рельеф: Mapzen / AWS Terrain Tiles</a> · <a href='https://github.com/tilezen/joerd/blob/master/docs/attribution.md' target='_blank' rel='noopener'>Источники высот</a>.";
 const legend=mapPanel.querySelector(".legend");legend.insertAdjacentHTML("beforeend",'<span class="terrain-key"><i></i> Низины → горы</span>');
 const catalog=el("catalog-panel");catalog.querySelector(".panelhead h2").textContent="Что хочется увидеть";
 const filter=catalog.querySelector("#filter");[...filter.options].filter(o=>o.value==="Транспорт").forEach(o=>o.remove());
 const transportNote=document.createElement("details");transportNote.className="transit-explanation";transportNote.innerHTML='<summary>Служебные точки: вокзалы и аэропорт</summary><p>Это не достопримечательности. Веянгода, Хабарана, Нану-Оя, Охия, Демодара и Коломбо Fort используются для пересадок. Они остаются в транспортной сети и в ранее выбранном маршруте. Выбирать их ради осмотра не нужно.</p><button type="button" class="transit-open">Перейти к транспорту →</button>';catalog.querySelector(".panelhead").append(transportNote);transportNote.querySelector("button").onclick=()=>window.atlasTab("route");
 renderAll();
})();
