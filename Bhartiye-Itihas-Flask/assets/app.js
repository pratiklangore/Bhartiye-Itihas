(function(){
if(!matchMedia('(pointer:coarse)').matches&&!matchMedia('(prefers-reduced-motion: reduce)').matches){
 var d=document.createElement('div'),r=document.createElement('div');d.className='cur-dot';r.className='cur-ring';document.body.appendChild(d);document.body.appendChild(r);
 var x=innerWidth/2,y=innerHeight/2,rx=x,ry=y,last=0;
 addEventListener('mousemove',function(ev){x=ev.clientX;y=ev.clientY;d.style.transform='translate('+x+'px,'+y+'px)';var n=performance.now();if(n-last>45){last=n;var s=document.createElement('i');s.className='spark';s.style.left=x+'px';s.style.top=y+'px';s.style.setProperty('--dx',(Math.random()*30-15)+'px');document.body.appendChild(s);setTimeout(function(){s.remove()},900)}});
 (function loop(){rx+=(x-rx)*.15;ry+=(y-ry)*.15;r.style.transform='translate('+rx+'px,'+ry+'px)';requestAnimationFrame(loop)})();
 document.addEventListener('mouseover',function(ev){r.classList.toggle('hot',!!(ev.target.closest&&ev.target.closest('a,button,.card,input,select,textarea,label')))});
 document.body.classList.add('has-cursor');
}
var w=document.querySelector('.c3d');
if(w){var it=[].slice.call(w.children),n=it.length,step=360/n,R=300,cur=0,t;
 function place(){it.forEach(function(el,i){el.style.transform='rotateY('+((i-cur)*step)+'deg) translateZ('+R+'px)';el.classList.toggle('front',i===(((cur%n)+n)%n))})}
 place();
 document.querySelectorAll('[data-c3d]').forEach(function(b){b.onclick=function(){cur+=+b.dataset.c3d;place()}});
 function auto(){t=setInterval(function(){cur++;place()},4500)}auto();
 w.parentNode.onmouseenter=function(){clearInterval(t)};w.parentNode.onmouseleave=auto;
}
})();
