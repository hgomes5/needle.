const MAX=750000, TOKEN=/^[a-f0-9]{64}$/, UUID=/^[a-f0-9-]{36}$/i;
const envelope=(s,max=MAX)=>typeof s==='string'&&s.length<=max&&/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(s)&&s.split('.')[0].length===16;
const hash=async s=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s))),x=>x.toString(16).padStart(2,'0')).join('');
class Http extends Error{constructor(status,message){super(message);this.status=status}}
function requireThat(ok,status=400,message='Pedido inválido'){if(!ok)throw new Http(status,message)}
async function body(req){requireThat((req.headers.get('content-type')||'').includes('application/json'),415);const reader=req.body?.getReader();requireThat(reader);let n=0,parts=[];for(;;){const {done,value}=await reader.read();if(done)break;n+=value.length;if(n>MAX+4096){await reader.cancel();throw new Http(413,'Dados demasiado grandes')}parts.push(value)}const bytes=new Uint8Array(n);let i=0;for(const p of parts){bytes.set(p,i);i+=p.length}try{const v=JSON.parse(new TextDecoder().decode(bytes));requireThat(v&&typeof v==='object'&&!Array.isArray(v));return v}catch{throw new Http(400,'JSON inválido')}}
const label=s=>typeof s==='string'&&s.trim()?s.trim().slice(0,60):'Dispositivo';
const changes=r=>r.meta.changes;
export default {async fetch(req,env){
 const origin=req.headers.get('Origin'), allowed=env.ALLOWED_ORIGIN;const headers={'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','Vary':'Origin','X-Content-Type-Options':'nosniff'};
 if(origin&&origin===allowed)Object.assign(headers,{'Access-Control-Allow-Origin':origin,'Access-Control-Allow-Headers':'Content-Type, Authorization','Access-Control-Allow-Methods':'POST, OPTIONS','Access-Control-Max-Age':'86400'});
 const res=(v,status=200)=>new Response(JSON.stringify(v),{status,headers});
 try{
 const path=new URL(req.url).pathname;
 if(origin&&origin!==allowed)return res({error:'Origem não autorizada'},403);
 if(req.method==='OPTIONS')return new Response(null,{status:204,headers});
 if(path==='/health'&&req.method==='GET')return res({ok:true,version:1});
 requireThat(req.method==='POST',405);const b=await body(req), db=env.DB;
 const q=(sql,...args)=>db.prepare(sql).bind(...args);
 if(path==='/profile/create'||path==='/device/connect'){
  requireThat(TOKEN.test(b.proof)&&TOKEN.test(b.token));
  if(env.PUBLIC_LIMIT){const r=await env.PUBLIC_LIMIT.limit({key:req.headers.get('CF-Connecting-IP')||'unknown'});requireThat(r.success,429,'Demasiadas tentativas; tenta mais tarde')}
  const codeHash=await hash(b.proof), tokenHash=await hash(b.token),id=crypto.randomUUID(),now=Date.now();
  if(path==='/profile/create'){
   requireThat(envelope(b.wrapped,256)&&envelope(b.snapshot));const profile=crypto.randomUUID();
   await db.batch([q('INSERT INTO profiles(id,code_hash,wrapped_key,snapshot,created_at) VALUES(?,?,?,?,?)',profile,codeHash,b.wrapped,b.snapshot,now),q('INSERT INTO devices VALUES(?,?,?,?,?)',id,profile,tokenHash,label(b.label),now)]);
   return res({device:id,revision:0,wrapped:b.wrapped,snapshot:b.snapshot});
  }
  const p=await q('SELECT id FROM profiles WHERE code_hash=?',codeHash).first();requireThat(p,401,'Código inválido');
  const r=await q('INSERT INTO devices SELECT ?,id,?,?,? FROM profiles WHERE id=? AND code_hash=? AND (SELECT COUNT(*) FROM devices WHERE profile_id=?)<20',id,tokenHash,label(b.label),now,p.id,codeHash,p.id).run();requireThat(changes(r)===1,409,'Código alterado ou limite de 20 dispositivos');
  const v=await q('SELECT wrapped_key AS wrapped,snapshot,revision FROM profiles WHERE id=? AND code_hash=?',p.id,codeHash).first();requireThat(v,401,'Código alterado');return res({device:id,...v});
 }
 const token=(req.headers.get('Authorization')||'').replace(/^Bearer /,'');requireThat(TOKEN.test(token),401,'Dispositivo não autorizado');const th=await hash(token);
 const d=await q('SELECT id,profile_id FROM devices WHERE token_hash=?',th).first();requireThat(d,401,'Dispositivo removido');const p=d.profile_id;
 const guard='EXISTS(SELECT 1 FROM devices WHERE profile_id=? AND token_hash=?)';
 if(path==='/sync/pull'){const v=await q(`SELECT snapshot,revision FROM profiles WHERE id=? AND ${guard}`,p,p,th).first();requireThat(v,401,'Dispositivo removido');return res(v)}
 if(path==='/sync/push'){requireThat(Number.isSafeInteger(b.revision)&&b.revision>=0&&envelope(b.snapshot));const r=await q(`UPDATE profiles SET snapshot=?,revision=revision+1 WHERE id=? AND revision=? AND ${guard}`,b.snapshot,p,b.revision,p,th).run();requireThat(changes(r)===1,409,'Versão alterada; sincronizar novamente');return res({revision:b.revision+1})}
 if(path==='/devices'){const r=await q(`SELECT id,label,created_at FROM devices WHERE profile_id=? AND ${guard} ORDER BY created_at`,p,p,th).all();return res({devices:r.results,current:d.id})}
 if(path==='/device/disconnect'){await q('DELETE FROM devices WHERE token_hash=?',th).run();return res({ok:true})}
 if(path==='/device/revoke'){requireThat(typeof b.id==='string'&&UUID.test(b.id)&&b.id!==d.id);await q(`DELETE FROM devices WHERE profile_id=? AND id=? AND ${guard}`,p,b.id,p,th).run();return res({ok:true})}
 if(path==='/profile/rotate'){requireThat(TOKEN.test(b.proof)&&envelope(b.wrapped,256));const ch=await hash(b.proof);const r=await db.batch([q(`UPDATE profiles SET code_hash=?,wrapped_key=? WHERE id=? AND ${guard}`,ch,b.wrapped,p,p,th),q(`DELETE FROM devices WHERE profile_id=? AND id<>? AND ${guard}`,p,d.id,p,th)]);requireThat(changes(r[0])===1,401,'Dispositivo removido');return res({ok:true})}
 if(path==='/profile/delete'){const r=await q(`DELETE FROM profiles WHERE id=? AND ${guard}`,p,p,th).run();requireThat(changes(r)===1,401,'Dispositivo removido');return res({ok:true})}
 return res({error:'Pedido desconhecido'},404);
 }catch(e){return res({error:e instanceof Http?e.message:'Serviço temporariamente indisponível'},e instanceof Http?e.status:503)}
}};
