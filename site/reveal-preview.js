/* Reveal audio: only recordings explicitly licensed for audiovisual reuse. No audio cache. */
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
const entries=new Map();let indexPromise=null,indexData=null,session=null;
const key=a=>[a.id,a.artist,a.title].join('|');
function getIndex(){if(!indexPromise){const ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),4500);indexPromise=fetch('data/reveal-audio-index.json',{cache:'no-store',signal:ctl.signal}).then(r=>r.ok?r.json():{}).then(v=>indexData=v&&typeof v==='object'&&!Array.isArray(v)?v:{}).catch(()=>indexData={}).finally(()=>clearTimeout(timer))}return indexPromise}
function prepare(a){if(!a)return Promise.resolve(null);const k=key(a);if(entries.has(k))return entries.get(k);const ready=()=>validate(a,a.reveal_preview)||validate(a,indexData?.[a.id]);const result=indexData||a.reveal_preview?Promise.resolve(ready()):getIndex().then(ready);entries.set(k,result);if(entries.size>30)entries.delete(entries.keys().next().value);return result}
function warm(a){if(a)prepare(a)}
function stop(){const s=session;if(!s)return;session=null;s.ending=true;clearInterval(s.timer);clearInterval(s.fadeTimer);clearTimeout(s.timeout);try{s.audio?.pause();if(s.audio){s.audio.removeAttribute('src');s.audio.load()}}catch{}s.panel?.remove()}
function attach(parent){if(session?.panel&&parent)parent.append(session.panel)}
function fadeOut(ms=850){const s=session;if(!s||s.ending)return;s.ending=true;clearInterval(s.timer);clearTimeout(s.timeout);if(!s.audio||!s.playing||s.audio.paused){stop();return}const from=s.volume||0,start=performance.now();s.panel?.classList.add('is-ending');const fade=()=>{if(session!==s)return;const t=Math.min(1,(performance.now()-start)/Math.max(1,ms));setVolume(s,from*(1-t));if(t>=1||s.audio.currentTime>=30)stop()};s.fadeTimer=setInterval(fade,20);fade()}
function setVolume(s,v){s.volume=Math.max(0,Math.min(1,v));try{s.audio.volume=s.volume}catch{}}
function start(a){stop();if(!a)return;const s={audio:null,panel:null,playing:false,ending:false,volume:0};session=s;
 function ready(p){if(session!==s||s.ending)return;if(!p||document.hidden){console.info('[needle preview] Sem primeira faixa autorizada:',a.id);stop();return}const audio=new Audio();s.audio=audio;audio.preload='auto';audio.src=p.url;setVolume(s,0);
 const panel=document.createElement('aside');s.panel=panel;panel.className='reveal-preview';panel.setAttribute('aria-label','Pré-escuta da primeira faixa');const text=document.createElement('div');text.className='preview-caption';const title=document.createElement('strong');title.textContent=p.title;const credit=document.createElement('small');credit.textContent=p.credit+' · excerto com fades';text.append(title,credit);
 const source=document.createElement('a');source.className='preview-license';source.href=p.source;source.target='_blank';source.rel='noopener noreferrer';source.textContent=p.provider;const license=document.createElement('a');license.className='preview-license';license.href=p.license_url;license.target='_blank';license.rel='noopener noreferrer';license.textContent=p.license_label;
 const toggle=document.createElement('button');toggle.type='button';toggle.className='preview-toggle';toggle.textContent='×';toggle.title='Parar pré-escuta';toggle.setAttribute('aria-label',toggle.title);toggle.onclick=()=>fadeOut();panel.append(text,source,license,toggle);panel.addEventListener('click',e=>e.stopPropagation());(document.querySelector('.daily-reveal-stage')||document.body).append(panel);
 function stopCurrent(){if(session===s)stop()}
 function tick(){if(session!==s||s.ending)return;const t=audio.currentTime||0,end=Math.min(30,Number.isFinite(audio.duration)&&audio.duration>0?audio.duration:30);if(t>=end){stopCurrent();return}setVolume(s,Math.max(0,Math.min(1,t/1.1,(end-t)/1.3))*.75)}
 audio.addEventListener('timeupdate',tick);audio.addEventListener('ended',stopCurrent);audio.addEventListener('error',stopCurrent);
 function blocked(){if(session!==s||s.ending)return;toggle.textContent='▶';toggle.title='Reproduzir pré-escuta';toggle.setAttribute('aria-label',toggle.title);toggle.onclick=play;clearTimeout(s.timeout);s.timeout=setTimeout(stopCurrent,15000)}
 function play(){if(session!==s||s.ending)return;toggle.textContent='×';toggle.title='Parar pré-escuta';toggle.setAttribute('aria-label',toggle.title);toggle.onclick=()=>fadeOut();let promise;try{promise=audio.play()}catch{blocked();return}Promise.resolve(promise).then(()=>{if(session!==s||s.ending){audio.pause();return}s.playing=true;clearInterval(s.timer);s.timer=setInterval(tick,20);clearTimeout(s.timeout);s.timeout=setTimeout(stopCurrent,45000);tick()}).catch(blocked)}
 play();
 }
 // Synchronous path preserves the reveal click's browser activation.
 const direct=validate(a,a.reveal_preview)||validate(a,indexData?.[a.id]);if(direct)ready(direct);else if(indexData)ready(null);else prepare(a).then(ready);
}
if(typeof document!=='undefined'){document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});root.addEventListener('pagehide',stop)}
root.NeedlePreview={warm,start,stop,fadeOut,attach,prepare};if(typeof module!=='undefined')module.exports={validate,licenseURL,https};
})(typeof window!=='undefined'?window:globalThis);
