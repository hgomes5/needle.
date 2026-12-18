/* State-machine/geometry regression for the persistent record. The mocked
 * animation is deliberately controllable; the browser test checks pixels. */
const test=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),path=require('node:path');
const src=fs.readFileSync(path.join(__dirname,'../site/app.js'),'utf8'),css=fs.readFileSync(path.join(__dirname,'../site/style.css'),'utf8');
const code=src.slice(src.indexOf('let vinylRecall=null;'),src.indexOf('function openHistoryDate'));
const geometry=vm.createContext({});vm.runInContext(code,geometry);
function rect(left,top,width,height){return {left,top,width,height,right:left+width,bottom:top+height}}
function check(slot,lw,lh,v,bounds){
 const t=geometry.vinylRecallGeometry(slot,lw,lh,v,bounds);assert(t);
 const x=slot.left+t.dx*slot.width/lw,y=slot.top+t.dy*slot.height/lh,w=slot.width*t.sx,h=slot.height*t.sy;
 assert(Math.abs(x+w/2-(v.left+v.width/2))<1e-8);
 assert(Math.abs(y+h/2-(v.top+v.height/2))<1e-8);
 assert(Math.abs(w-h)<1e-8);
 if(bounds){assert(x>=bounds.left&&y>=bounds.top&&x+w<=bounds.right&&y+h<=bounds.bottom)}
 return t;
}
test('exact centre on desktop, at .82 CSS zoom, mobile and short viewport',()=>{
 check(rect(690,211,338,338),338,338,rect(0,0,2048,1052),rect(500,62,1048,946));
 check(rect(377,180,246,246),300,300,rect(0,0,1344,756),rect(267,49,810,672));
 check(rect(36,90,280,280),280,280,rect(0,0,390,844));
 check(rect(25,-50,230,230),230,230,rect(0,0,320,640));
 check(rect(300,78,180,180),180,180,rect(0,0,1024,400),rect(106,62,812,294));
 assert.equal(geometry.vinylRecallGeometry(rect(10,10,0,0),0,0,rect(0,0,1920,1080)),null);
});
function mock(reduced=false){
 const listeners=new Map(),keys=new Map(),anims=[],timeline=[],classes=new Set(),root={classList:{add(...v){v.forEach(x=>classes.add(x))},remove(...v){v.forEach(x=>classes.delete(x))}}};
 const record={dataset:{},isConnected:true,classList:{contains:()=>false},style:{transform:'',removeProperty(k){delete this[k]}},
  querySelector(){return {querySelectorAll:()=>[]}},
  animate(frames,opts){let finish;const anim={frames,opts,finished:new Promise(r=>finish=r),cancel(){timeline.push('cancel')},finish};anims.push(anim);return anim}};
 const box=rect(650,180,328,328),slot={getBoundingClientRect:()=>box,querySelector:()=>record};
 const art={isConnected:true,focus(){},querySelector:()=>null,closest:()=>({querySelector:()=>slot})};
 const credit={hidden:true,querySelector:()=>null},stage={isConnected:true,querySelector:()=>credit,getBoundingClientRect:()=>rect(0,0,1920,1080),setAttribute(){},focus(){},addEventListener(k,v){listeners.set(k,v)},remove(){this.isConnected=false;timeline.push('stage removed')}};
 const main={inert:false,getBoundingClientRect:()=>rect(400,60,1120,976)},top={inert:false},footer={inert:false};
 const requests=[];const context={window:{NeedleVinylArt:{attach(a,d,callback,allowed){requests.push({callback,allowed})}},NeedleMotion:{mount(){timeline.push('mounted')},unmount(){timeline.push('unmounted')}},addEventListener(k,v){listeners.set(k,v)},removeEventListener(k){listeners.delete(k)}},main,document:{documentElement:root,activeElement:art,body:{append(el){assert.equal(el,stage)}},querySelector:()=>null,createElement:()=>stage,addEventListener(k,v){keys.set(k,v)},removeEventListener(k){keys.delete(k)}},$:(s)=>s==='.top'?top:footer,dailyReveal:null,Element:{prototype:{animate(){}}},matchMedia:()=>({matches:reduced}),getComputedStyle(el){if(el===slot)return {width:'400px',height:'400px'};if(el===record)return {transform:record.style.transform||'none'};return {overflowX:'hidden',overflowY:'hidden'}},vinylEdition:()=>null,safe:()=>true,scheduleAlbumFit(){},requestAnimationFrame:()=>1,cancelAnimationFrame(){}};
 const ctx=vm.createContext(context);vm.runInContext(code,ctx);
 const finish=async i=>{anims[i].finish();await Promise.resolve();await Promise.resolve()};
 const escape=()=>keys.get('keydown')({key:'Escape',preventDefault(){},stopPropagation(){}});
 return {ctx,record,slot,box,art,classes,anims,timeline,stage,main,finish,escape,requests};
}
test('same record, full opening, exact identity return, no sleeve swap',async()=>{
 const x=mock();x.ctx.openVinylRecall({title:'test'},x.art);
 assert.equal(x.anims.length,1);assert.equal(x.anims[0].frames[0].transform,'none');
 assert.equal(x.main.inert,true);assert(x.classes.has('vinyl-recall-active'));
 const chosen=x.anims[0].frames[1].transform;await x.finish(0);assert.equal(x.record.style.transform,chosen);
 assert(x.stage.isConnected);assert.equal(x.record.isConnected,true);
 x.escape();assert.equal(x.anims.length,2);assert.equal(x.anims[1].frames[0].transform,chosen);assert.equal(x.anims[1].frames[1].transform,'none');
 assert(x.stage.isConnected);assert.equal(x.record.isConnected,true);assert(x.classes.has('vinyl-recall-returning'));
 await x.finish(1);assert.equal(x.record.style.transform,undefined);assert.equal(x.stage.isConnected,false);assert.equal(x.record.isConnected,true);assert.equal(x.main.inert,false);assert(!x.classes.has('vinyl-recall-active'));
 assert.deepEqual(x.timeline,['unmounted','cancel','cancel','stage removed','mounted']);
});
test('early Escape queues return until opening finishes, never removes record mid-motion',async()=>{
 const x=mock();x.ctx.openVinylRecall({title:'test'},x.art);x.escape();assert.equal(x.anims.length,1);assert(x.stage.isConnected);
 await x.finish(0);assert.equal(x.anims.length,2);assert(x.stage.isConnected);await x.finish(1);assert(!x.stage.isConnected);assert(x.record.isConnected);
});
test('late authentic artwork cannot replace the disc during or after a round trip',async()=>{
 const x=mock();x.ctx.openVinylRecall({title:'test'},x.art);assert.equal(x.requests.length,1);assert.equal(x.requests[0].allowed(),false);
 await x.finish(0);x.escape();await x.finish(1);
 assert.equal(x.requests[0].allowed(),false);assert.equal(x.record.dataset.vinylCredit,undefined);
});
test('reduced motion goes directly to centre and restores identity',()=>{
 const x=mock(true);x.ctx.openVinylRecall({title:'test'},x.art);assert.equal(x.anims.length,0);assert(x.record.style.transform.includes('scale'));x.escape();assert(!x.stage.isConnected);assert(x.record.isConnected);assert.equal(x.record.style.transform,undefined);
});
test('CSS does not fade the entire main, centres disc vertically and keeps home margins',()=>{
 assert(!/\.vinyl-recall-active[^{}]*body>main[^{}]*\{[^}]*opacity:0/.test(css));
 assert.match(css,/\.hero-vinyl-slot\{[^}]*top:50%[^}]*translateY\(-50%\)/);
 assert.match(css,/main:has\(>\.album-layout\)>\.album-layout\{[^}]*margin-block:auto/);
 assert.match(css,/\.history-page \.history-rating\{color:var\(--gold\)/);
 assert.match(css,/dialog\{background:var\(--panel\)/);
 const html=fs.readFileSync(path.join(__dirname,'../site/index.html'),'utf8');assert(!html.includes('class="brand-mark"'));
});
