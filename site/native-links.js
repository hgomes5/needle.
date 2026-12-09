/* Native streaming links. A web page cannot reliably inspect installed apps. */
(function(root,factory){
  const api=factory();
  if(typeof module==='object'&&module.exports)module.exports=api;
  else root.NeedleNativeLinks=api;
})(typeof globalThis!=='undefined'?globalThis:this,function(){
  'use strict';
  function isDesktop(nav){
    const ua=String(nav?.userAgent||''), platform=String(nav?.userAgentData?.platform||nav?.platform||'');
    if(nav?.userAgentData?.mobile||/Android|iPhone|iPad|iPod|Mobile|Windows Phone/i.test(ua))return false;
    if(/Mac/i.test(platform)&&Number(nav?.maxTouchPoints)>1)return false; // iPad desktop UA
    return /Windows|Win32|Win64|Macintosh|MacIntel|macOS|Linux|X11/i.test(ua+' '+platform);
  }
  function nativeURI(service,url){
    let u;try{u=new URL(url)}catch{return ''}
    if(u.protocol!=='https:'||u.port||u.username||u.password)return '';
    if(service==='spotify'&&u.hostname==='open.spotify.com'){
      const m=u.pathname.match(/^\/(?:intl-[a-z]{2}(?:-[a-z]{2})?\/)?album\/([A-Za-z0-9]{22})\/?$/i);
      if(m)return 'spotify:album:'+m[1];
    }
    if(service==='tidal'&&['tidal.com','www.tidal.com','listen.tidal.com'].includes(u.hostname)){
      const m=u.pathname.match(/^\/(?:browse\/)?album\/([0-9]{1,20})(?:\/u)?\/?$/);
      if(m)return 'tidal://album/'+m[1];
    }
    return '';
  }
  // The OS does not report whether an external protocol succeeded. A focus/visibility
  // change cancels the heuristic web fallback rather than opening both players.
  let pending=null;
  function bind(anchor,service,nav=globalThis.navigator,env=globalThis){
    if(!anchor||!isDesktop(nav))return false;
    const uri=nativeURI(service,anchor.href);
    if(!uri)return false;
    const web=anchor.href;
    anchor.addEventListener('click',event=>{
      if(event.defaultPrevented||event.button!==0||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return;
      event.preventDefault();pending?.();
      const doc=env.document;let timer,active=true;
      const cleanup=()=>{if(!active)return;active=false;env.clearTimeout(timer);env.removeEventListener('blur',cleanup);env.removeEventListener('pagehide',cleanup);doc.removeEventListener('visibilitychange',visibility);if(pending===cleanup)pending=null};
      const visibility=()=>{if(doc.hidden)cleanup()};
      const fallback=()=>{const should=active&&!doc.hidden&&doc.hasFocus();cleanup();if(should)env.location.assign(web)};
      pending=cleanup;env.addEventListener('blur',cleanup);env.addEventListener('pagehide',cleanup);doc.addEventListener('visibilitychange',visibility);
      // Stay on the current document so the external-protocol prompt originates from the user's click.
      timer=env.setTimeout(fallback,4500);
      try{env.location.assign(uri)}catch{fallback()}
    });
    return true;
  }
  return {isDesktop,nativeURI,bind};
});
