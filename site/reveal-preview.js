/* Independent promotional iTunes preview first, then authorized audio. Stream only. */
(function(root){'use strict';
const norm=v=>String(v||'').normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^\p{L}\p{N}]/gu,'');
const same=(a,b)=>!!norm(a)&&norm(a)===norm(b);
function https(v){try{const u=new URL(v);return u.protocol==='https:'&&!u.username&&!u.password&&!u.port?u.href:null}catch{return null}}
function licenseURL(v){const u=https(v);return u&&/^https:\/\/creativecommons\.org\/(?:licenses\/by\/(?:[1-4]\.0)|publicdomain\/zero\/1\.0)\/?$/.test(u)?u:null}
function validate(a,r){if(!a||!r||!same(a.title,r.album)||!same(a.artist,r.artist)||r.disc!==1||r.track!==1||!r.title||!r.credit||!r.provider||!same(String(a.date||'').slice(0,4),String(r.release_year||''))||(a.sample_tracks?.[0]&&!same(a.sample_tracks[0],r.title)))return null;
 const url=https(r.url),source=https(r.source),license=licenseURL(r.license_url),permission=r.permission==='audiovisual'&&https(r.permission_url);if(!url||!source||(!license&&!permission)||r.starts_at!==0)return null;
 if(r.provider==='Jamendo'){const age=Date.now()-Date.parse(r.checked||'');if(!Number.isFinite(age)||age< -86400000||age>7*86400000||!/^https:\/\/[^/]*\.jamendo\.com\//i.test(url)||!/^https:\/\/www\.jamendo\.com\/track\//i.test(source)||!license)return null}
 return {...r,url,source,license_url:license||permission,license_label:license?(license.includes('/zero/')?'CC0':'CC BY'):'Autorização audiovisual'};
}
const entries=new Map();let indexPromise=null,indexData=null,indexAt=0,session=null,warmTimer=null;
const key=a=>[a.id,a.artist,a.title].join('|');
function appleURL(value,store=false){const v=https(value);if(!v)return null;const u=new URL(v);if(store){if(!['music.apple.com','itunes.apple.com'].includes(u.hostname)||!u.pathname.includes('/album/'))return null;u.searchParams.set('app','itunes');return u.href}return /(^|\.)(itunes\.apple\.com|mzstatic\.com)$/.test(u.hostname)?u.href:null}
function itunesRecord(a,r){if(!r||!same(a.title,r.album)||!same(a.artist,r.artist)||!r.title||(a.sample_tracks?.[0]&&!same(a.sample_tracks[0],r.title)))return null;const url=appleURL(r.url),store=appleURL(r.store,true);const age=Date.now()-Date.parse(r.checked||'');if(!url||!store||!Number.isFinite(age)||age< -86400000||age>8*86400000)return null;return {...r,url,source:store,provider:'iTunes',credit:'provided courtesy of iTunes',promotional:true}}
async function readIndex(path){const ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),4000);try{const r=await fetch(path,{cache:'no-store',signal:ctl.signal});if(!r.ok)return {};const v=await r.json();return v&&typeof v==='object'&&!Array.isArray(v)?v:{}}catch{return {}}finally{clearTimeout(timer)}}
function getIndex(){if(!indexPromise||Date.now()-indexAt>300000){indexAt=Date.now();indexPromise=Promise.all([readIndex('data/preview-index.json'),readIndex('data/reveal-audio-index.json')]).then(([itunes,licensed])=>indexData={itunes,licensed})}return indexPromise}
function fallback(a){return validate(a,a.reveal_preview)||validate(a,indexData?.licensed?.[a.id])}
function readyIndex(a){return itunesRecord(a,indexData?.itunes?.[a.id])}
let requestAt=0;let queue=Promise.resolve();
function request(params,path='search'){const run=async()=>{const gap=3300-(Date.now()-requestAt);if(gap>0)await new Promise(r=>setTimeout(r,gap));requestAt=Date.now();const ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),4500);try{const r=await fetch('https://itunes.apple.com/'+path+'?'+new URLSearchParams({...params,country:'PT'}),{signal:ctl.signal,credentials:'omit',cache:'no-store'});if(!r.ok)throw Error('HTTP '+r.status);const j=await r.json();return Array.isArray(j.results)?j.results:[]}finally{clearTimeout(timer)}};const task=queue.then(run);queue=task.catch(()=>{});return task}
function songMatch(a,rows){const sample=a.sample_tracks?.[0];const matches=rows.filter(r=>r.wrapperType==='track'&&r.kind==='song'&&r.discNumber===1&&r.trackNumber===1&&same(r.collectionName,a.title)&&same(r.artistName,a.artist)&&(!sample||same(r.trackName,sample)));matches.sort((x,y)=>Number(String(y.releaseDate||'').slice(0,4)===String(a.date||'').slice(0,4))-Number(String(x.releaseDate||'').slice(0,4)===String(a.date||'').slice(0,4)));for(const r of matches){const v=itunesRecord(a,{album:a.title,artist:a.artist,title:r.trackName,url:r.previewUrl,store:r.trackViewUrl||r.collectionViewUrl,checked:new Date().toISOString().slice(0,10)});if(v)return v}return null}
const knownAlbums={'gillaband|pugnello':6778540217};
async function live(a){
 const known=knownAlbums[norm(a.artist)+'|'+norm(a.title)];
 const lookup=async id=>songMatch(a,await request({id:String(id),entity:'song',limit:'200'},'lookup'));
 try{if(known){const p=await lookup(known);if(p)return p}
 const term=a.artist+' '+(a.sample_tracks?.[0]||a.title);
 const found=songMatch(a,await request({term,media:'music',entity:'song',limit:'50'}));if(found)return found;
 const rows=await request({term:a.artist+' '+a.title,media:'music',entity:'album',limit:'25'});
 const collections=rows.filter(r=>r.wrapperType==='collection'&&r.collectionType==='Album'&&same(r.collectionName,a.title)&&same(r.artistName,a.artist)&&Number.isSafeInteger(r.collectionId)&&r.collectionId!==known);
 if(collections.length)return await lookup(collections[0].collectionId);
 }catch(e){console.info('[needle preview] iTunes indisponível:',a.id,e.message)}return null;
}
function prepare(a){if(!a)return Promise.resolve(null);const k=key(a),old=entries.get(k);if(old&&Date.now()-old.at<(old.value?600000:30000))return old.promise;const e={at:Date.now(),value:null,done:false};e.promise=getIndex().then(async()=>{let p=readyIndex(a);if(!p)p=await live(a);return p||fallback(a)}).then(v=>{e.value=v;e.done=true;return v}).catch(()=>{e.done=true;return fallback(a)});entries.set(k,e);if(entries.size>30)entries.delete(entries.keys().next().value);return e.promise}
function warm(a){clearTimeout(warmTimer);getIndex();if(a)warmTimer=setTimeout(()=>prepare(a),350)}
function stop(){const s=session;if(!s)return;session=null;s.ending=true;clearInterval(s.timer);clearInterval(s.fadeTimer);clearTimeout(s.timeout);try{s.audio?.pause();if(s.audio){s.audio.removeAttribute('src');s.audio.load()}}catch{}s.panel?.remove()}
function attach(parent){if(session?.panel&&parent)parent.append(session.panel)}
function fadeOut(ms=850){const s=session;if(!s||s.ending)return;s.ending=true;clearInterval(s.timer);clearTimeout(s.timeout);if(!s.audio||!s.playing||s.audio.paused){stop();return}const from=s.volume||0,start=performance.now();s.panel?.classList.add('is-ending');const fade=()=>{if(session!==s)return;const t=Math.min(1,(performance.now()-start)/Math.max(1,ms));setVolume(s,from*(1-t));if(t>=1||s.audio.currentTime>=30)stop()};s.fadeTimer=setInterval(fade,20);fade()}
function setVolume(s,v){s.volume=Math.max(0,Math.min(1,v));try{s.audio.volume=s.volume}catch{}}
function start(a){stop();clearTimeout(warmTimer);if(!a)return;const s={audio:null,panel:null,playing:false,ending:false,volume:0};session=s;
 function ready(p){if(session!==s||s.ending)return;if(!p||document.hidden){console.info('[needle preview] Sem pré-escuta disponível:',a.id);stop();return}const audio=new Audio();s.audio=audio;clearTimeout(s.timeout);s.timeout=setTimeout(()=>{if(session===s&&s.audio===audio&&!s.playing)stop()},10000);audio.preload='auto';audio.src=p.url;setVolume(s,0);
 const panel=document.createElement('aside');s.panel=panel;panel.className='reveal-preview';panel.setAttribute('aria-label','Pré-escuta da primeira faixa');const text=document.createElement('div');text.className='preview-caption';const title=document.createElement('strong');title.textContent=p.title;const credit=document.createElement('small');credit.textContent=p.promotional?'Pré-escuta · provided courtesy of iTunes':p.credit+' · excerto com fades';text.append(title,credit);
 const source=document.createElement('a');source.className='preview-license';source.href=p.source;source.target='_blank';source.rel='noopener noreferrer';source.textContent=p.provider;if(p.promotional){source.className='preview-store';source.textContent='';source.setAttribute('aria-label','Obter no iTunes Store');const img=document.createElement('img');img.src='https://marketing.services.apple/api/storage/images/64e3de01fe821600071349d4/en-us-large%401x.png';img.alt='Get it on iTunes Store';img.width=120;source.append(img)}const license=document.createElement('a');license.className='preview-license';license.href=p.license_url;license.target='_blank';license.rel='noopener noreferrer';license.textContent=p.license_label;
 const toggle=document.createElement('button');toggle.type='button';toggle.className='preview-toggle';toggle.textContent='×';toggle.title='Parar pré-escuta';toggle.setAttribute('aria-label',toggle.title);toggle.onclick=()=>fadeOut();panel.append(text,source);if(!p.promotional)panel.append(license);panel.append(toggle);panel.addEventListener('click',e=>e.stopPropagation());(document.querySelector('.daily-reveal-stage')||document.body).append(panel);
 function stopCurrent(){if(session===s&&s.audio===audio)stop()}
 function tick(){if(session!==s||s.ending)return;const t=audio.currentTime||0,end=Math.min(30,Number.isFinite(audio.duration)&&audio.duration>0?audio.duration:30);if(t>=end){stopCurrent();return}setVolume(s,Math.max(0,Math.min(1,t/1.1,(end-t)/1.3))*.75)}
 audio.addEventListener('timeupdate',tick);audio.addEventListener('ended',stopCurrent);audio.addEventListener('error',()=>{if(session!==s||s.ending||s.audio!==audio)return;console.info('[needle preview] Erro de áudio:',a.id,audio.error?.code);if(p.promotional&&!s.playing){const alt=fallback(a);if(alt){clearTimeout(s.timeout);clearInterval(s.timer);s.audio=null;audio.pause();audio.removeAttribute('src');audio.load();panel.remove();ready(alt);return}}stopCurrent()});
 function blocked(error){console.info('[needle preview] Reprodução bloqueada:',a.id,error?.name||'unknown');if(session!==s||s.ending||s.audio!==audio)return;if(error?.name==='NotSupportedError'&&p.promotional&&!s.playing){const alt=fallback(a);if(alt){s.audio=null;audio.pause();audio.removeAttribute('src');audio.load();panel.remove();ready(alt);return}}toggle.textContent='▶';toggle.title='Reproduzir pré-escuta';toggle.setAttribute('aria-label',toggle.title);toggle.onclick=play;clearTimeout(s.timeout);s.timeout=setTimeout(stopCurrent,15000)}
 function play(){if(session!==s||s.ending)return;toggle.textContent='×';toggle.title='Parar pré-escuta';toggle.setAttribute('aria-label',toggle.title);toggle.onclick=()=>fadeOut();let promise;try{promise=audio.play()}catch{blocked();return}Promise.resolve(promise).then(()=>{if(session!==s||s.ending||s.audio!==audio){audio.pause();return}s.playing=true;clearInterval(s.timer);s.timer=setInterval(tick,20);clearTimeout(s.timeout);s.timeout=setTimeout(stopCurrent,45000);tick()}).catch(blocked)}
 play();
 }
 // Synchronous path preserves the reveal click's browser activation.
 const direct=readyIndex(a),cached=entries.get(key(a));if(direct)ready(direct);else if(cached?.done&&cached.value)ready(cached.value);else prepare(a).then(ready);
}
if(typeof document!=='undefined'){document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});root.addEventListener('pagehide',stop)}
root.NeedlePreview={warm,start,stop,fadeOut,attach,prepare};if(typeof module!=='undefined')module.exports={validate,licenseURL,https,itunesRecord,songMatch,appleURL};
})(typeof window!=='undefined'?window:globalThis);
