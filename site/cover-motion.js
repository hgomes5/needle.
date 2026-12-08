/* needle. — cover movement without colour overlays. No artwork leaves the browser; cross-origin pixel analysis is optional. */
(function(root){
'use strict';
const clamp=(v,min=-1,max=1)=>Math.min(max,Math.max(min,v));
const angleDelta=(a,b)=>((a-b+540)%360)-180;
function orientationVector(beta,gamma,baseBeta,baseGamma,screenAngle=0){
  const x=angleDelta(gamma,baseGamma),y=angleDelta(beta,baseBeta),a=screenAngle*Math.PI/180;
  return [clamp((x*Math.cos(a)+y*Math.sin(a))/19),clamp((-x*Math.sin(a)+y*Math.cos(a))/19)];
}
// Coordinates are in the original square artwork. Only explicitly mapped
// elements are deformed: do not infer faces or foreground objects from genre.
function scene(album){
  const name=String(album.artist||'').toLowerCase(),title=String(album.title||'').toLowerCase();
  if(album.id==='worldpeace-tea'||(name.includes('worldpeace dmt')&&title.includes('stick around for tea')))
    return {name:'steam',speed:1.15,regions:[{x:.405,y:.11,w:.205,h:.48,dx:.014,dy:.008,phase:0},{x:.57,y:.045,w:.30,h:.15,dx:.008,dy:.004,phase:1.4},{x:.09,y:.085,w:.25,h:.14,dx:.007,dy:.004,phase:2.3}]};
  if(name==='akusmi'&&title==='terra incognita')
    return {name:'abstract',speed:.8,regions:[{x:.06,y:.07,w:.48,h:.52,dx:.009,dy:.012,phase:0},{x:.48,y:.40,w:.45,h:.51,dx:.012,dy:.009,phase:2}]};
  const g=String(album.genre||'').toLowerCase();
  return {name:'parallax',speed:/ambient|jazz|folk|classical|clássica/.test(g)?.65:/electronic|eletrónica|metal|hip.hop/.test(g)?1.2:.9,regions:[]};
}
// Use only peripheral, low-edge texture patches for unmapped artwork. This is
// deliberately not semantic segmentation: if no safe candidate exists, keep parallax.
function textureRegions(pixels,n){
  const candidates=[ [.06,.06,.36,.25], [.58,.06,.36,.25], [.04,.34,.23,.32], [.73,.34,.23,.32], [.06,.72,.36,.23], [.58,.72,.36,.23] ];
  const lum=(x,y)=>{const i=(y*n+x)*4;return .2126*pixels[i]+.7152*pixels[i+1]+.0722*pixels[i+2];};
  return candidates.map(([x,y,w,h],i)=>{let sum=0,sq=0,edges=0,count=0,hard=0;for(let yy=Math.max(1,Math.floor(y*n));yy<Math.min(n-1,Math.floor((y+h)*n));yy++)for(let xx=Math.max(1,Math.floor(x*n));xx<Math.min(n-1,Math.floor((x+w)*n));xx++){const v=lum(xx,yy),edge=(Math.abs(v-lum(xx-1,yy))+Math.abs(v-lum(xx,yy-1)))/2;sum+=v;sq+=v*v;edges+=edge;hard+=edge>25?1:0;count++;}const variance=Math.sqrt(Math.max(0,sq/count-(sum/count)**2)),edge=edges/count;return {x,y,w,h,dx:.006,dy:.004,phase:i*1.4,score:variance/(edge+2),ok:variance>=5&&variance<=47&&edge<9&&hard/count<.07};}).filter(r=>r.ok).sort((a,b)=>b.score-a.score).slice(0,2).map(({score,ok,...r})=>r);
}
if(typeof module!=='undefined'&&module.exports){module.exports={scene,orientationVector,clamp,textureRegions};return;}
let controller=null, permission='unknown';
const reduced=matchMedia('(prefers-reduced-motion: reduce)'),coarse=matchMedia('(pointer: coarse)');
function mount(art,album){
  if(controller?.art===art){controller.reparent();return;}
  controller?.destroy();controller=null;if(!art)return;
  const img=art.querySelector('img');if(!img)return;
  const profile=scene(album);let regions=profile.regions, analyzedSrc="", analysisToken=0;let parent=art.closest('.hero-cover');
  const abort=new AbortController(),on=(el,event,fn,opts={})=>el.addEventListener(event,fn,{...opts,signal:abort.signal});
  let raf=0,visible=true,ready=false,last=0,elapsed=0,lastPaint=-1,base=null,orientation=null,px=0,py=0,x=0,y=0,inside=false,patches=[],source=null,overlay=null,ctx=null,button=null,dialogOpen=false,sensorOn=false;
  art.dataset.motionScene=profile.name;
  const set=(name,value)=>art.style.setProperty(name,value);
  function reset(){for(const k of ['--motion-x','--motion-y','--motion-rx','--motion-ry','--motion-scale'])art.style.removeProperty(k);}
  function cleanupCanvas(){overlay?.remove();overlay=null;ctx=null;source=null;patches=[];}
  function rebuild(){
    cleanupCanvas();ready=img.complete&&img.naturalWidth>0&&!img.hidden;lastPaint=-1;
    if(!ready||reduced.matches||!regions.length)return;
    try{
      const n=Math.min(640,Math.max(240,Math.round((art.clientWidth||480)*Math.min(devicePixelRatio||1,1.3))));
      source=document.createElement('canvas');source.width=source.height=n;
      const sc=source.getContext('2d');const side=Math.min(img.naturalWidth,img.naturalHeight);
      sc.drawImage(img,(img.naturalWidth-side)/2,(img.naturalHeight-side)/2,side,side,0,0,n,n);
      overlay=document.createElement('canvas');overlay.className='cover-motion-canvas';overlay.style.opacity='0';overlay.width=overlay.height=n;overlay.setAttribute('aria-hidden','true');ctx=overlay.getContext('2d');
      patches=regions.map(r=>{
        const l=Math.round(r.x*n),t=Math.round(r.y*n),w=Math.round(r.w*n),h=Math.round(r.h*n);
        const patch=document.createElement('canvas');patch.width=w;patch.height=h;
        const mask=document.createElement('canvas');mask.width=w;mask.height=h;const m=mask.getContext('2d');
        m.save();m.translate(w/2,h/2);m.scale(w/2,h/2);const gradient=m.createRadialGradient(0,0,0,0,0,1);gradient.addColorStop(0,'rgba(0,0,0,1)');gradient.addColorStop(.48,'rgba(0,0,0,1)');gradient.addColorStop(1,'rgba(0,0,0,0)');m.fillStyle=gradient;m.fillRect(-1,-1,2,2);m.restore();
        return {...r,l,t,w,h,patch,p:patch.getContext('2d'),mask};
      });
      art.append(overlay);
    }catch{cleanupCanvas();}
  }
  function paint(time){
    if(!ctx||!source)return;
    const n=source.width;ctx.clearRect(0,0,n,n);
    for(const r of patches){
      const p=r.p;p.globalCompositeOperation='source-over';p.clearRect(0,0,r.w,r.h);
      // Warp thin horizontal bands of the original artwork, rather than overlay
      // synthetic smoke/light. The mask blends only geometry, never recolours.
      const step=3;
      for(let j=0;j<r.h;j+=step){
        const f=j/r.h,edge=Math.sin(Math.PI*f),phase=time*1.6+r.phase+f*5.4;
        const sx=clamp(r.l+n*r.dx*edge*(Math.sin(phase)+x*.65),0,n-r.w);
        const sy=clamp(r.t+j+n*r.dy*edge*(Math.cos(phase*.75)+y*.55),0,n-Math.min(step+1,r.h-j));
        const sh=Math.min(step+1,r.h-j);
        p.drawImage(source,sx,sy,r.w,sh,0,j,r.w,sh);
      }
      p.globalCompositeOperation='destination-in';p.drawImage(r.mask,0,0);p.globalCompositeOperation='source-over';ctx.drawImage(r.patch,r.l,r.t);
    }
  }
  function frame(now){
    raf=0;if(!running())return;
    const dt=last?Math.min(50,now-last):16;last=now;elapsed+=dt/1000;const t=elapsed*profile.speed;
    const tiltActive=orientation!==null;
    const tx=inside?px:tiltActive?orientation[0]:0,ty=inside?py:tiltActive?orientation[1]:0;
    const k=1-Math.exp(-dt/105);x+=(tx-x)*k;y+=(ty-y)*k;
    const active=Math.min(1,Math.hypot(x,y)),ramp=Math.min(1,elapsed/.9),blend=ramp*ramp*(3-2*ramp);
    set('--motion-x',`${((Math.sin(t*.9)*.26+x*1.55)*blend).toFixed(3)}%`);
    set('--motion-y',`${((Math.cos(t*.75)*.26+y*1.55)*blend).toFixed(3)}%`);
    set('--motion-rx',`${(-y*4.2*blend).toFixed(3)}deg`);set('--motion-ry',`${(x*4.2*blend).toFixed(3)}deg`);
    set('--motion-scale',(1+(.022+.036*active)*blend).toFixed(4));
    if(overlay)overlay.style.opacity=String(blend);if(ctx&&now-lastPaint>=32){paint(t);lastPaint=now;}
    raf=requestAnimationFrame(frame);
  }
  function running(){return ready&&visible&&!document.hidden&&!dialogOpen&&!reduced.matches&&art.isConnected;}
  function update(){if(running()){if(!raf){last=0;raf=requestAnimationFrame(frame)}}else{if(raf)cancelAnimationFrame(raf);raf=0;last=0;if(reduced.matches){reset();cleanupCanvas();}}}
  function analyze(){
    if(profile.regions.length||!ready||reduced.matches||analyzedSrc===img.currentSrc)return;
    analyzedSrc=img.currentSrc;regions=[];const token=++analysisToken;
    const proxy=new Image();proxy.crossOrigin='anonymous';proxy.onload=()=>{
      if(abort.signal.aborted||token!==analysisToken||img.currentSrc!==analyzedSrc||reduced.matches)return;
      try{const n=64,c=document.createElement('canvas');c.width=c.height=n;const p=c.getContext('2d',{willReadFrequently:true});const side=Math.min(proxy.naturalWidth,proxy.naturalHeight);p.drawImage(proxy,(proxy.naturalWidth-side)/2,(proxy.naturalHeight-side)/2,side,side,0,0,n,n);regions=textureRegions(p.getImageData(0,0,n,n).data,n);if(regions.length){art.dataset.motionScene='texture';rebuild();update();}}catch{/* CORS or canvas access unavailable: keep parallax */}
    };proxy.src=analyzedSrc;
  }
  function loaded(){if(!profile.regions.length&&img.currentSrc!==analyzedSrc){regions=[];art.dataset.motionScene=profile.name;}rebuild();analyze();update();}
  function sensor(e){if(!Number.isFinite(e.beta)||!Number.isFinite(e.gamma)||!running())return;
    if(!base)base=[e.beta,e.gamma];orientation=orientationVector(e.beta,e.gamma,...base,screen.orientation?.angle??window.orientation??0);}
  function startSensor(){if(sensorOn)return;sensorOn=true;base=null;on(window,'deviceorientation',sensor,{passive:true});}
  function syncSensorButton(){
    if(!parent||!coarse.matches||!window.DeviceOrientationEvent||!window.isSecureContext||reduced.matches)return;
    const ask=typeof DeviceOrientationEvent.requestPermission==='function';
    if(!ask||permission==='granted'){startSensor();return;}
    if(permission==='denied'||button)return;
    button=document.createElement('button');button.type='button';button.className='cover-tilt-permission';button.title='Ativar movimento por inclinação';button.setAttribute('aria-label',button.title);
    button.innerHTML='<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="8" y="4" width="9" height="16" rx="2" transform="rotate(18 12 12)"/><path d="M4 8a9 9 0 0 0 0 8m16-8a9 9 0 0 1 0 8"/></svg>';
    parent.append(button);on(button,'click',async()=>{try{permission=await DeviceOrientationEvent.requestPermission();}catch{permission='denied';}button?.remove();button=null;if(permission==='granted'&&!abort.signal.aborted)startSensor();});
  }
  function pointer(e){if(e.pointerType==='touch'&&e.type==='pointermove'&&!inside)return;const rect=art.getBoundingClientRect();if(!rect.width||!rect.height)return;inside=true;px=clamp(2*(e.clientX-rect.left)/rect.width-1);py=clamp(2*(e.clientY-rect.top)/rect.height-1);}
  const leave=()=>{inside=false;px=py=0;};
  on(art,'pointerenter',e=>{if(e.pointerType!=='touch')pointer(e)});on(art,'pointerdown',pointer);on(art,'pointermove',pointer,{passive:true});on(art,'pointerleave',leave);on(art,'pointercancel',leave);on(art,'pointerup',e=>{if(e.pointerType==='touch')leave()});
  on(img,'load',loaded);on(img,'error',()=>{ready=false;cleanupCanvas();reset();update()});
  on(document,'visibilitychange',()=>{base=null;orientation=null;leave();update()});
  on(window,'orientationchange',()=>{base=null;orientation=null;});
  if(screen.orientation?.addEventListener)on(screen.orientation,'change',()=>{base=null;orientation=null;});
  const changeMotion=()=>{if(reduced.matches){button?.remove();button=null;}else{analyzedSrc="";rebuild();analyze();syncSensorButton();}update();};on(reduced,'change',changeMotion);
  const io=typeof IntersectionObserver==='function'?new IntersectionObserver(es=>{visible=es[0].isIntersecting;update();},{threshold:.01}):null;io?.observe(art);
  const ro=typeof ResizeObserver==='function'?new ResizeObserver(()=>{if(ready&&!reduced.matches)rebuild();}):null;ro?.observe(art);
  const mo=new MutationObserver(()=>{dialogOpen=!!document.querySelector('dialog[open]');update();});document.querySelectorAll('dialog').forEach(d=>mo.observe(d,{attributes:true,attributeFilter:['open']}));
  dialogOpen=!!document.querySelector('dialog[open]');loaded();syncSensorButton();
  controller={art,reparent(){parent=art.closest('.hero-cover');if(button&&parent)parent.append(button);},destroy(){abort.abort();io?.disconnect();ro?.disconnect();mo.disconnect();if(raf)cancelAnimationFrame(raf);button?.remove();cleanupCanvas();reset();},get scene(){return profile.name}};
}
function unmount(){controller?.destroy();controller=null;}
root.NeedleMotion={mount,unmount};
})(typeof window!=='undefined'?window:globalThis);
