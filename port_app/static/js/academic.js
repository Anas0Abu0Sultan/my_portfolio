(() => {
  document.querySelector('[data-language]')?.addEventListener('click',event=>{event.currentTarget.hash=location.hash;});
  document.querySelectorAll('.offer-row').forEach(row=>{
    if(!('HTMLDialogElement' in window))return;
    const content=row.querySelector('[data-offer-content]'), dialog=document.createElement('dialog');
    dialog.className='offer-content academic';dialog.lang=document.documentElement.lang;dialog.dir=document.documentElement.dir;
    dialog.innerHTML=content.innerHTML;const heading=dialog.querySelector('h3');heading.id=`dialog-${row.id}`;dialog.setAttribute('aria-labelledby',heading.id);
    const close=dialog.querySelector('.offer-close');close.hidden=false;close.onclick=()=>dialog.close();
    document.body.append(dialog);
    row.querySelector('summary').addEventListener('click',event=>{event.preventDefault();dialog.showModal();});
    dialog.addEventListener('keydown',event=>{
      if(event.key!=='Tab')return;
      const controls=[...dialog.querySelectorAll('a[href],button:not([disabled]),[tabindex]:not([tabindex="-1"])')].filter(el=>el.getClientRects().length);
      const first=controls[0],last=controls.at(-1);
      if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus();}
      else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus();}
    });
    dialog.addEventListener('close',()=>row.querySelector('summary').focus());
    dialog.addEventListener('click',event=>{if(event.target===dialog){const r=dialog.getBoundingClientRect();if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom)dialog.close();}});
  });
  const copy=document.querySelector('[data-copy]');if(copy&&navigator.clipboard){copy.hidden=false;copy.onclick=async()=>{try{await navigator.clipboard.writeText(copy.dataset.copy);document.querySelector('[data-copy-status]').textContent=document.documentElement.lang==='ar'?'تم نسخ البريد الإلكتروني.':'Email copied.';}catch{document.querySelector('[data-copy-status]').textContent=copy.dataset.copy;}};}
  const print=document.querySelector('[data-print]');if(print){print.hidden=false;print.onclick=()=>window.print();}
})();
(() => {
  const root=document.documentElement;
  if(!root.hasAttribute('data-academic-page'))return;
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const compact=innerWidth<700||(navigator.hardwareConcurrency||4)<=4||(navigator.deviceMemory||4)<=4||navigator.connection?.saveData;
  const theme=document.querySelector('[data-theme-toggle]');
  try{root.dataset.theme=localStorage.getItem('academic-theme')||'dark';}catch{root.dataset.theme='dark';}
  if(theme){theme.hidden=false;theme.setAttribute('aria-label',root.lang==='ar'?'تبديل الوضع الفاتح والداكن':'Toggle light and dark theme');theme.onclick=()=>{root.dataset.theme=root.dataset.theme==='light'?'dark':'light';try{localStorage.setItem('academic-theme',root.dataset.theme);}catch{}sync();};}
  const effects=[],networks=[];
  let networkFrame=0,networkSuspended=false,networkDisposed=false;
  function queueNetworks(){
    if(networkDisposed||networkSuspended||!networks.some(effect=>effect.active())){cancelAnimationFrame(networkFrame);networkFrame=0;return;}
    if(!networkFrame)networkFrame=requestAnimationFrame(drawNetworks);
  }
  function drawNetworks(time){
    networkFrame=0;
    // Read pending geometry together, before any canvas or transform writes.
    networks.forEach(effect=>effect.measure());
    networks.forEach(effect=>effect.draw(time));
    queueNetworks();
  }
  function createEffect(host,canvas,kind){
    const context=canvas?.getContext('2d',{alpha:true});if(!host||!context)return;
    let width=0,height=0,hostHeight=0,documentTop=0,documentLeft=0,offset=0,points=[],visible=false,frame=0,last=0,elapsed=0;
    let resizePending=true,positionPending=true,boxPending=null,columns=0,rows=0,buckets=[],pairs=[],pairsDirty=true;
    const reach=compact?210:270;
    const pointer={x:-1000,y:-1000};
    function active(){return visible&&!document.hidden&&!reduced.matches&&!(kind==='network'&&(networkSuspended||networkDisposed));}
    function position(){
      positionPending=false;
      const next=kind==='network'?Math.max(0,Math.min(hostHeight-height,scrollY-documentTop-80)):0;
      if(kind==='network'&&next===offset)return;
      offset=next;
      canvas.style.transform=`translate3d(0,${offset}px,0)`;
    }
    function resize(measuredBox){
      if(kind==='network'&&!measuredBox){resizePending=true;queueNetworks();return;}
      const box=measuredBox||host.getBoundingClientRect(),oldWidth=width,oldHeight=height;
      documentTop=box.top+scrollY;documentLeft=box.left;width=box.width;hostHeight=box.height;
      const nextHeight=kind==='network'?Math.min(hostHeight,innerHeight+160,1100):hostHeight;
      // The existing overscan accommodates mobile browser bars without bitmap churn.
      height=kind==='network'&&width===oldWidth&&oldHeight&&Math.abs(nextHeight-oldHeight)<80&&oldHeight<=hostHeight?oldHeight:nextHeight;
      const ratio=Math.min(devicePixelRatio,compact?1:1.5);
      const pixelWidth=Math.round(width*ratio),pixelHeight=Math.round(height*ratio);
      if(kind==='curtain'||canvas.width!==pixelWidth||canvas.height!==pixelHeight){
        canvas.width=pixelWidth;canvas.height=pixelHeight;canvas.style.height=`${height}px`;context.setTransform(ratio,0,0,ratio,0,0);
      }
      if(kind==='network'){
        if(!points.length)points=Array.from({length:compact?16:32},(_,id)=>({id,cell:-1,x:Math.random()*width,y:Math.random()*height,dx:(Math.random()-.5)*21,dy:(Math.random()-.5)*18,phase:Math.random()*Math.PI*2}));
        else if(oldWidth!==width||oldHeight!==height)points.forEach(p=>{p.x*=width/oldWidth;p.y*=height/oldHeight;});
        if(!buckets.length||oldWidth!==width||oldHeight!==height){
          columns=Math.max(1,Math.ceil(width/reach));rows=Math.max(1,Math.ceil(height/reach));
          buckets=Array.from({length:columns*rows},()=>[]);points.forEach(p=>{p.cell=-1;});pairsDirty=true;
        }
      }
      resizePending=false;boxPending=null;
      position();
    }
    function update(){
      if(kind==='network'){
        if(!active())last=0;
        if(reduced.matches)context.clearRect(0,0,width,height);
        queueNetworks();return;
      }
      if(kind==='curtain')root.dataset.heroActive=visible&&!document.hidden?'yes':'no';
      cancelAnimationFrame(frame);last=0;
      if(active())frame=requestAnimationFrame(draw);
      else if(reduced.matches)context.clearRect(0,0,width,height);
    }
    function draw(time){
      if(!active())return;
      if(kind==='network'){
        if(boxPending)resize(boxPending);
        if(positionPending)position();
      }
      if(!last)last=time;const delta=time-last;
      if(delta>=(compact?50:33)){
        last=time;const step=Math.min(delta,100)/1000;elapsed+=step;
        context.clearRect(0,0,width,height);const rgb=root.dataset.theme==='light'?'0,100,94':'94,234,212';
        if(kind==='curtain'){
          const mirrored=root.dir==='rtl';
          for(let band=0;band<(compact?5:8);band++){
            const origin=width*(.51+band*.085),path=[],samples=compact?18:30;
            for(let i=0;i<=samples;i++){const y=height*i/samples;let x=origin+Math.sin(i/samples*3.4+elapsed*.11+band*.62)*width*.10+Math.sin(i/samples*7-elapsed*.07+band*.45)*width*.025;if(mirrored)x=width-x;path.push([x,y]);}
            const glow=context.createLinearGradient(0,0,0,height);glow.addColorStop(0,`rgba(${rgb},0)`);glow.addColorStop(.45,`rgba(${rgb},.035)`);glow.addColorStop(1,`rgba(${rgb},0)`);
            context.fillStyle=glow;context.beginPath();path.forEach(([x,y],i)=>i?context.lineTo(x,y):context.moveTo(x,y));[...path].reverse().forEach(([x,y])=>context.lineTo(x+width*.018,y));context.closePath();context.fill();
            context.strokeStyle=`rgba(${rgb},.055)`;context.lineWidth=.7;context.beginPath();path.forEach(([x,y],i)=>i?context.lineTo(x,y):context.moveTo(x,y));context.stroke();
          }
        }else{
          context.lineWidth=4;context.lineCap='round';
          for(const p of points){
            const turn=Math.sin(elapsed*.22+p.phase)*.14,speed=1+Math.sin(elapsed*.32+p.phase)*.1;
            const cosine=Math.cos(turn),sine=Math.sin(turn);
            p.x+=(p.dx*cosine-p.dy*sine)*step*speed;p.y+=(p.dx*sine+p.dy*cosine)*step*speed;
            if(p.x<0||p.x>width)p.dx*=-1;if(p.y<0||p.y>height)p.dy*=-1;
            const pointerX=pointer.x-p.x,pointerY=pointer.y-p.y;if(pointerX*pointerX+pointerY*pointerY<10000){p.x+=(p.x-pointer.x)*step*.012;p.y+=(p.y-pointer.y)*step*.012;}
            const column=Math.max(0,Math.min(columns-1,Math.floor(p.x/reach))),row=Math.max(0,Math.min(rows-1,Math.floor(p.y/reach))),cell=row*columns+column;
            if(p.cell!==cell){
              if(p.cell>=0){const bucket=buckets[p.cell];bucket.splice(bucket.indexOf(p),1);}
              buckets[cell].push(p);p.cell=cell;pairsDirty=true;
            }
          }
          // Cell membership changes rarely; retain nearby candidates between frames.
          if(pairsDirty){
            pairs.length=0;
            for(const p of points){
              const column=p.cell%columns,row=Math.floor(p.cell/columns);
              for(let y=Math.max(0,row-1);y<=Math.min(rows-1,row+1);y++)for(let x=Math.max(0,column-1);x<=Math.min(columns-1,column+1);x++){
                for(const q of buckets[y*columns+x])if(q.id>p.id)pairs.push(p,q);
              }
            }
            pairsDirty=false;
          }
          context.fillStyle=`rgba(${rgb},.28)`;
          for(const p of points){
            context.beginPath();context.arc(p.x,p.y,5.6,0,Math.PI*2);context.fill();
          }
          for(let i=0;i<pairs.length;i+=2){
            const p=pairs[i],q=pairs[i+1],dx=p.x-q.x,dy=p.y-q.y,distanceSquared=dx*dx+dy*dy;
            if(distanceSquared<reach*reach){const fade=1-Math.sqrt(distanceSquared)/reach;context.strokeStyle=`rgba(${rgb},${fade*fade*(3-2*fade)*.16})`;context.beginPath();context.moveTo(p.x,p.y);context.lineTo(q.x,q.y);context.stroke();}
          }
        }
      }
      if(kind==='curtain')frame=requestAnimationFrame(draw);
    }
    resize();
    let resizeObserver,intersectionObserver;
    if('ResizeObserver' in window){resizeObserver=new ResizeObserver(()=>{resize();update();});resizeObserver.observe(host);}
    if('IntersectionObserver' in window){
      intersectionObserver=new IntersectionObserver(entries=>{
        const entry=entries[0];visible=entry.isIntersecting;
        if(kind==='network'){
          documentTop=entry.boundingClientRect.top+scrollY;documentLeft=entry.boundingClientRect.left;positionPending=true;last=0;
          if(entry.boundingClientRect.width!==width||entry.boundingClientRect.height!==hostHeight)resizePending=true;
        }else if(visible)resize();
        update();
      });intersectionObserver.observe(host);
    }else{visible=true;update();}
    const move=event=>{if(compact||kind!=='network'||event.pointerType==='touch')return;pointer.x=event.clientX-documentLeft;pointer.y=event.clientY-documentTop+scrollY-offset;};
    const leave=()=>{pointer.x=pointer.y=-1000;};
    host.addEventListener('pointermove',move,{passive:true});host.addEventListener('pointerleave',leave);
    const effect={update,resize,position:()=>{if(kind==='network'){positionPending=true;queueNetworks();}else if(visible)position();}};
    effects.push(effect);
    if(kind==='network'){
      Object.assign(effect,{active,draw,measure:()=>{if(resizePending&&active())boxPending=host.getBoundingClientRect();},pause:()=>{last=0;},destroy:()=>{resizeObserver?.disconnect();intersectionObserver?.disconnect();host.removeEventListener('pointermove',move);host.removeEventListener('pointerleave',leave);}});
      networks.push(effect);
    }
  }
  function sync(){root.dataset.motion=reduced.matches?'off':'on';theme?.setAttribute('aria-pressed',String(root.dataset.theme==='light'));effects.forEach(effect=>effect.update());}
  createEffect(document.querySelector('.academic-hero'),document.querySelector('.academic-curtain'),'curtain');
  document.querySelectorAll('[data-neural-section]').forEach(host=>createEffect(host,host.querySelector('.academic-network'),'network'));
  document.addEventListener('visibilitychange',sync);reduced.addEventListener('change',sync);sync();
  addEventListener('scroll',()=>effects.forEach(effect=>effect.position()),{passive:true});
  addEventListener('resize',()=>effects.forEach(effect=>effect.resize()),{passive:true});
  document.addEventListener('toggle',()=>effects.forEach(effect=>{effect.resize();effect.update();}),true);
  addEventListener('pagehide',event=>{
    networkSuspended=true;cancelAnimationFrame(networkFrame);networkFrame=0;networks.forEach(effect=>effect.pause());
    if(!event.persisted){networkDisposed=true;networks.forEach(effect=>effect.destroy());}
  });
  addEventListener('pageshow',event=>{if(event.persisted&&!networkDisposed){networkSuspended=false;networks.forEach(effect=>effect.resize());queueNetworks();}});
  if('IntersectionObserver' in window){const observer=new IntersectionObserver(items=>items.forEach(item=>{if(item.isIntersecting){item.target.classList.add('reveal-arrived');observer.unobserve(item.target);}}),{threshold:.12});document.querySelectorAll('.academic .reveal').forEach(el=>observer.observe(el));}
})();

(() => {
  if(!document.documentElement.hasAttribute('data-academic-page')||!('HTMLDialogElement' in window))return;
  const dialog=document.createElement('dialog');dialog.className='academic image-lightbox';
  const heading=document.createElement('h2');heading.id='image-viewer-title';heading.textContent=document.documentElement.lang==='ar'?'عرض الصورة المعتمدة':'Reviewed image';
  dialog.setAttribute('aria-labelledby',heading.id);
  const close=document.createElement('button');close.type='button';close.textContent=document.documentElement.lang==='ar'?'إغلاق':'Close';
  const zoom=document.createElement('button');zoom.type='button';zoom.textContent=document.documentElement.lang==='ar'?'تكبير / ملاءمة':'Zoom / Fit';zoom.setAttribute('aria-pressed','false');
  const toolbar=document.createElement('div');toolbar.className='lightbox-tools';toolbar.append(heading,zoom,close);
  const viewport=document.createElement('div');viewport.className='lightbox-viewport';const image=document.createElement('img');viewport.append(image);dialog.append(toolbar,viewport);document.body.append(dialog);
  let trigger;
  close.onclick=()=>dialog.close();zoom.onclick=()=>{const active=dialog.classList.toggle('is-zoomed');zoom.setAttribute('aria-pressed',String(active));};
  document.querySelectorAll('[data-image-lightbox]').forEach(link=>link.addEventListener('click',event=>{
    if(event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return;
    const url=new URL(link.href,location.href);if(url.origin!==location.origin)return;
    event.preventDefault();trigger=link;image.alt=link.querySelector('img')?.alt||heading.textContent;image.src=url.href;dialog.classList.remove('is-zoomed');zoom.setAttribute('aria-pressed','false');dialog.showModal();close.focus();
  }));
  dialog.addEventListener('close',()=>{image.removeAttribute('src');trigger?.focus();});
  dialog.addEventListener('keydown',event=>{if(event.key!=='Tab')return;if(event.shiftKey&&document.activeElement===zoom){event.preventDefault();close.focus();}else if(!event.shiftKey&&document.activeElement===close){event.preventDefault();zoom.focus();}});
})();

(() => {
  if(!document.documentElement.hasAttribute('data-academic-page')||!('HTMLDialogElement' in window))return;
  const rtl=document.documentElement.lang==='ar';
  const dialog=document.createElement('dialog');dialog.className='academic image-lightbox pdf-lightbox';dialog.dir=document.documentElement.dir;dialog.lang=document.documentElement.lang;
  const heading=document.createElement('h2');heading.id='pdf-viewer-title';dialog.setAttribute('aria-labelledby',heading.id);
  const download=document.createElement('a');download.className='button';download.download='';download.textContent=rtl?'تنزيل PDF':'Download PDF';
  const open=document.createElement('a');open.target='_blank';open.rel='noopener';open.textContent=rtl?'فتح في نافذة جديدة ↗':'Open in new tab ↗';
  const close=document.createElement('button');close.type='button';close.textContent=rtl?'إغلاق':'Close';
  const toolbar=document.createElement('div');toolbar.className='lightbox-tools';toolbar.append(heading,download,close);
  const frame=document.createElement('iframe');frame.referrerPolicy='no-referrer';
  const status=document.createElement('p');status.setAttribute('role','status');
  const fallback=document.createElement('p');fallback.className='pdf-fallback';fallback.append(open);
  dialog.append(toolbar,status,frame,fallback);document.body.append(dialog);
  let trigger,request,objectURL;
  function release(){request?.abort();frame.removeAttribute('src');if(objectURL)URL.revokeObjectURL(objectURL);objectURL=null;open.removeAttribute('href');}
  close.onclick=()=>dialog.close();
  document.addEventListener('click',async event=>{
    const link=event.target.closest('[data-pdf-preview]');
    if(!link||event.defaultPrevented||event.button!==0||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return;
    const url=new URL(link.href,location.href);if(url.origin!==location.origin)return;
    event.preventDefault();trigger=link;
    heading.textContent=link.dataset.pdfTitle||(rtl?'الوثيقة المعتمدة':'Reviewed document');frame.title=heading.textContent;
    release();request=new AbortController();const current=request;
    status.hidden=false;status.textContent=rtl?'جارٍ تحميل الوثيقة…':'Loading document…';fallback.hidden=true;
    const viewURL=url.href;url.searchParams.delete('view');download.href=url.href;
    dialog.showModal();close.focus();
    try{
      // Keep the protected endpoint's sandbox headers. Only an authorized PDF
      // becomes a short-lived browser URL; nothing enters public storage/cache.
      const response=await fetch(viewURL,{credentials:'same-origin',cache:'no-store',signal:current.signal});
      if(!response.ok||response.headers.get('Content-Type')?.split(';')[0]!=='application/pdf')throw new Error('PDF unavailable');
      const blob=await response.blob();if(current.signal.aborted)return;
      objectURL=URL.createObjectURL(blob);frame.src=objectURL;open.href=objectURL;fallback.hidden=false;status.hidden=true;
    }catch(error){if(error.name!=='AbortError'){status.textContent=rtl?'تعذّرت المعاينة. أغلق النافذة وأعد المحاولة، أو استخدم زر التنزيل.':'Preview unavailable. Close and retry, or use Download PDF.';}}
  });
  dialog.addEventListener('close',()=>{release();trigger?.focus();});
  addEventListener('pagehide',release);
  dialog.addEventListener('keydown',event=>{
    if(event.key!=='Tab')return;
    const last=fallback.hidden?close:open;
    if(event.shiftKey&&document.activeElement===download){event.preventDefault();last.focus();}
    else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();download.focus();}
  });
})();
