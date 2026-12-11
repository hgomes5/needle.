/* Authentic vinyl artwork: bounded warmup, expiry and fallback. No API credentials in browser. */
(function(root){
 'use strict';
 const providers={fanart:{name:'Fanart.tv',hosts:['fanart.tv']},discogs:{name:'Discogs',hosts:['discogs.com','discogsusercontent.com']},caa:{name:'Cover Art Archive',hosts:['coverartarchive.org','archive.org']}};
 const warm=new Map();let index={};
 function validURL(raw,hosts){try{const u=new URL(raw);return u.protocol==='https:'&&!u.username&&!u.password&&hosts.some(h=>u.hostname===h||u.hostname.endsWith('.'+h))?u.href:null}catch{return null}}
 function setIndex(doc){index=doc&&typeof doc.art==='object'&&doc.art?doc.art:{};for(const [id,item] of warm)if(index[id]?.url!==item.url)warm.delete(id)}
 function get(a,now=Date.now()){const r=index[a?.id];if(!r||!Object.hasOwn(providers,r.provider)||!a.mbid||r.mbid!==a.mbid)return null;const p=providers[r.provider],url=validURL(r.url,p.hosts),source=validURL(r.source,r.provider==='caa'?['musicbrainz.org','coverartarchive.org','archive.org']:p.hosts);if(!url||!source)return null;if(r.provider==='discogs'&&(!r.expires_at||!(Date.parse(r.expires_at)>now)))return null;return {...r,url,source,name:p.name,credit:r.provider==='discogs'?'Data provided by Discogs':String(r.credit||p.name).slice(0,120)}}
 function prepare(a){const r=get(a);if(!r)return null;const prior=warm.get(a.id);if(prior?.url===r.url)return prior;const img=new Image();img.alt='';img.decoding='async';img.referrerPolicy='no-referrer';const item={url:r.url,img,ready:false};warm.set(a.id,item);img.onload=()=>{item.ready=img.naturalWidth>=350&&img.naturalHeight>=350;};img.onerror=()=>{warm.delete(a.id)};img.src=r.url;if(img.complete&&img.naturalWidth>=350&&img.naturalHeight>=350)item.ready=true;while(warm.size>8)warm.delete(warm.keys().next().value);return item}
 function attach(a,disc,onReady,canUse){const r=get(a),item=prepare(a);if(!r||!item)return;let used=false;const ready=()=>{if(used||!canUse()||!item.img.naturalWidth||get(a)?.url!==r.url)return;used=true;const img=item.img;img.className='authentic-vinyl-image';img.draggable=false;disc.append(img);disc.classList.add('authentic-vinyl');onReady(r)};if(item.ready)ready();else item.img.addEventListener('load',ready,{once:true})}
 root.NeedleVinylArt={setIndex,get,prepare,attach};
 if(typeof module!=='undefined')module.exports=root.NeedleVinylArt;
})(typeof window==='undefined'?globalThis:window);
