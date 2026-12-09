const {test}=require('node:test');const assert=require('node:assert/strict');const {matchAlbum,firstTrack,sourceURL,storeURL,precomputed}=require('../site/reveal-preview.js');
const a={id:'a',title:'Kind of Blue',artist:'Miles Davis',date:'1959',track_count:5,sample_tracks:['So What','Flamenco Sketches']};
const album={wrapperType:'collection',collectionType:'Album',collectionName:a.title,artistName:a.artist,collectionId:123,releaseDate:'2009-01-01',trackCount:6,collectionViewUrl:'https://music.apple.com/pt/album/kind-of-blue/123'};
const track={wrapperType:'track',kind:'song',collectionName:a.title,collectionId:123,discNumber:1,trackNumber:1,trackName:'So What',previewUrl:'https://audio-ssl.itunes.apple.com/test.m4a'};
test('reissued date and track count no longer block a matching album',()=>assert.equal(matchAlbum(a,[album]),album));
test('original date and track count outrank reissues',()=>{const orig={...album,collectionId:456,releaseDate:'1959-08-17',trackCount:5};assert.equal(matchAlbum(a,[album,orig]),orig)});
test('artist identity cannot be relaxed',()=>assert.equal(matchAlbum(a,[{...album,artistName:'Someone else'}]),null));
test('first track verified even for reissue',()=>assert.equal(firstTrack(a,album,[track]).title,'So What'));
test('reject second track or disc',()=>{assert.equal(firstTrack(a,album,[{...track,trackNumber:2}]),null);assert.equal(firstTrack(a,album,[{...track,discNumber:2}]),null)});
test('reject unrelated first track when known',()=>assert.equal(firstTrack(a,album,[{...track,trackName:'Different'}]),null));
test('index validation checks title, artist, and source',()=>{const p={url:track.previewUrl,store:album.collectionViewUrl,title:track.trackName,artist:a.artist,album:a.title};assert.equal(precomputed(a,p).title,'So What');assert.equal(precomputed(a,{...p,artist:'wrong'}),null);assert.equal(precomputed(a,{...p,url:'https://evil.test/audio'}),null)});
test('unsafe audio and store links rejected',()=>{assert.equal(sourceURL('https://itunes.apple.com.evil.test/preview'),null);assert.equal(storeURL('https://music.apple.com/pt/playlist/123'),null)});
test('prepared index starts audio synchronously from reveal click, with manual fallback if denied',async()=>{
 const old={fetch:global.fetch,document:global.document,Audio:global.Audio};let played=0,paused=0;const els=[];
 class Element{constructor(tag){this.tag=tag;this.children=[];els.push(this)}setAttribute(){}append(...x){this.children.push(...x)}addEventListener(){}remove(){}}
 class Audio{constructor(){this.src='';this.currentTime=0;this.duration=30}play(){played++;return Promise.reject(Error('gesture denied'))}pause(){paused++}removeAttribute(){this.src=''}load(){}addEventListener(){}}
 global.document={hidden:false,body:new Element('body'),createElement:t=>new Element(t),querySelector:()=>null};global.Audio=Audio;
 global.fetch=async()=>({ok:true,json:async()=>({[a.id]:{album:a.title,artist:a.artist,title:track.trackName,url:track.previewUrl,store:album.collectionViewUrl,checked:new Date().toISOString().slice(0,10)}})});
 try{await global.NeedlePreview.prepare(a);global.NeedlePreview.start(a);assert.equal(played,1);await new Promise(r=>setImmediate(r));const toggle=els.find(e=>e.className==='preview-toggle');assert.equal(toggle.textContent,'▶');toggle.onclick();assert.equal(played,2);await new Promise(r=>setImmediate(r));global.NeedlePreview.stop();assert.equal(paused,1)}finally{global.NeedlePreview.stop();Object.assign(global,old)}
});
