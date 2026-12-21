(function(){
  var boxes=document.querySelectorAll('details.lp-fb');
  for(var i=0;i<boxes.length;i++){(function(d){
    var s=d.querySelector('.lp-fb__btn');if(!s)return;
    var host=d.getAttribute('data-dialog');
    if(host){var h=document.getElementById(host);if(h){h.appendChild(d);var sp=d.previousElementSibling;if(sp&&sp.classList.contains('lp-fb-spacer'))sp.style.display='none';}}
    function sync(){s.setAttribute('aria-expanded',d.open?'true':'false');}
    function cookieOffset(){
      var bar=document.querySelector('.lc-cookie');var off=0;
      if(bar){var r=bar.getBoundingClientRect();if(r.height>0)off=r.height;}
      d.style.setProperty('--lp-cookie-offset',off+'px');
    }
    sync();cookieOffset();
    window.addEventListener('resize',cookieOffset);
    if(window.MutationObserver){new MutationObserver(cookieOffset).observe(document.body,{childList:true});}
    d.addEventListener('toggle',function(){
      sync();
      if(d.open){var a=d.querySelector('.lp-fb__link');if(a)setTimeout(function(){try{a.focus({preventScroll:true});}catch(e){a.focus();}},0);}
    });
    document.addEventListener('click',function(e){if(d.open&&!d.contains(e.target))d.open=false;});
    document.addEventListener('keydown',function(e){if(e.key==='Escape'&&d.open){e.preventDefault();e.stopPropagation();d.open=false;s.focus();}});
  })(boxes[i]);}
})();
