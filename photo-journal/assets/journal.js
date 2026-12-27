(() => {
  'use strict';
  const $ = s => document.querySelector(s);
  const {groups,profile,photos,window:windowIndex}=JSON.parse($('#collection').textContent);
  const stage=$('#stage'), cover=$('#cover'), pull=$('#pull'), cards=$('#cards');
  const roll=$('#roll'), gate=$('#gate'), strip=$('#strip'), viewer=$('#viewer'), can=$('#rewind');
  const pad=n=>String(n).padStart(2,'0');
  const reduce=()=>window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let page=0, opened=false, ids=[], current=0, label='', returnTo=pull, busy=false, frameWidth=0;
  const pageCount=Math.ceil(groups.length/4);
  const setImg=(img,i)=>{
    const photo=photos[i];
    img.src=photo.src;
    img.style.objectPosition=photo.focus.map(n=>n+'%').join(' ');
    img.draggable=false;
  };
  document.title=[profile.name,'Photo Journal'].filter(Boolean).join(' · ');
  $('.pj-signature').textContent=profile.name;
  $('.pj-profile').textContent=profile.bio;
  $('.pj-contact').textContent=profile.contact||'';
  setImg($('.pj-window'),windowIndex);
  setImg($('.pj-stamp'),(windowIndex+1)%photos.length);
  function fitInk(){
    cover.querySelectorAll('.pj-signature,.pj-profile,.pj-contact').forEach(el=>{
      el.style.fontSize='';
      let px=parseFloat(getComputedStyle(el).fontSize);
      while(px>8&&(el.scrollWidth>el.clientWidth+1||el.scrollHeight>el.clientHeight+1))
        el.style.fontSize=(px-=.5)+'px';
    });
  }
  fitInk();
  if(document.fonts) document.fonts.ready.then(fitInk);
  function layout(){
    const fit=opened?Math.min(innerWidth*.94/640,innerHeight*.91/712,1.75):Math.min(innerWidth*.72/340,innerHeight*.69/480,1.85);
    stage.style.setProperty('--fit',fit);
    if(!roll.hidden&&!busy) position(true);
  }
  function arrange(){
    const set=groups.slice(page*4,page*4+4);
    const slots=[
      [[463,318,6]],
      [[484,182,6],[280,507,-5]],
      [[484,182,6],[176,513,-6],[417,495,5]],
      [[482,191,6],[118,496,-7],[318,539,3],[516,482,6]]
    ][set.length-1];
    cards.replaceChildren();
    set.forEach((g,j)=>{
      const b=document.createElement('button');
      b.className='print';
      const [x,y,deg]=slots[j];
      b.style.cssText='--x:'+(x-320)+'px;--y:'+(y-356)+'px;--a:'+deg+'deg;--delay:'+(140+j*55)+'ms';
      b.innerHTML='<img alt=""><span><svg aria-hidden="true"><use href="#camera"/></svg><span><strong></strong><small></small></span></span>';
      setImg(b.querySelector('img'),g.cover);
      b.querySelector('strong').textContent=g.label;
      b.querySelector('small').textContent='ROLL '+pad(page*4+j+1)+'  /  '+pad(g.ids.length);
      b.setAttribute('aria-label','查看'+g.label+'，共 '+g.ids.length+' 张');
      b.onclick=()=>show(g,b);
      b.disabled=!opened;
      cards.append(b);
    });
    $('#page').textContent=pad(page+1)+' / '+pad(pageCount);
    $('#older').disabled=page===0;
    $('#newer').disabled=page===pageCount-1;
  }
  function unfold(value){
    opened=value;
    stage.classList.toggle('open',opened);
    cover.setAttribute('aria-expanded',String(opened));
    cover.setAttribute('aria-label',opened?'合上摄影手帐':'打开摄影手帐');
    pull.disabled=cards.inert=!opened;
    for(const c of cards.children) c.disabled=!opened;
    $('#pages').hidden=!opened||pageCount===1;
    layout();
  }
  function movePage(step){
    const next=page+step;
    if(next>=0&&next<pageCount){page=next;arrange();cards.firstElementChild.focus({preventScroll:true});}
  }
  $('#older').onclick=()=>movePage(-1);
  $('#newer').onclick=()=>movePage(1);
  function moveFilm(dx=0){
    strip.style.transform='translate3d('+(-frameWidth*(current+.5)+dx)+'px,0,0)';
  }
  function position(snap=false){
    strip.style.setProperty('--padding',gate.clientWidth/2+'px');
    strip.style.paddingInline='var(--padding)';
    frameWidth=strip.firstElementChild.getBoundingClientRect().width;
    can.style.setProperty('--mag',gate.clientHeight/129);
    if(snap) strip.classList.add('drag');
    moveFilm();
    if(snap){void strip.offsetWidth;strip.classList.remove('drag');}
    const last=current===ids.length-1;
    $('#status').textContent=last?'←  左滑回卷  ·  '+pad(ids.length):label+'  '+pad(current+1)+' / '+pad(ids.length);
    $('#roll .prev').disabled=current===0;
    $('#roll .next').textContent=last?'↶':'→';
    $('#roll .next').setAttribute('aria-label',last?'收回胶卷':'后一张');
    Array.from(strip.children).forEach((f,i)=>{f.tabIndex=i===current?0:-1;});
  }
  function animate(node,keys,duration){
    if(!node.animate||reduce()) return Promise.resolve();
    return node.animate(keys,{duration,easing:'cubic-bezier(.21,.74,.26,1)'}).finished.catch(()=>{});
  }
  function show(group,button){
    if(!opened||busy||!roll.hidden) return;
    locked=false;lastWheel=0;wheelSum=0;
    returnTo=button;
    ids=group?group.ids:photos.map((_,i)=>i);
    current=0;label=group?group.label:'全卷';
    strip.replaceChildren();
    ids.forEach((id,i)=>{
      const f=document.createElement('button'), img=document.createElement('img');
      f.className='frame'; f.dataset.number='35 MM   ▸   '+pad(i+1);
      f.setAttribute('aria-label','放大第 '+(i+1)+' 张');
      img.alt='';
      setImg(img,id);
      img.style.objectPosition='center';
      f.appendChild(img);
      f.onclick=()=>{current=i;position(true);enlarge();};
      strip.append(f);
    });
    stage.hidden=true;
    roll.hidden=false;
    position(true);
    can.focus({preventScroll:true});
    animate(gate,[{clipPath:'inset(0 100% 0 0)'},{clipPath:'inset(0 0% 0 0)'}],620);
    animate(strip,[{translate:(-gate.clientWidth*.55)+'px 0'},{translate:'0% 0'}],630);
    animate(can,[{opacity:.25,rotate:'-12deg'},{opacity:1,rotate:'0deg'}],415);
  }
  async function retract(){
    if(busy||roll.hidden) return;
    busy=true;
    if(!viewer.hidden) shrink();
    animate(strip,[{translate:'0% 0'},{translate:(-gate.clientWidth)+'px 0'}],440);
    await animate(gate,[{clipPath:'inset(0 0% 0 0)'},{clipPath:'inset(0 100% 0 0)'}],430);
    roll.hidden=true; strip.replaceChildren();
    stage.hidden=false; layout(); fitInk(); busy=false;
    animate(stage,[{opacity:.2},{opacity:1}],240);
    returnTo.focus({preventScroll:true});
  }
  function lightbox(){
    const id=ids[current], img=$('#viewer img');
    setImg(img,id);
    img.alt=label+' '+pad(current+1);
    $('#brand').textContent=photos[id].brand;
    $('#viewer figcaption').hidden=!photos[id].brand;
    $('#viewer figure').classList.toggle('blank',!photos[id].brand);
    $('#viewer .prev').disabled=current===0;
    $('#viewer .next').disabled=current===ids.length-1;
  }
  function enlarge(){
    if(busy||roll.hidden) return;
    viewer.hidden=false;roll.inert=true;lightbox();
    $('#viewer .exit').focus({preventScroll:true});
    animate($('#viewer figure'),[{scale:'.87',opacity:.4},{scale:1,opacity:1}],240);
  }
  function shrink(){
    viewer.hidden=true;roll.inert=false;
    $('#viewer img').removeAttribute('src');
    strip.children[current].focus({preventScroll:true});
  }
  function step(dir){
    if(busy||roll.hidden)return;
    if(current+dir>=ids.length){
      if(viewer.hidden)retract();
      return;
    }
    current=Math.max(0,current+dir);
    position();
    if(!viewer.hidden)lightbox();
    else if(strip.contains(document.activeElement))strip.children[current].focus({preventScroll:true});
  }
  function back(){
    if(!viewer.hidden)shrink();
    else if(!roll.hidden)retract();
    else if(opened){unfold(false);cover.focus({preventScroll:true});}
  }
  can.onclick=$('#roll .exit').onclick=retract;
  $('#viewer .exit').onclick=shrink;
  viewer.onclick=e=>{if(e.target===viewer||e.target.closest('figure'))shrink();};
  document.querySelectorAll('.prev').forEach(b=>b.onclick=()=>step(-1));
  document.querySelectorAll('.next').forEach(b=>b.onclick=()=>step(1));
  cover.onclick=()=>unfold(!opened);
  pull.onclick=()=>show(null,pull);
  function gesture(node,move,end){
    let start=null, captured=false, block=false;
    node.addEventListener('pointerdown',e=>{
      if(!e.isPrimary||e.button!==0||busy||e.target.closest('#viewer button')) return;
      block=false; captured=false; start={x:e.clientX,y:e.clientY,id:e.pointerId};
      if(node===pull||node===cover)node.setPointerCapture(e.pointerId);
    });
    node.addEventListener('pointermove',e=>{
      if(!start||start.id!==e.pointerId)return;
      const dx=e.clientX-start.x;
      if(!captured&&Math.abs(dx)>6&&Math.abs(dx)>Math.abs(e.clientY-start.y)){
        node.setPointerCapture(e.pointerId); captured=true;
      }
      if(captured)move(dx);
    });
    function finish(e){
      if(!start||start.id!==e.pointerId)return;
      const dx=e.clientX-start.x;
      start=null;
      if(captured||(node===pull&&dx>30)){
        block=true;
        end(e.type==='pointerup'?dx:0);
        setTimeout(()=>{block=false;},350);
      }
    }
    for(const name of ['pointerup','pointercancel','lostpointercapture'])node.addEventListener(name,finish);
    node.addEventListener('click',e=>{
      if(block&&e.detail!==0){e.preventDefault();e.stopImmediatePropagation();block=false;}
    },true);
  }
  gesture(cover,()=>{},dx=>{if(Math.abs(dx)>30)unfold(!opened);});
  gesture(pull,dx=>{
    pull.classList.add('drag');pull.style.setProperty('--drag',Math.min(82,Math.max(0,dx))+'px');
  },dx=>{pull.classList.remove('drag');pull.style.removeProperty('--drag');if(dx>30)show(null,pull);});
  gesture(gate,dx=>{
    strip.classList.add('drag');
    moveFilm(dx*((current===0&&dx>0)||(current===ids.length-1&&dx<0) ? .25 : 1));
  },dx=>{
    strip.classList.remove('drag');
    if(Math.abs(dx)>Math.min(66,frameWidth*.15))step(dx<0?1:-1);else position();
  });
  gesture(viewer,()=>{},dx=>{if(Math.abs(dx)>36)step(dx<0?1:-1);});
  let wheelSum=0, lastWheel=0, locked=false;
  gate.addEventListener('wheel',e=>{
    e.preventDefault();
    if(e.timeStamp-lastWheel>175){wheelSum=0;locked=false;}
    lastWheel=e.timeStamp;
    if(locked||busy)return;
    wheelSum+=(Math.abs(e.deltaX)>Math.abs(e.deltaY)?e.deltaX:e.deltaY)*(e.deltaMode===1?16:1);
    if(Math.abs(wheelSum)>40){locked=true;step(Math.sign(wheelSum));}
  },{passive:false});
  addEventListener('keydown',e=>{
    if(e.key==='Escape')back();
    else if(e.key==='ArrowRight'||e.key==='ArrowLeft'){
      e.preventDefault();
      const dir=e.key==='ArrowRight'?1:-1;
      if(!roll.hidden)step(dir);
      else if(opened&&pageCount>1)movePage(dir);
    }
  });
  addEventListener('resize',layout);
  arrange();unfold(false);
})();
