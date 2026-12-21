/* Лапки · cookie-баннер */
(function(){
  "use strict";
  var KEY = "lapki-consent";
  var LEGACY_KEY = "lapkicat-consent";
  var POLICY_URL = "https://lapkidoc.ru/privacy.html";

  var stored = null;
  try{
    stored = localStorage.getItem(KEY);
    if(!stored){
      stored = localStorage.getItem(LEGACY_KEY);
      if(stored){ try{ localStorage.setItem(KEY, stored); }catch(e){} }
    }
  }catch(e){}

  if(stored === "all" || stored === "essential"){ return; }

  var spacer = document.createElement("div");
  spacer.className = "lc-cookie-spacer";
  spacer.setAttribute("aria-hidden","true");

  var bar = document.createElement("div");
  bar.className = "lc-cookie";
  bar.setAttribute("role","region");
  bar.setAttribute("aria-label","Cookie");

  var inner = document.createElement("div");
  inner.className = "lc-cookie__inner";

  var text = document.createElement("p");
  text.className = "lc-cookie__text";
  text.appendChild(document.createTextNode("Мы используем cookie для работы сайта и аналитики. Аналитический счётчик подключается только после нажатия «Принять». Подробнее — "));
  var link = document.createElement("a");
  link.href = POLICY_URL;
  link.textContent = "в политике обработки персональных данных";
  text.appendChild(link);
  text.appendChild(document.createTextNode("."));

  var actions = document.createElement("div");
  actions.className = "lc-cookie__actions";

  function bottomBarHeight(){
    var nav = document.querySelector("nav");
    if(!nav || !window.getComputedStyle){ return 0; }
    var style = window.getComputedStyle(nav);
    if(style.position !== "fixed"){ return 0; }
    var rect = nav.getBoundingClientRect();
    if(rect.height > 0 && rect.bottom >= window.innerHeight - 2 && rect.top > window.innerHeight / 2){
      return Math.ceil(rect.height);
    }
    return 0;
  }

  function layout(){
    if(!bar.parentNode){ return; }
    var offset = bottomBarHeight();
    bar.style.bottom = offset + "px";
    var height = bar.getBoundingClientRect().height;
    spacer.style.height = Math.max(0, Math.ceil(height + 8)) + "px";
  }

  function choose(value){
    try{
      localStorage.setItem(KEY, value);
      localStorage.setItem(LEGACY_KEY, value);
    }catch(e){}
    if(spacer.parentNode){ spacer.parentNode.removeChild(spacer); }
    if(bar.parentNode){ bar.parentNode.removeChild(bar); }
    document.dispatchEvent(new CustomEvent("lapki:consent", {detail:value}));
    document.dispatchEvent(new CustomEvent("lapkicat:consent", {detail:value}));
  }

  function button(label, value, ghost){
    var b = document.createElement("button");
    b.type = "button";
    b.className = "lc-cookie__btn" + (ghost ? " lc-cookie__btn--ghost" : "");
    b.textContent = label;
    b.addEventListener("click", function(){ choose(value); });
    return b;
  }

  actions.appendChild(button("Принять","all",false));
  actions.appendChild(button("Только необходимые","essential",true));

  inner.appendChild(text);
  inner.appendChild(actions);
  bar.appendChild(inner);
  document.body.appendChild(spacer);
  document.body.appendChild(bar);

  layout();
  if(window.requestAnimationFrame){ window.requestAnimationFrame(layout); }
  window.addEventListener("resize", layout);
  if(window.ResizeObserver){ new ResizeObserver(layout).observe(bar); }
})();
