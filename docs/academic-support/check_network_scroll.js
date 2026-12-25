// Read-only local browser regression for the academic neural background.
// Uses an existing Playwright installation; adds no application dependency.
// PORTFOLIO_REVIEW_URL and CHROMIUM_PATH can select the local server/browser.
const {chromium}=require('playwright');
const fs=require('node:fs');
const assert=require('node:assert/strict');
const path=require('node:path'),os=require('node:os');
const output=process.argv[2]||path.join(os.tmpdir(),'academic-network-scroll');
const url=process.env.PORTFOLIO_REVIEW_URL||'http://127.0.0.1:8000/Anas-Abu-Sultan/academic-support/';
fs.mkdirSync(output,{recursive:true});

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox']});
  const results=[],failures=[];
  try{
    for(const width of [1440,375]){
      const context=await browser.newContext({viewport:{width,height:900},isMobile:width===375,hasTouch:width===375});
      await context.addInitScript(()=>{
        Object.defineProperty(navigator,'hardwareConcurrency',{get:()=>8});
        Object.defineProperty(navigator,'deviceMemory',{get:()=>8});
        window.networkQA={allocations:0,rectReads:0,randomCalls:0,hypotCalls:0,frames:[],pending:new Map(),kinds:new WeakMap(),maxPending:0,hidden:false};
        let callback=null,currentFrame=null;
        const qa=networkQA,raf=window.requestAnimationFrame,cancel=window.cancelAnimationFrame;
        window.requestAnimationFrame=fn=>{
          const id=raf.call(window,time=>{
            qa.pending.delete(id);callback=fn;currentFrame=null;const start=performance.now();
            try{fn(time);}finally{if(currentFrame)currentFrame.cost=performance.now()-start;callback=null;currentFrame=null;}
          });
          qa.pending.set(id,fn);
          qa.maxPending=Math.max(qa.maxPending,[...qa.pending.values()].filter(item=>qa.kinds.get(item)==='network').length);
          return id;
        };
        window.cancelAnimationFrame=id=>{qa.pending.delete(id);return cancel.call(window,id);};
        for(const property of ['width','height']){
          const descriptor=Object.getOwnPropertyDescriptor(HTMLCanvasElement.prototype,property);
          Object.defineProperty(HTMLCanvasElement.prototype,property,{...descriptor,set(value){if(this.classList.contains('academic-network'))qa.allocations++;descriptor.set.call(this,value);}});
        }
        const rect=Element.prototype.getBoundingClientRect;
        Element.prototype.getBoundingClientRect=function(...args){if(this.matches('.academic-neural,.academic-network'))qa.rectReads++;return rect.apply(this,args);};
        const random=Math.random,hypot=Math.hypot;
        Math.random=()=>{qa.randomCalls++;return random();};
        Math.hypot=(...args)=>{if(currentFrame)qa.hypotCalls++;return hypot(...args);};
        const proto=CanvasRenderingContext2D.prototype,clear=proto.clearRect,arc=proto.arc,moveTo=proto.moveTo,lineTo=proto.lineTo,stroke=proto.stroke;
        proto.clearRect=function(...args){
          if(this.canvas.classList.contains('academic-network')){
            if(callback)qa.kinds.set(callback,'network');
            currentFrame=this.qaFrame={host:this.canvas.parentElement.id||'experience',time:performance.now(),cost:0,points:[],lines:[],hidden:document.hidden};qa.frames.push(currentFrame);
          }else if(callback&&this.canvas.classList.contains('academic-curtain'))qa.kinds.set(callback,'curtain');
          return clear.apply(this,args);
        };
        proto.arc=function(x,y,r,...args){if(this.canvas.classList.contains('academic-network')&&this.qaFrame)this.qaFrame.points.push({x,y,r});return arc.call(this,x,y,r,...args);};
        proto.moveTo=function(x,y){if(this.canvas.classList.contains('academic-network'))this.qaOrigin={x,y};return moveTo.call(this,x,y);};
        proto.lineTo=function(x,y){if(this.canvas.classList.contains('academic-network'))this.qaEnd={x,y};return lineTo.call(this,x,y);};
        proto.stroke=function(...args){if(this.canvas.classList.contains('academic-network')&&this.qaFrame)this.qaFrame.lines.push({from:this.qaOrigin,to:this.qaEnd,width:this.lineWidth,style:this.strokeStyle});return stroke.apply(this,args);};
      });
      const page=await context.newPage(),errors=[];
      page.on('pageerror',error=>errors.push(error.message));
      const cdp=await context.newCDPSession(page);
      if(width===375)await cdp.send('Emulation.setCPUThrottlingRate',{rate:4});
      const response=await page.goto(url);assert.equal(response.status(),200);
      await page.evaluate(()=>document.fonts.ready);
      await page.locator('#story').scrollIntoViewIfNeeded();await page.waitForTimeout(400);
      const initial=await page.evaluate(()=>({allocations:networkQA.allocations,randomCalls:networkQA.randomCalls}));
      for(let pass=0;pass<3;pass++){
        await page.locator('#contact').scrollIntoViewIfNeeded();await page.waitForTimeout(100);
        await page.locator('#story').scrollIntoViewIfNeeded();await page.waitForTimeout(120);
      }
      const reentry=await page.evaluate(previous=>({allocations:networkQA.allocations-previous.allocations,randomCalls:networkQA.randomCalls-previous.randomCalls}),initial);
      const beforeResize=await page.evaluate(()=>networkQA.allocations);
      for(const height of [890,900,885,900]){await page.setViewportSize({width,height});await page.waitForTimeout(80);}
      const viewportResizeAllocations=await page.evaluate(previous=>networkQA.allocations-previous,beforeResize);
      await page.evaluate(()=>{networkQA.frames=[];networkQA.hypotCalls=0;networkQA.rectReads=0;networkQA.maxPending=0;});
      const scroll=await page.evaluate(async()=>{
        const gaps=[],start=performance.now();let previous=start;
        for(let pass=0;pass<3;pass++){
          const end=document.documentElement.scrollHeight-innerHeight,step=innerHeight*.8;
          for(const direction of [1,-1])for(let position=direction===1?0:end;direction===1?position<=end:position>=0;position+=step*direction){
            scrollTo({top:position,behavior:'instant'});
            await new Promise(requestAnimationFrame);await new Promise(requestAnimationFrame);
            const now=performance.now();gaps.push(now-previous);previous=now;
          }
        }
        gaps.sort((a,b)=>a-b);return {durationMs:performance.now()-start,p95ScrollStepMs:gaps[Math.floor(gaps.length*.95)],maxScrollStepMs:gaps.at(-1),steps:gaps.length};
      });
      await page.locator('#story').scrollIntoViewIfNeeded();await page.waitForTimeout(250);
      await page.screenshot({path:`${output}/story-${width}.png`});
      const stats=await page.evaluate(()=>{
        const frames=networkQA.frames.filter(frame=>frame.points.length),costs=frames.map(frame=>frame.cost).sort((a,b)=>a-b);
        const latest=frames.filter(frame=>frame.host==='story').at(-1),reach=innerWidth<700?210:270;
        let expectedLinks=0;
        for(let i=0;i<latest.points.length;i++)for(let j=i+1;j<latest.points.length;j++){
          const p=latest.points[i],q=latest.points[j];if((p.x-q.x)**2+(p.y-q.y)**2<reach**2)expectedLinks++;
        }
        // Independently compare every rendered edge with a brute-force reference.
        for(const frame of frames){
          const indices=new Map(frame.points.map((point,index)=>[`${point.x},${point.y}`,index]));
          const expected=new Set(),actual=new Set();
          for(let i=0;i<frame.points.length;i++)for(let j=i+1;j<frame.points.length;j++){
            const p=frame.points[i],q=frame.points[j];if((p.x-q.x)**2+(p.y-q.y)**2<reach**2)expected.add(`${i}:${j}`);
          }
          for(const line of frame.lines){
            const i=indices.get(`${line.from.x},${line.from.y}`),j=indices.get(`${line.to.x},${line.to.y}`);
            actual.add(`${Math.min(i,j)}:${Math.max(i,j)}`);
          }
          if(actual.size!==frame.lines.length||actual.size!==expected.size||[...actual].some(edge=>!expected.has(edge)))throw new Error('A nearby edge was lost, duplicated or added');
        }
        return {frames:frames.length,p95DrawMs:costs[Math.floor(costs.length*.95)]||0,rectReads:networkQA.rectReads,hypotPerFrame:networkQA.hypotCalls/frames.length,maxPending:networkQA.maxPending,radii:[...new Set(latest.points.map(point=>point.r))],lineWidths:[...new Set(latest.lines.map(line=>line.width))],expectedLinks,actualLinks:latest.lines.length,overflow:document.documentElement.scrollWidth>innerWidth};
      });
      const beforePause=await page.evaluate(()=>networkQA.frames.filter(frame=>frame.host==='story'&&frame.points.length).at(-1).points);
      await page.locator('#contact').scrollIntoViewIfNeeded();await page.waitForTimeout(200);
      const paused=await page.evaluate(()=>networkQA.frames.length);await page.waitForTimeout(200);assert.equal(await page.evaluate(()=>networkQA.frames.length),paused,'Offscreen network must pause');
      const resumeStart=await page.evaluate(()=>networkQA.frames.length);
      await page.locator('#story').scrollIntoViewIfNeeded();await page.waitForTimeout(150);
      const resumed=await page.evaluate(start=>networkQA.frames.slice(start).find(frame=>frame.host==='story'&&frame.points.length)?.points,resumeStart);
      assert(resumed&&resumed.every((point,index)=>Math.hypot(point.x-beforePause[index].x,point.y-beforePause[index].y)<10),'Resume must retain node positions');
      await page.evaluate(()=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'));});
      const hidden=await page.evaluate(()=>networkQA.frames.length);await page.waitForTimeout(150);assert.equal(await page.evaluate(()=>networkQA.frames.length),hidden,'Hidden tab must pause');
      await page.evaluate(()=>{delete document.hidden;document.dispatchEvent(new Event('visibilitychange'));});await page.waitForTimeout(150);assert(await page.evaluate(previous=>networkQA.frames.length>previous,hidden),'Visible tab must resume');
      await page.evaluate(()=>dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true})));
      const cached=await page.evaluate(()=>networkQA.frames.length);await page.waitForTimeout(150);assert.equal(await page.evaluate(()=>networkQA.frames.length),cached,'Cached page must pause');
      await page.evaluate(()=>dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true})));await page.waitForTimeout(150);assert(await page.evaluate(previous=>networkQA.frames.length>previous,cached),'Cached page must resume');
      await page.locator('[data-theme-toggle]').click();assert.equal(await page.locator('html').getAttribute('data-theme'),'light');
      await page.screenshot({path:`${output}/story-light-${width}.png`});
      await page.emulateMedia({reducedMotion:'reduce'});await page.waitForTimeout(100);const reduced=await page.evaluate(()=>networkQA.frames.length);await page.waitForTimeout(100);assert.equal(await page.evaluate(()=>networkQA.frames.length),reduced);
      assert.deepEqual(stats.radii,[5.6]);assert.deepEqual(stats.lineWidths,[4]);assert.equal(stats.actualLinks,stats.expectedLinks);assert(!stats.overflow);assert.deepEqual(errors,[]);
      assert(stats.maxPending<=1,'Only one neural animation callback may be queued');
      await page.evaluate(()=>dispatchEvent(new PageTransitionEvent('pagehide',{persisted:false})));
      const destroyed=await page.evaluate(()=>networkQA.frames.length);await page.emulateMedia({reducedMotion:'no-preference'});await page.waitForTimeout(100);assert.equal(await page.evaluate(()=>networkQA.frames.length),destroyed,'Disposed animation must stay stopped');
      const result={width,reentry,viewportResizeAllocations,...scroll,...stats};results.push(result);console.log(JSON.stringify(result));
      if(reentry.allocations||reentry.randomCalls)failures.push(`${width}px: section re-entry resets canvas/nodes (${JSON.stringify(reentry)})`);
      if(viewportResizeAllocations)failures.push(`${width}px: small viewport height changes reallocate canvas ${viewportResizeAllocations} times`);
      if(stats.hypotPerFrame>200)failures.push(`${width}px: all-pairs distance calculations (${stats.hypotPerFrame.toFixed(1)}/frame)`);
      await context.close();
    }
    fs.writeFileSync(`${output}/results.json`,JSON.stringify(results,null,2));
    assert.deepEqual(failures,[]);
    console.log('PASS: repeated full-page scrolling, retained canvases/nodes, bounded calculations, offscreen/tab/reduced-motion pauses.');
  }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
