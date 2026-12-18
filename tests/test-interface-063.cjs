/* VM tests for the real UI builders. Browser layout is separately tested by
 * test-interface-063.py in a checkout with Chromium. */
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const site=path.join(__dirname,'../site');
const app=fs.readFileSync(path.join(site,'app.js'),'utf8');
const css=fs.readFileSync(path.join(site,'style.css'),'utf8');
const audioCss=fs.readFileSync(path.join(site,'audiophile.css'),'utf8');
const audio=fs.readFileSync(path.join(site,'audiophile-ui.js'),'utf8');
const extras=require('../site/wrapped-share.js'),gear=require('../site/audiophile.js');
const native=require('../site/native-links.js');
const h=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const today='2026-12-18';
const albums=[{id:'now',title:'Current <album>',artist:'Artista',date:'2026',kind:'recent',duration:'37 min 38 s'},{id:'a',title:'Árvore',artist:'Artista A',date:'1980',kind:'classic'},{id:'b',title:'Blue',artist:'Joni Mitchell',date:'1971',kind:'classic'},{id:'c',title:'Other',artist:'Other',date:'1999',kind:'classic'},{id:'d',title:'D',artist:'D',date:'1999',kind:'classic'},{id:'e',title:'E',artist:'E',date:'1999',kind:'classic'}];
const rows=albums.map((a,i)=>['2026-12-'+(18-i),{id:a.id}]);
const states={now:{favorite:false,heard:true,rating:5},a:{favorite:true,heard:true,rating:2},b:{favorite:true,heard:true,rating:4.5},c:{favorite:true,heard:false,rating:0},d:{favorite:false,heard:false,rating:0},e:{favorite:false,heard:false,rating:0}};
const album=id=>albums.find(a=>a.id===id),state=id=>states[id],art=a=>`<div class="art"><img alt="${h(a.title)}"></div>`;
const fragment=(start,end)=>{let a=app.indexOf(start),b=app.indexOf(end,a);assert(a>=0&&b>a);return app.slice(a,b)};
function base(extra={}){return vm.createContext({h,today,album,state,art,pretty:d=>d,Intl,Date,console,...extra})}
test('favorite search is accent-insensitive and rating sort keeps half-stars/unrated last',()=>{
 const ctx=base({favoriteQuery:'',favoriteOrder:'all',favoriteAscending:false});
 vm.runInContext(fragment('function favoriteSearchText','function collection(){'),ctx);
 const favorites=rows.slice(1,4);
 assert.deepEqual(Array.from(ctx.favoriteRows(favorites),r=>r[1].id),['a','b','c']);
 ctx.favoriteQuery='ARVORE';assert.deepEqual(Array.from(ctx.favoriteRows(favorites),r=>r[1].id),['a']);
 ctx.favoriteQuery='joni';assert.equal(ctx.favoriteRows(favorites)[0][1].id,'b');
 ctx.favoriteQuery='';ctx.favoriteOrder='rating';assert.deepEqual(Array.from(ctx.favoriteRows(favorites),r=>r[1].id),['b','a','c']);
 ctx.favoriteOrder='date';ctx.favoriteAscending=true;assert.deepEqual(Array.from(ctx.favoriteRows(favorites),r=>r[1].id),['c','b','a']);
 assert.equal(favorites[0][1].id,'a'); // no mutation of original ordering
});
test('recent history contains at most four actual previous editions and excludes the open album',()=>{
 const ctx=base({collectionRows:()=>rows});vm.runInContext(fragment('function recentHistory','function renderAlbum'),ctx);
 const html=ctx.recentHistory(today);
 assert.equal((html.match(/data-recent-date=/g)||[]).length,4);
 assert(!html.includes('Current'));assert(html.includes('Árvore'));assert(!html.includes('data-recent-date="2026-12-13"'));
 assert(!ctx.recentHistory('2026-12-17').includes('Árvore'));assert(html.includes('Ver todo o histórico'));
});
test('recent history navigation opens requested edition or the full collection',()=>{
 const ctx=base({tab:'today',selected:null,historyDatePending:null,location:{hash:''},render(){ctx.rendered=true}});
 vm.runInContext(fragment('function openHistoryDate','function recentHistory'),ctx);
 ctx.openHistoryDate('2026-12-17');assert.equal(ctx.location.hash,'history');assert.equal(ctx.historyDatePending,'2026-12-17');
 ctx.tab='history';ctx.openHistoryDate('2026-12-16');assert.equal(ctx.selected,'2026-12-16');assert(ctx.rendered);
 ctx.openHistoryDate(null);assert.equal(ctx.selected,null);
});
test('initial navigation cannot render a fake unrevealed album before catalogue arrives',()=>{
 let called=0;const ctx=base({catalogReady:false,tab:'today',selected:null,vinylRecall:null,dailyReveal:null,document:{querySelectorAll:()=>[]},syncNavIndicator(){},renderToday(){called++}});
 vm.runInContext(fragment('function render(duringReveal','function setTab'),ctx);
 ctx.render();assert.equal(called,0);ctx.catalogReady=true;ctx.render();assert.equal(called,1);
});
test('Audiofilia removes only requested copy; the collection button receives the gold stroke instead of recommendations',()=>{
 const container={innerHTML:'',querySelectorAll:()=>[],querySelector:()=>({innerHTML:'',setAttribute(){},hidden:true})};
 const ctx=vm.createContext({window:{NeedleAudiophile:gear}});vm.runInContext(audio,ctx);
 const options={owned:()=>['hexa','jt1','moondrop-kato'],art,dialog:{},collectionDialog:{},open(){},close(){}};
 ctx.window.NeedleAudiophileUI.render(container,{title:'Unknown',artist:'Unknown'},{},options);
 for(const phrase of ['THE LISTENING EXPERIENCE','Sem informação musical suficiente','Alguns equipamentos da coleção ainda','Uma seleção acessível'])assert(!container.innerHTML.includes(phrase));
 assert.equal((container.innerHTML.match(/data-personal="true"/g)||[]).length,2);
 assert(container.innerHTML.includes('Assinatura sugerida'));assert(container.innerHTML.includes('Sugestão de escuta com os teus equipamentos'));
 assert.match(audioCss,/\.audio-signature\[aria-pressed=true\],#audio-collection-open\{border:1px solid var\(--gold-stroke\)/);assert.doesNotMatch(audioCss,/\.audio-rec-grid \.audio-gear\[data-personal="true"\][^{]*\{border:1px solid var\(--gold-stroke\)/);
 ctx.window.NeedleAudiophileUI.render(container,{title:'Unknown',artist:'Unknown',genre:'Jazz'},{},options);
 assert(container.innerHTML.includes('class="audio-reason"'));
});
test('album hero order and honest history data; share remains present on older albums',()=>{
 const elements=new Map();const make=()=>({dataset:{},classList:{remove(){},toggle(){}},addEventListener(){},setAttribute(){},querySelector(){return null},querySelectorAll(){return[]},style:{}});
 let markup='';const main={get innerHTML(){return markup},set innerHTML(x){markup=x},querySelector(sel){return markup?(elements.get(sel)||elements.set(sel,make()).get(sel)):null},querySelectorAll(){return[]}};
 const ctx=base({main,$:sel=>main.querySelector(sel),tab:'today',personal:{revealed:{[today]:'now'},albums:states},storageOK:true,dailyReveal:null,vinylRecall:null,window:{NeedleNativeLinks:{webAlbum:()=>null,bind(){}},NeedleMotion:{mount(){}}},theme(){},coreInfo:()=>({}),spotifyLink:()=>({url:'https://open.spotify.com/search/demo',label:'Ouvir no Spotify'}),visualStyle:()=>({font:'caveat'}),albumFactValue:()=>'',editorialContext:()=>'',ratingMarkup:()=>'<span>ratings</span>',timer:()=>'<span class="countdown">00:00:00</span>',enrichedCredit:(_,k)=>`<div><dt>${k}</dt><dd>Não confirmado</dd></div>`,fact:(k,v)=>`<div><dt>${k}</dt><dd>${v}</dd></div>`,extraAlbum:()=>'',audioFacts:()=>'<div>Resolução ainda não confirmada</div>',collectionRows:()=>rows,bindVinylRecall(){},bindRating(){},wireImages(){},fitAlbum(){},scheduleAlbumFit(){}});
 vm.runInContext(fragment('function heroVinylMarkup','function attachHeroVinyl'),ctx);
 vm.runInContext(fragment('function openHistoryDate','const expandedGenres'),ctx);
 ctx.renderAlbum(albums[0],today);
 assert(markup.includes('Current &lt;album&gt;'));assert.equal((markup.match(/id="share-open"/g)||[]).length,1);assert(markup.indexOf('id="share-open"')<markup.indexOf('class="personal"'));assert(markup.indexOf('class="personal"')<markup.indexOf('id="audio-listen"'));assert(markup.includes('daily-return'));assert(markup.includes('album-year'));assert.equal((markup.match(/class="hero-vinyl-record"/g)||[]).length,1);assert.equal((markup.match(/class="album-detail-card"/g)||[]).length,2);assert(markup.includes('Histórico recente'));
 ctx.tab='history';ctx.renderAlbum(albums[1],'2026-12-17');assert(markup.includes('id="share-open"'));assert(!markup.includes('daily-return'));
});
test('Wrapped calculates actual figures and no mock metrics',()=>{
 const personal={revealed:Object.fromEntries(rows.map(([d,v])=>[d,v.id])),albums:states};let markup='';
 const main={get innerHTML(){return markup},set innerHTML(x){markup=x},querySelectorAll(){return[]}};
 const ctx=base({main,$:()=>({}),theme(){},personalAgenda:()=>Object.fromEntries(rows),data:albums,personal,NeedleExtras:extras,recapMode:'month',recapYear:'',recapMonth:'',monthNames:['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro'],ratingText:r=>String(r),wireImages(){}});
 vm.runInContext(fragment('function renderWrapped','async function openShare'),ctx);ctx.renderWrapped();
 assert(markup.includes('A tua retrospetiva · dezembro 2026'));assert(markup.includes('needle. Wrapped'));assert(markup.includes('<div class="recap-big">3<span> / 6</span>'));assert(markup.includes('37 min')||markup.includes('38 min'));assert(markup.includes('Os mais bem avaliados'));
});
test('startup styling disables the incidental hero animation, uses stable mobile viewport and early installed state',()=>{
 assert.match(css,/\.album-layout \.hero\{animation:none/);assert.match(css,/min-height:100svh/);assert.match(css,/\.booting\.pwa-known #install\{display:none!important\}/);
 const html=fs.readFileSync(path.join(site,'index.html'),'utf8');assert(html.includes('class="booting"'));assert(html.includes('pwa-known'));assert(!html.includes('Termos &amp; Privacidade'));assert(!html.includes('Termos e Privacidade'));
});
