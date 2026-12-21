/* Лапки · Яндекс.Метрика после согласия. */
(function(){
  "use strict";
  var YM_ID = "114928770";
  if(!YM_ID){ return; }

  var loaded = false;

  function readConsent(){
    try{
      var value = localStorage.getItem("lapki-consent");
      if(value){ return value; }
      return localStorage.getItem("lapkicat-consent");
    }catch(e){ return null; }
  }

  function init(){
    if(loaded){ return; }
    loaded = true;

    (function(m,e,t,r,i,k,a){
      m[i]=m[i]||function(){(m[i].a=m[i].a||[]).push(arguments)};
      m[i].l=1*new Date();
      for(var j=0;j<document.scripts.length;j++){
        if(document.scripts[j].src===r){return;}
      }
      k=e.createElement(t); a=e.getElementsByTagName(t)[0];
      k.async=1; k.src=r; a.parentNode.insertBefore(k,a);
    })(window,document,"script","https://mc.yandex.ru/metrika/tag.js","ym");

    window.ym(YM_ID,"init",{clickmap:true,trackLinks:true,accurateTrackBounce:true});
  }

  window.lapkiGoal = function(name){
    if(!name || readConsent() !== "all"){ return; }
    if(typeof window.ym !== "function"){ return; }
    try{ window.ym(YM_ID,"reachGoal",String(name)); }catch(e){}
  };

  if(readConsent() === "all"){ init(); }

  function onConsent(event){
    if(event && event.detail === "all"){ init(); }
  }
  document.addEventListener("lapki:consent", onConsent);
  document.addEventListener("lapkicat:consent", onConsent);
})();
