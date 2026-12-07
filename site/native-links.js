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
  function bind(anchor,service,fallback,nav=globalThis.navigator,launch=uri=>globalThis.location.assign(uri)){
    if(!anchor||!fallback||!isDesktop(nav))return false;
    const uri=nativeURI(service,anchor.href);
    if(!uri)return false; // Leave the original web/search link in place.
    anchor.addEventListener('click',event=>{
      if(event.defaultPrevented||event.button!==0||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return;
      event.preventDefault();
      // Do not guess whether the app opened from blur, timeout or visibility.
      // The fallback is a real HTTPS anchor and requires an explicit click.
      const web=fallback.querySelector('a');
      web.href=anchor.href;
      web.textContent='Abrir '+(service==='spotify'?'Spotify':'TIDAL')+' no navegador';
      fallback.hidden=false;
      try{launch(uri)}catch{ /* The web alternative remains available. */ }
    });
    return true;
  }
  return {isDesktop,nativeURI,bind};
});
