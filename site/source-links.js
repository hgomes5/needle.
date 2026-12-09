/* One entry per known source; keep distinct editions and their roles. */
(function(root){'use strict';
function parse(value){try{const u=new URL(value);if(u.protocol!=='https:'||u.username||u.password||u.port)return null;return u}catch{return null}}
function identify(u){const host=u.hostname.toLowerCase(),is=d=>host===d||host.endsWith('.'+d);const parts=u.pathname.split('/').filter(Boolean);let provider='',id='',detail='';
 if(is('discogs.com')){provider='Discogs';const m=u.pathname.match(/\/(master|release)\/(\d+)/i);if(m){id=m[1].toLowerCase()+':'+m[2];detail=(m[1].toLowerCase()==='master'?'Edição principal':'Edição física/digital')+' · '+m[2]}}
 else if(is('qobuz.com')){provider='Qobuz';if(parts.includes('album')&&parts.length>1){const last=parts.at(-1);if(/^[a-z0-9]{5,}$/i.test(last)){id='album:'+last.toLowerCase();detail='Edição digital · '+last}}}
 else if(is('musicbrainz.org')){provider='MusicBrainz';const m=u.pathname.match(/\/(release-group|release|recording)\/([a-f0-9-]{36})/i);if(m){id=m[1]+':'+m[2];detail=m[1]==='release'?'Edição · '+m[2].slice(0,8):m[1]==='release-group'?'Ficha do álbum':'Gravação'}}
 else if(is('bandcamp.com'))provider='Bandcamp';else if(is('acclaimedmusic.net'))provider='Acclaimed Music';else if(is('pitchfork.com'))provider='Pitchfork';
 u.hash='';for(const k of [...u.searchParams.keys()])if(/^utm_/i.test(k)||['fbclid','gclid'].includes(k))u.searchParams.delete(k);u.searchParams.sort();
 return {provider,id:provider&&id?provider+':'+id:u.href,detail,url:u.href};
}
function groups(rows){const grouped=new Map(),seen=new Map();for(const r of rows){const u=parse(r?.url);if(!u)continue;const p=identify(u),role=String(r.label||p.provider||u.hostname);if(seen.has(p.id)){const x=seen.get(p.id);if(!x.roles.includes(role))x.roles.push(role);continue}const gkey=p.provider||p.id;if(!grouped.has(gkey))grouped.set(gkey,{name:p.provider||role,provider:p.provider,entries:[]});const entry={url:p.url,detail:p.detail,roles:[role]};grouped.get(gkey).entries.push(entry);seen.set(p.id,entry)}return [...grouped.values()]}
function albumGroups(a,section){const arr=field=>Array.isArray(a[field])?a[field]:[];return groups(section==='credits'?[{url:a.source_url,label:a.source},{url:a.credit_source,label:'Créditos'},{url:a.metadata_source,label:'MusicBrainz'},...arr('credit_links')]:[{url:a.audio_source,label:'Fonte da resolução digital'},{url:a.cd_source,label:'Edição CD documentada'},...arr('audio_links')])}
root.NeedleSources={groups,albumGroups};if(typeof module!=='undefined')module.exports=root.NeedleSources;
})(typeof window!=='undefined'?window:globalThis);
