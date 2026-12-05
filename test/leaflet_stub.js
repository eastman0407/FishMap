window.L=(function(){const chain=o=>Object.assign(o,{addTo(g){if(g&&g._items)g._items.push(o);return o},on(ev,fn){if(typeof ev==='string'&&fn)(o._h=o._h||{})[ev]=fn;return o},fire(ev,e){if(o._h&&o._h[ev])o._h[ev](e||{});return o},bindTooltip(){return o},unbindTooltip(){return o},openTooltip(){return o}});
const handlers={};const R=6378137;
function proj(ll,z){const la=ll.lat!==undefined?ll.lat:ll[0],lo=ll.lng!==undefined?ll.lng:ll[1];const s=256*Math.pow(2,z);
 return{x:(lo+180)/360*s,y:(1-Math.log(Math.tan(la*Math.PI/180)+1/Math.cos(la*Math.PI/180))/Math.PI)/2*s};}
function unproj(p,z){const x=p.x!==undefined?p.x:p[0],y=p.y!==undefined?p.y:p[1];const s=256*Math.pow(2,z);const lo=x/s*360-180;const n=Math.PI-2*Math.PI*y/s;return{lat:180/Math.PI*Math.atan(0.5*(Math.exp(n)-Math.exp(-n))),lng:lo};}
const map={_z:16,_c:{lat:34.92,lng:128.07},getSize(){const e=document.getElementById('map');return{x:e.clientWidth,y:e.clientHeight}},
getZoom(){return this._z},getMinZoom(){return this.options&&this.options.minZoom!=null?this.options.minZoom:0},getMaxZoom(){return this._tileMaxZoom!=null?this._tileMaxZoom:18},getCenter(){return this._c},getZoomScale(a,b){return Math.pow(2,a-b)},project:proj,unproject:unproj,
containerPointToLatLng(p){const s=this.getSize(),c=proj(this._c,this._z);return unproj({x:c.x+(p.x!==undefined?p.x:p[0])-s.x/2,y:c.y+(p.y!==undefined?p.y:p[1])-s.y/2},this._z)},
latLngToContainerPoint(ll){if(Array.isArray(ll))ll={lat:ll[0],lng:ll[1]};const s=this.getSize(),c=proj(this._c,this._z),q=proj(ll,this._z);return{x:q.x-c.x+s.x/2,y:q.y-c.y+s.y/2}},
on(ev,f){ev.split(' ').forEach(e=>(handlers[e]=handlers[e]||[]).push(f));return this},fire(e,a){(handlers[e]||[]).forEach(f=>f(a))},
setView(){return this},createPane(){return{style:{}}},panTo(c){window.__panned=(window.__panned||0)+1;this._c={lat:c[0],lng:c[1]};},
fitBounds(b,options={}){
  const bounds=Array.isArray(b)?L.latLngBounds(b):b;
  const s=bounds.getSouth(), n=bounds.getNorth(), w=bounds.getWest(), e=bounds.getEast();
  this._c={lat:(s+n)/2,lng:(w+e)/2};
  const size=this.getSize(), scale=Math.min(size.x*360/(256*(e-w)),size.y*170/(256*(n-s)));
  this._z=Math.max(5,Math.min(options.maxZoom??18,Math.floor(Math.log2(scale))));
  this.fire('movestart');this.fire('moveend');return this;
},
setZoom(z){this._z=z;this.fire('moveend');return this},flyTo(c,z){this._c={lat:c[0]!==undefined?c[0]:c.lat,lng:c[1]!==undefined?c[1]:c.lng};if(z)this._z=z;this.fire('movestart');this.fire('moveend');},invalidateSize(){},removeLayer(l){if(l&&l.remove)l.remove()},attributionControl:{addAttribution(){}},
panBy(dx,dy){if(Array.isArray(dx)){dy=dx[1];dx=dx[0];}const c=proj(this._c,this._z);this._c=unproj({x:c.x+dx,y:c.y+dy},this._z);this.fire('movestart');this.fire('moveend');},
getBounds(){const s=this.getSize();const a=this.containerPointToLatLng([0,s.y]),b=this.containerPointToLatLng([s.x,0]);const B=(S,N,Wd,E)=>({getSouth:()=>S,getNorth:()=>N,getWest:()=>Wd,getEast:()=>E,pad(r){const dl=(N-S)*r,dw=(E-Wd)*r;return B(S-dl,N+dl,Wd-dw,E+dw)},contains(o){return o.getSouth()>=S&&o.getNorth()<=N&&o.getWest()>=Wd&&o.getEast()<=E}});return B(a.lat,b.lat,a.lng,b.lng)}};
return{canvas(){return{}},circleMarker(ll,o){window.__rocks=(window.__rocks||[]);window.__rocks.push(o.color);return chain({})},map(id,o){map.options=o||{};window._map=map;return map},tileLayer(url,o){if(o&&o.maxZoom!=null)map._tileMaxZoom=map._tileMaxZoom!=null?Math.min(map._tileMaxZoom,o.maxZoom):o.maxZoom;return chain({})},
latLngBounds(a,b){
  const points=b===undefined?a:[a,b];
  const lat=points.map(p=>p[0]), lng=points.map(p=>p[1]);
  const S=Math.min(...lat),N=Math.max(...lat),Wd=Math.min(...lng),E=Math.max(...lng);
  const B={getSouth:()=>S,getNorth:()=>N,getWest:()=>Wd,getEast:()=>E,pad(){return B},contains(o){if(Array.isArray(o))return o[0]>=S&&o[0]<=N&&o[1]>=Wd&&o[1]<=E;return o.getSouth()>=S&&o.getNorth()<=N&&o.getWest()>=Wd&&o.getEast()<=E}};
  return B;
},
marker(ll,o){window.__markers=(window.__markers||0)+1;const m=chain({options:o||{},setLatLng(x){m._ll=x},getLatLng(){const x=m._ll||[0,0];return Array.isArray(x)?{lat:x[0],lng:x[1]}:x}});m._ll=ll;return m},divIcon(o){return{options:o||{}}},imageOverlay(url,bb,o){let pane=document.getElementById('__ovPane'); if(!pane){pane=document.createElement('div');pane.id='__ovPane';pane.className='leaflet-overlay-pane';pane.style.cssText='position:absolute;inset:0;z-index:400;pointer-events:none';(document.getElementById('map')||document.body).appendChild(pane);} const img=document.createElement('img'); img.src=url; pane.appendChild(img); window.__ovs=(window.__ovs||0)+1; return chain({options:o||{},_image:img,_bounds:bb,remove(){img.remove()}});},circle(ll,o){return chain({options:o||{},_ll:ll,setLatLng(){},setRadius(){}})},layerGroup(){const g=chain({clearLayers(){window.__rocks=[];g._items=[]},getLayers(){return g._items}});g._items=[];return g},polygon(r,o){const p={on(){return p},addTo(l){(l._items=l._items||[]).push({r,o});return p}};return p},DomEvent:{stopPropagation(){}}};})();
