/* Promotional first-track previews from the public iTunes Search API. Audio is streamed, never cached or downloaded. */
(function(root){'use strict';
const normalize=v=>String(v||'').normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^\p{L}\p{N}]/gu,'');
const same=(x,y)=>normalize(x)===normalize(y)&&!!normalize(x);
const year=v=>String(v||'').slice(0,4);
const number=v=>/^\d+$/.test(String(v||''))?Number(v):null;
function matchAlbum(a,rows){
 const count=number(a.track_count),y=year(a.date);
 const found=rows.filter(r=>r.wrapperType==='collection'&&r.collectionType==='Album'&&same(r.collectionName,a.title)&&same(r.artistName,a.artist)&&Number.isSafeInteger(r.collectionId)&&r.collectionId>0&&(!/^\d{4}$/.test(y)||year(r.releaseDate)===y)&&(!count||r.trackCount===count));
 return found[0]||null;
}
function sourceURL(value){try{const u=new URL(value);if(u.protocol==='https:'&&(/(^|\.)itunes\.apple\.com$/.test(u.hostname)||/(^|\.)mzstatic\.com$/.test(u.hostname))&&!u.username&&!u.password&&!u.port)return u.href}catch{}return null}
function storeURL(value){try{const u=new URL(value);if(u.protocol==='https:'&&['music.apple.com','itunes.apple.com'].includes(u.hostname)&&!u.username&&!u.password&&!u.port&&/\/album\//.test(u.pathname)){u.searchParams.set('app','itunes');return u.href}}catch{}return null}
function firstTrack(a,collection,rows){
 const t=rows.find(r=>r.wrapperType==='track'&&r.kind==='song'&&r.collectionId===collection.collectionId&&r.discNumber===1&&r.trackNumber===1&&same(r.collectionName,a.title));
 if(!t)return null;const url=sourceURL(t.previewUrl),store=storeURL(t.trackViewUrl)||storeURL(collection.collectionViewUrl);
 return url&&store?{url,store,title:t.trackName||'Faixa 1'}:null;
}
// JSONP is Apple's documented cross-site Search API mechanism; URLs are constructed only for Apple's fixed API host.
let seq=0;function request(path,params){return new Promise(resolve=>{const callback='__needleItunes'+(++seq),script=document.createElement('script');let done=false;const finish=rows=>{if(done)return;done=true;clearTimeout(timer);script.remove();delete root[callback];resolve(Array.isArray(rows)?rows:[])};root[callback]=data=>finish(data?.results);script.onerror=()=>finish([]);const timer=setTimeout(()=>finish([]),6500);script.src='https://itunes.apple.com/'+path+'?'+new URLSearchParams({...params,country:'PT',callback});document.head.append(script)})}
const entries=new Map();let selectionTimer;
function prepare(a){if(!a)return Promise.resolve(null);const key=a.id+'|'+a.title+'|'+a.artist;const previous=entries.get(key);if(previous&&Date.now()-previous.at<600000)return previous.promise;const entry={at:Date.now(),value:null,promise:null};entry.promise=(async()=>{const rows=await request('search',{term:a.artist+' '+a.title,media:'music',entity:'album',limit:'25'});const c=matchAlbum(a,rows);if(!c)return null;return firstTrack(a,c,await request('lookup',{id:String(c.collectionId),entity:'song',limit:'200'}))})().then(value=>(entry.value=value,value)).catch(()=>null);entries.set(key,entry);if(entries.size>20)entries.delete(entries.keys().next().value);return entry.promise}
function warm(a){clearTimeout(selectionTimer);if(!a)return;selectionTimer=setTimeout(()=>prepare(a),220)}
let session=null;const badge='https://marketing.services.apple/api/storage/images/64e3de01fe821600071349d4/en-us-large%401x.png';
function stop(){const s=session;if(!s)return;session=null;clearInterval(s.timer);clearTimeout(s.timeout);s.audio?.pause();if(s.audio){s.audio.removeAttribute('src');s.audio.load()}s.panel?.remove()}
function attach(parent){if(session?.panel&&parent)parent.append(session.panel)}
function start(a){stop();clearTimeout(selectionTimer);if(!a)return;const s={audio:null,panel:null,timer:null,timeout:null};session=s;
 const key=a.id+'|'+a.title+'|'+a.artist;
 function ready(p){if(session!==s||!p||document.hidden){if(session===s)stop();return}const audio=new Audio();s.audio=audio;audio.preload='none';audio.src=p.url;try{audio.volume=0}catch{};
  const panel=document.createElement('aside');s.panel=panel;panel.className='reveal-preview';panel.setAttribute('aria-label','Pré-escuta da primeira faixa');
  const text=document.createElement('div');text.className='preview-caption';const title=document.createElement('strong');title.textContent=p.title;const credit=document.createElement('small');credit.textContent='Pré-escuta · provided courtesy of iTunes';text.append(title,credit);
  const link=document.createElement('a');link.href=p.store;link.target='_blank';link.rel='noopener noreferrer';link.setAttribute('aria-label','Obter no iTunes Store');const img=document.createElement('img');img.src=badge;img.alt='Get it on iTunes Store';img.width=120;link.append(img);
  const toggle=document.createElement('button');toggle.type='button';toggle.className='preview-toggle';toggle.textContent='×';toggle.title='Parar pré-escuta';toggle.setAttribute('aria-label',toggle.title);toggle.onclick=stop;panel.append(text,link,toggle);panel.addEventListener('click',e=>e.stopPropagation());
  (document.querySelector('.daily-reveal-stage')||document.body).append(panel);
  // Use media time, not the length of the visual sequence; never exceed 30 seconds of the preview.
  const tick=()=>{if(session!==s)return;const t=audio.currentTime||0;const end=Math.min(30,Number.isFinite(audio.duration)&&audio.duration>0?audio.duration:30);if(t>=end){stop();return}const gain=Math.max(0,Math.min(1,t/1.1,(end-t)/1.3))*.75;try{audio.volume=gain}catch{}};
  audio.addEventListener('timeupdate',tick);audio.addEventListener('ended',stopIfCurrent);audio.addEventListener('error',stopIfCurrent);function stopIfCurrent(){if(session===s)stop()}
  function play(){if(session!==s)return;toggle.textContent='×';toggle.title='Parar pré-escuta';toggle.setAttribute('aria-label',toggle.title);toggle.onclick=stop;let result;try{result=audio.play()}catch{blocked();return}Promise.resolve(result).then(()=>{if(session!==s)return;clearInterval(s.timer);s.timer=setInterval(tick,35);clearTimeout(s.timeout);s.timeout=setTimeout(stopIfCurrent,45000)}).catch(blocked)}
  function blocked(){if(session!==s)return;toggle.textContent='▶';toggle.title='Reproduzir pré-escuta';toggle.setAttribute('aria-label',toggle.title);toggle.onclick=play;clearTimeout(s.timeout);s.timeout=setTimeout(stopIfCurrent,15000)}
  play();
 }
 const cached=entries.get(key);if(cached?.value)ready(cached.value);else prepare(a).then(ready);
}
if(typeof document!=='undefined'){document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});root.addEventListener('pagehide',stop)}
root.NeedlePreview={warm,start,stop,attach,prepare};if(typeof module!=='undefined')module.exports={matchAlbum,firstTrack,sourceURL,storeURL};
})(typeof window!=='undefined'?window:globalThis);
