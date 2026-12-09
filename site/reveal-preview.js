/* Promotional first-track previews from the public iTunes Search API. Audio is streamed, never cached or downloaded. */
(function(root){'use strict';
const normalize=v=>String(v||'').normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^\p{L}\p{N}]/gu,'');
const same=(x,y)=>normalize(x)===normalize(y)&&!!normalize(x);
const year=v=>String(v||'').slice(0,4);
const number=v=>/^\d+$/.test(String(v||''))?Number(v):null;
function albumCandidates(a,rows){
 const count=number(a.track_count),y=year(a.date);
 const found=rows.filter(r=>r.wrapperType==='collection'&&r.collectionType==='Album'&&same(r.collectionName,a.title)&&same(r.artistName,a.artist)&&Number.isSafeInteger(r.collectionId)&&r.collectionId>0);
 const score=r=>(year(r.releaseDate)===y?4:0)+(count&&Number(r.trackCount)===count?2:0);
 return found.sort((x,y)=>score(y)-score(x));
}
function matchAlbum(a,rows){return albumCandidates(a,rows)[0]||null}
function sourceURL(value){try{const u=new URL(value);if(u.protocol==='https:'&&(/(^|\.)itunes\.apple\.com$/.test(u.hostname)||/(^|\.)mzstatic\.com$/.test(u.hostname))&&!u.username&&!u.password&&!u.port)return u.href}catch{}return null}
function storeURL(value){try{const u=new URL(value);if(u.protocol==='https:'&&['music.apple.com','itunes.apple.com'].includes(u.hostname)&&!u.username&&!u.password&&!u.port&&/\/album\//.test(u.pathname)){u.searchParams.set('app','itunes');return u.href}}catch{}return null}
function firstTrack(a,collection,rows){
 const t=rows.find(r=>r.wrapperType==='track'&&r.kind==='song'&&r.collectionId===collection.collectionId&&r.discNumber===1&&r.trackNumber===1&&same(r.collectionName,a.title)&&(!a.sample_tracks?.[0]||same(r.trackName,a.sample_tracks[0])));
 if(!t)return null;const url=sourceURL(t.previewUrl),store=storeURL(t.trackViewUrl)||storeURL(collection.collectionViewUrl);
 return url&&store?{url,store,title:t.trackName||'Faixa 1'}:null;
}
// JSONP is Apple's documented cross-site Search API mechanism; URLs are constructed only for Apple's fixed API host.
let seq=0;function jsonp(path,params){return new Promise(resolve=>{const callback='__needleItunes'+(++seq),script=document.createElement('script');let done=false;const finish=rows=>{if(done)return;done=true;clearTimeout(timer);script.remove();delete root[callback];resolve(Array.isArray(rows)?rows:[])};root[callback]=data=>finish(data?.results);script.onerror=()=>finish([]);const timer=setTimeout(()=>finish([]),6500);script.src='https://itunes.apple.com/'+path+'?'+new URLSearchParams({...params,country:'PT',callback});document.head.append(script)})}
async function request(path,params){
 const url='https://itunes.apple.com/'+path+'?'+new URLSearchParams({...params,country:'PT'});
 // Fetch is preferred where CORS is supported; JSONP is the documented alternative.
 try{const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),3000);try{const r=await fetch(url,{signal:controller.signal,credentials:'omit',cache:'no-store'});if(r.ok){const j=await r.json();if(Array.isArray(j.results))return j.results}}finally{clearTimeout(timer)}}catch{}
 return jsonp(path,params);
}
const entries=new Map();let selectionTimer,indexPromise=null,wantedKey=null;
const keyFor=a=>a.id+'|'+a.title+'|'+a.artist;
function precomputed(a,record){if(!record||!same(a.title,record.album)||!same(a.artist,record.artist)||a.sample_tracks?.[0]&&!same(a.sample_tracks[0],record.title))return null;const url=sourceURL(record.url),store=storeURL(record.store);return url&&store?{url,store,title:record.title}:null}
function getIndex(){if(!indexPromise){const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),3000);indexPromise=fetch('data/preview-index.json',{cache:'no-store',signal:controller.signal}).then(r=>r.ok?r.json():{}).then(v=>v&&typeof v==='object'&&!Array.isArray(v)?v:{}).catch(()=>({})).finally(()=>clearTimeout(timer))}return indexPromise}
async function resolvePreview(a){
 const index=await getIndex();const record=index[a.id];const age=Date.now()-Date.parse(record?.checked||'');const saved=precomputed(a,record);if(saved&&Number.isFinite(age)&&age<8*86400000&&age>=-86400000)return saved;
 const rows=await request('search',{term:a.artist+' '+a.title,media:'music',entity:'album',limit:'50'});
 for(const c of albumCandidates(a,rows).slice(0,3)){
  const p=firstTrack(a,c,await request('lookup',{id:String(c.collectionId),entity:'song',limit:'200'}));if(p)return p;
 }
 return null;
}
function prepare(a){if(!a)return Promise.resolve(null);const key=keyFor(a);const previous=entries.get(key);if(previous&&Date.now()-previous.at<(previous.value||!previous.done?600000:30000))return previous.promise;
 const entry={at:Date.now(),value:null,promise:null,done:false,audio:null};entry.promise=resolvePreview(a).then(value=>{entry.value=value;entry.done=true;if(value&&wantedKey===key&&typeof Audio!=='undefined'){const audio=new Audio();audio.preload='metadata';audio.src=value.url;entry.audio=audio}return value}).catch(()=>{entry.done=true;return null});entries.set(key,entry);if(entries.size>20){const k=entries.keys().next().value;const old=entries.get(k);if(old?.audio){old.audio.removeAttribute('src');old.audio.load()}entries.delete(k)}return entry.promise}
function warm(a){clearTimeout(selectionTimer);wantedKey=a?keyFor(a):null;for(const [k,e] of entries)if(k!==wantedKey&&e.audio){e.audio.removeAttribute('src');e.audio.load();e.audio=null}if(!a)return;selectionTimer=setTimeout(()=>prepare(a),250)}
let session=null;const badge='https://marketing.services.apple/api/storage/images/64e3de01fe821600071349d4/en-us-large%401x.png';
function stop(){const s=session;if(!s)return;session=null;clearInterval(s.timer);clearTimeout(s.timeout);s.audio?.pause();if(s.audio){s.audio.removeAttribute('src');s.audio.load()}s.panel?.remove()}
function attach(parent){if(session?.panel&&parent)parent.append(session.panel)}
function start(a){stop();clearTimeout(selectionTimer);if(!a)return;const s={audio:null,panel:null,timer:null,timeout:null};session=s;
 const key=keyFor(a);
 function ready(p){if(session!==s||!p||document.hidden){if(session===s){if(!p)console.info('[needle preview] Primeira faixa sem pré-escuta confirmada:',a.id);stop()}return}const entry=entries.get(key);const audio=entry?.audio||new Audio();if(entry)entry.audio=null;s.audio=audio;audio.preload='auto';if(audio.src!==p.url)audio.src=p.url;try{audio.volume=0}catch{};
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
 const cached=entries.get(key);if(cached?.value)ready(cached.value);else {if(cached?.done)entries.delete(key);prepare(a).then(ready)};
}
if(typeof document!=='undefined'){document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});root.addEventListener('pagehide',stop)}
root.NeedlePreview={warm,start,stop,attach,prepare};if(typeof module!=='undefined')module.exports={matchAlbum,albumCandidates,firstTrack,sourceURL,storeURL,precomputed};
})(typeof window!=='undefined'?window:globalThis);
