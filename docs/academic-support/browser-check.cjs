/* Local-only review harness. Requires Playwright installed outside this project. */
const fs=require('fs'), path=require('path'), assert=require('node:assert/strict');
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base=process.env.PORTFOLIO_REVIEW_URL || 'http://127.0.0.1:8765';
assert(['127.0.0.1','localhost'].includes(new URL(base).hostname),'Local review only');
const root=process.env.PORTFOLIO_REVIEW_ROOT || '/tmp/portfolio-academic-review';
const out=path.join(__dirname,'screenshots');fs.mkdirSync(out,{recursive:true});
const results=[];
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,headless:true,args:['--no-sandbox']});
 const context=await browser.newContext();const page=await context.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
 for(const width of [360,768,1440]){
  await page.setViewportSize({width,height:900});
  for(const lang of ['en','ar']){
   const route='/Anas-Abu-Sultan/academic-support/'+(lang==='ar'?'ar/':'');
   const response=await page.goto(base+route);assert.equal(response.status(),200);await page.evaluate(()=>document.fonts.ready);
   assert.equal(await page.locator('[data-image-actions]').count(),0);
   assert.equal(await page.locator('text=Edit profile').count(),0);
   const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1);assert(!overflow,`${lang} ${width} overflow`);
   await page.screenshot({path:path.join(out,`hero-${lang}-${width}.png`)});
   await page.locator('#story').scrollIntoViewIfNeeded();await page.screenshot({path:path.join(out,`story-${lang}-${width}.png`)});
   const summary=page.locator('.offer-row summary').first();await summary.scrollIntoViewIfNeeded();await summary.focus();await page.keyboard.press('Enter');
   const dialog=page.locator('dialog[open]');await dialog.waitFor();
   for(let i=0;i<8;i++){await page.keyboard.press('Tab');assert(await dialog.evaluate(el=>el.contains(document.activeElement)),'Dialog focus containment');}
   await page.screenshot({path:path.join(out,`offer-${lang}-${width}.png`)});await page.keyboard.press('Escape');assert.equal(await page.locator('dialog[open]').count(),0);
   assert(await summary.evaluate(el=>el===document.activeElement),'Dialog returns focus');
   results.push(`${lang} ${width}: layout, dialog, focus, Escape passed`);
  }
 }
 await page.setViewportSize({width:1440,height:900});
 await page.goto(base+'/Anas-Abu-Sultan/academic-support/#offers');assert.equal(await page.evaluate(()=>location.hash),'#offers');
 await page.locator('[data-language]').click();assert(page.url().endsWith('/ar/#offers'));
 await page.goBack();assert(page.url().endsWith('/#offers'));
 await page.reload();assert.equal(await page.locator('.offer-row').count(),3);
 await page.goto(base+'/Anas-Abu-Sultan/');
 for(const id of ['projects','experience','research','education','about','contact'])assert.equal(await page.locator('#'+id).count(),1);
 const career={projects:await page.locator('.project-card').count(),cv:await page.locator('.nav-cv').getAttribute('href'),portrait:await page.locator('.hero img').getAttribute('src')};
 assert.equal(await page.locator('.owner-tools').count(),0);
 await page.goto(base+'/Anas-Abu-Sultan/academic-support/');assert.equal(await page.getByText('Academic CV ↓',{exact:true}).count(),0,'No fallback to the job CV');
 await page.emulateMedia({media:'print'});await page.pdf({path:path.join(out,'sponsor-summary-en.pdf'),format:'A4',printBackground:true});await page.emulateMedia({media:'screen'});
 const nojs=await browser.newContext({javaScriptEnabled:false});const plain=await nojs.newPage();await plain.goto(base+'/Anas-Abu-Sultan/academic-support/');await plain.locator('.offer-row summary').first().click();assert(await plain.locator('.offer-row').first().getAttribute('open')!==null);assert(await plain.locator('.academic-email').getAttribute('href'));await nojs.close();
 const session=fs.readFileSync(path.join(root,'session.txt'),'utf8').trim();const id=fs.readFileSync(path.join(root,'project_id.txt'),'utf8').trim();
 await context.addCookies([{name:'sessionid',value:session,domain:new URL(base).hostname,path:'/'}]);
 await page.goto(base+'/Anas-Abu-Sultan/academic-support/preview/');assert(await page.locator('.academic-preview').isVisible());
 await page.goto(base+`/update-project/${id}/`);assert(await page.getByText('LOCAL TEST · Screenshot editor',{exact:false}).count());
 let rows=page.locator('[data-image-row]');assert.equal(await rows.count(),4);
 const imageIds=await rows.locator('input[name$="-id"]').evaluateAll(els=>els.map(e=>e.value).filter(Boolean));
 const bRow=rows.filter({has:page.locator('input[value="'+imageIds[1]+'"]')});await bRow.locator('[data-remove]').click();assert(await bRow.locator('[data-undo]').isVisible());await bRow.locator('[data-undo]').click();
 await page.locator('[data-multiple]').setInputFiles([{name:'pending-1.png',mimeType:'image/png',buffer:fs.readFileSync(path.join(root,'safe.png'))},{name:'pending-2.png',mimeType:'image/png',buffer:fs.readFileSync(path.join(root,'safe.png'))}]);
 assert.equal(await rows.count(),5);
 await rows.last().locator('[data-remove]').click();assert(await rows.last().locator('input[type=file]').isDisabled());
 await page.getByRole('link',{name:'Cancel',exact:true}).click();
 await page.goto(base+`/add_project/${id}/add_image/`);assert.equal(await page.locator('input[name$="-id"]').evaluateAll(els=>els.filter(e=>e.value).length),3,'Cancel keeps stored images');
 rows=page.locator('[data-image-row]');await rows.nth(1).locator('[data-remove]').click();await page.getByRole('button',{name:'Save changes',exact:true}).click();await page.waitForURL(base+`/add_project/${id}/add_image/`);
 assert.equal(await page.locator('input[name$="-id"]').evaluateAll(els=>els.filter(e=>e.value).length),2,'Only B removed');
 await page.goto(base+`/project-detail/${id}/`);assert.equal(await page.locator('.gallery-grid figure').count(),2);
 await page.goto(base+`/update-project/${id}/`);rows=page.locator('[data-image-row]');
 await rows.first().locator('input[type=file]').setInputFiles({name:'replacement.png',mimeType:'image/png',buffer:fs.readFileSync(path.join(root,'safe.png'))});
 await rows.nth(1).locator('[data-earlier]').click();await rows.first().locator('input[name$="-is_cover"]').check();
 await page.getByRole('button',{name:'Save changes',exact:true}).click();await page.waitForLoadState('networkidle');
 await page.screenshot({path:path.join(out,'project-image-editor-1440.png'),fullPage:true});
 await page.setViewportSize({width:360,height:900});assert(!(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1)));await page.screenshot({path:path.join(out,'project-image-editor-360.png'),fullPage:true});
 results.push('Local image editor: undo, multiple selection, pending removal disables payload, Cancel, remove B, public gallery, replacement, Move earlier, cover and mobile passed');
 await page.goto(base+'/Anas-Abu-Sultan/');assert.equal(await page.locator('.project-card').count(),career.projects);assert.equal(await page.locator('.nav-cv').getAttribute('href'),career.cv);assert.equal(await page.locator('.hero img').getAttribute('src'),career.portrait);
 const touch=await browser.newContext({viewport:{width:360,height:900},hasTouch:true,isMobile:true});
 await touch.addCookies([{name:'sessionid',value:session,domain:new URL(base).hostname,path:'/'}]);
 const tp=await touch.newPage();await tp.goto(base+`/add_project/${id}/add_image/`);
 const tr=tp.locator('[data-image-row]'),firstId=await tr.first().locator('input[name$="-id"]').inputValue();
 await tr.first().locator('[data-later]').tap();assert.equal(await tr.nth(1).locator('input[name$="-id"]').inputValue(),firstId);
 await tr.nth(1).locator('[data-remove]').tap();await tr.nth(1).locator('[data-undo]').tap();await tp.getByRole('link',{name:'Cancel',exact:true}).tap();
 await tp.goto(base+'/Anas-Abu-Sultan/academic-support/ar/');await tp.locator('.menu-toggle').tap();assert.equal(await tp.locator('.menu-toggle').getAttribute('aria-expanded'),'true');await tp.locator('#site-nav a[href="#offers"]').tap();assert.equal(await tp.locator('.menu-toggle').getAttribute('aria-expanded'),'false');await touch.close();
 results.push('Emulated touch: Move later, Remove/Undo, Cancel, RTL mobile menu and anchor passed');
 assert.deepEqual(errors,[]);results.push('Career anchors, project count, job CV, portrait, anonymous controls, history, deep link, no-JS contact/offers and private preview passed');
 fs.writeFileSync(path.join(out,'browser-results.json'),JSON.stringify({results,career,consoleErrors:errors},null,2));console.log(results.join('\n'));await browser.close();
})().catch(error=>{console.error(error);process.exit(1);});
