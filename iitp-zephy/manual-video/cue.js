(function(){
var cards=[].slice.call(document.querySelectorAll('.card')),cur=0,deck=document.getElementById('deck');
var fs=28,mode='one',pos=document.getElementById('pos'),fl=document.getElementById('fs');
function fit(){var avail=window.innerWidth-24,availH=window.innerHeight-70,w=297*3.7795,h=210*3.7795;
 var sc=mode==='one'?Math.min(avail/w,availH/h):Math.min(avail/w,1);
 cards.forEach(function(c){c.style.transform='scale('+sc+')';c.style.marginBottom=(h*sc-h)+'px';c.style.marginRight=(w*sc-w)+'px';});
 deck.style.alignItems='center';
 if(mode==='one'){cards.forEach(function(c){c.style.marginRight='';c.style.marginBottom='';});
  var on=cards[cur];on.style.marginLeft=Math.max(0,(window.innerWidth-w*sc)/2)+'px';on.style.marginBottom=(h*sc-h)+'px';}
 else cards.forEach(function(c){c.style.marginLeft='auto';c.style.marginRight=(w*sc-w)+'px';c.style.marginLeft=Math.max(0,(window.innerWidth-w*sc)/2)+'px';});}
function show(i){cur=Math.max(0,Math.min(cards.length-1,i));cards.forEach(function(c,k){c.classList.toggle('on',k===cur)});
 pos.textContent=(cur+1)+' / '+cards.length;fl.textContent=fs+'pt';
 document.body.className=mode;fit();if(mode==='all')cards[cur].scrollIntoView({block:'center'});}
function setfs(v){fs=Math.max(20,Math.min(44,v));document.documentElement.style.setProperty('--fs',fs+'pt');fl.textContent=fs+'pt';}
document.getElementById('prev').onclick=function(){show(cur-1)};
document.getElementById('next').onclick=function(){show(cur+1)};
document.getElementById('fm').onclick=function(){setfs(fs-2)};
document.getElementById('fp').onclick=function(){setfs(fs+2)};
document.getElementById('all').onclick=function(){mode=mode==='one'?'all':'one';this.textContent=mode==='one'?'전체 보기':'한 장씩 보기';show(cur)};
document.getElementById('pr').onclick=function(){try{window.print()}catch(e){}};
document.addEventListener('keydown',function(e){
 if(e.key==='ArrowRight'||e.key==='PageDown'||e.key===' '){e.preventDefault();show(cur+1)}
 else if(e.key==='ArrowLeft'||e.key==='PageUp'){e.preventDefault();show(cur-1)}
 else if(e.key==='Home')show(0);else if(e.key==='End')show(cards.length-1);
 else if(e.key==='+'||e.key==='=')setfs(fs+2);else if(e.key==='-')setfs(fs-2);});
window.addEventListener('resize',fit);
var h=parseInt((location.hash||'').slice(1),10);show(isNaN(h)?0:h-1);
})();
