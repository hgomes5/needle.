const {test}=require('node:test'),a=require('node:assert/strict');
const {scene,orientationVector}=require('../site/cover-motion.js');
test('steam is local and stays above the cup',()=>{let p=scene({id:'worldpeace-tea'});a.equal(p.name,'steam');a(p.regions.length>0);for(const r of p.regions){a(r.y+r.h<=.60);a(r.x>=0&&r.x+r.w<=1)}});
test('known abstract art has regions',()=>a.equal(scene({artist:'Akusmi',title:'Terra Incognita'}).regions.length,2));
test('unknown imagery gets safe parallax, not invented semantic masks',()=>a.deepEqual(scene({genre:'Jazz'}).regions,[]));
test('calibrate and clamp sensors',()=>{a.deepEqual(orientationVector(45,5,45,5),[0,0]);a.deepEqual(orientationVector(70,50,45,5),[1,1]);a.equal(orientationVector(-179,0,179,0)[1],2/19)});
test('landscape rotates axes',()=>{const v=orientationVector(19,0,0,0,90);a(Math.abs(v[0]-1)<1e-8);a(Math.abs(v[1])<1e-8)});
test('texture analysis rejects flat colours and high-frequency edges; finds smooth peripheral texture',()=>{const {textureRegions}=require('../site/cover-motion.js');const n=64,make=fn=>{const p=new Uint8ClampedArray(n*n*4);for(let y=0;y<n;y++)for(let x=0;x<n;x++){const i=(y*n+x)*4;p[i]=p[i+1]=p[i+2]=fn(x,y);p[i+3]=255}return p};a.equal(textureRegions(make(()=>80),n).length,0);a.equal(textureRegions(make((x,y)=>(x+y)%2?255:0),n).length,0);const r=textureRegions(make((x,y)=>35+x*2+y),n);a(r.length>0&&r.length<=2);a(r.every(v=>v.dx<=.006&&v.dy<=.004))});
