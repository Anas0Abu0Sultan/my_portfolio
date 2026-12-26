(() => {
  const root=document.documentElement,body=document.body;
  if(!body.classList.contains('academic-admin'))return;
  const status=document.querySelector('[data-admin-status]');let noticeTimer;
  const notify=message=>{status.textContent=message;clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>{status.textContent='';},7000);};
  const navigation=document.querySelector('#admin-navigation'),mobile=matchMedia('(max-width:760px)');
  const stored=(key,fallback)=>{try{return localStorage.getItem(key)||fallback;}catch{return fallback;}};
  const saveSetting=(key,value)=>{try{localStorage.setItem(key,value);}catch{}};
  root.dataset.adminTheme=stored('academic-admin-theme','light');
  const theme=document.querySelector('[data-admin-theme-toggle]');theme.hidden=false;
  theme.setAttribute('aria-pressed',String(root.dataset.adminTheme==='dark'));
  theme.onclick=()=>{root.dataset.adminTheme=root.dataset.adminTheme==='dark'?'light':'dark';saveSetting('academic-admin-theme',root.dataset.adminTheme);theme.setAttribute('aria-pressed',String(root.dataset.adminTheme==='dark'));};
  const layoutNavigation=()=>{navigation.open=!mobile.matches&&stored('academic-admin-sidebar','open')!=='closed';};
  layoutNavigation();mobile.addEventListener('change',layoutNavigation);
  navigation.addEventListener('toggle',()=>{if(!mobile.matches)saveSetting('academic-admin-sidebar',navigation.open?'open':'closed');});
  document.addEventListener('keydown',event=>{if(event.key==='Escape'&&mobile.matches&&navigation.open){navigation.open=false;navigation.querySelector('summary').focus();}});
  document.addEventListener('click',event=>{if(mobile.matches&&navigation.open&&!navigation.contains(event.target))navigation.open=false;});
  let dirty=!!document.querySelector('[data-editor-form] .errorlist,[data-editor-form] [data-error-summary]');
  const saveState=document.querySelector('[data-save-state]');
  const markDirty=()=>{dirty=true;if(saveState)saveState.textContent='Unsaved changes';};
  if(dirty)markDirty();
  document.addEventListener('input',event=>{if(event.target.form?.matches('[data-editor-form]'))markDirty();});
  document.addEventListener('change',event=>{if(event.target.form?.matches('[data-editor-form]'))markDirty();});
  addEventListener('beforeunload',event=>{if(dirty){event.preventDefault();event.returnValue='';}});
  document.querySelectorAll('[data-language-editor]').forEach((editor,index)=>{
    const tabs=[...editor.querySelectorAll('[data-language-tab]')],panels=[...editor.querySelectorAll('[data-language-panel]')];
    editor.querySelector('[role=tablist]').hidden=false;
    const choose=language=>{tabs.forEach(tab=>{const selected=tab.dataset.languageTab===language;tab.setAttribute('aria-selected',String(selected));tab.tabIndex=selected?0:-1;});panels.forEach(panel=>{panel.hidden=panel.dataset.languagePanel!==language;});};
    tabs.forEach(tab=>{const language=tab.dataset.languageTab;tab.id=`translation-${index}-${language}`;tab.setAttribute('aria-controls',`translation-panel-${index}-${language}`);tab.onclick=()=>choose(language);tab.onkeydown=event=>{if(['ArrowRight','ArrowLeft','Home','End'].includes(event.key)){event.preventDefault();const next=event.key==='Home'?tabs[0]:event.key==='End'?tabs.at(-1):tabs.find(item=>item!==tab);choose(next.dataset.languageTab);next.focus();}};});
    panels.forEach(panel=>{panel.id=`translation-panel-${index}-${panel.dataset.languagePanel}`;panel.setAttribute('role','tabpanel');panel.setAttribute('aria-labelledby',`translation-${index}-${panel.dataset.languagePanel}`);});
    choose(panels.find(panel=>panel.querySelector('.has-error'))?.dataset.languagePanel||'en');
  });
  const counters=container=>container.querySelectorAll('[data-counter-for]').forEach(counter=>{const input=document.getElementById(counter.dataset.counterFor);if(!input||input.dataset.counterBound)return;input.dataset.counterBound='yes';counter.dir='ltr';const update=()=>{counter.textContent=`${input.value.length}${input.maxLength>0?' / '+input.maxLength:''} characters`;};input.addEventListener('input',update);update();});
  counters(document);
  document.addEventListener('click',async event=>{const button=event.target.closest('[data-copy-value]');if(!button)return;try{await navigator.clipboard.writeText(button.dataset.copyValue);notify('Link copied.');}catch{notify('Copy the URL from the read-only field in Settings & Publishing.');}});
  const kindPicker=document.querySelector('[data-editor-form] select[name=kind]');
  if(kindPicker){const category=document.querySelector('[name=document_category]')?.closest('.admin-field');const update=()=>{if(category)category.hidden=kindPicker.value!=='document';};kindPicker.addEventListener('change',update);update();}
  const blobUrls=new Set();
  const revoke=row=>{if(row.dataset.blob){URL.revokeObjectURL(row.dataset.blob);blobUrls.delete(row.dataset.blob);delete row.dataset.blob;}};
  document.querySelectorAll('[data-gallery-editor]').forEach(editor=>{
    const list=editor.querySelector('[data-gallery-list]'),total=editor.querySelector('[name$="-TOTAL_FORMS"]'),bulk=editor.querySelector('[data-review-all]');
    const rows=()=>[...list.querySelectorAll('[data-gallery-row]')];
    const input=(row,name)=>row.querySelector(`[name$="-${name}"]`);
    const removed=row=>input(row,'DELETE').checked;
    const blank=row=>!input(row,'id').value&&!input(row,'asset').value&&!input(row,'replacement')?.files.length&&!['caption_en','caption_ar','alt_en','alt_ar'].some(name=>input(row,name).value);
    const update=()=>{
      const active=rows().filter(row=>!blank(row)&&!removed(row));
      active.forEach((row,index)=>{input(row,'position').value=index;input(row,'cover').checked=index===0;});
      const count=rows().filter(removed).length;editor.querySelector('[data-gallery-pending]').textContent=`${count} image${count===1?'':'s'} marked for removal · ${active.length} images in the draft gallery`;
    };
    function bind(row){
      row.querySelectorAll('img').forEach(image=>{image.draggable=false;});
      row.querySelector('.admin-image-delete').hidden=true;
      const file=input(row,'replacement'),preview=row.querySelector('[data-image-preview]');
      const replace=row.querySelector('[data-image-replace]');if(replace&&file){replace.hidden=false;replace.onclick=()=>file.click();}
      row.querySelectorAll('[data-image-remove],[data-image-earlier],[data-image-later]').forEach(button=>{button.hidden=false;});
      const showRemoval=()=>{const value=removed(row);row.classList.toggle('is-pending-removal',value);row.querySelector('[data-image-undo]').hidden=!value;if(file)file.disabled=value;};
      row.querySelector('[data-image-remove]').onclick=()=>{input(row,'DELETE').checked=true;showRemoval();update();markDirty();};
      row.querySelector('[data-image-undo]').onclick=()=>{input(row,'DELETE').checked=false;showRemoval();update();markDirty();};
      row.querySelector('[data-image-earlier]').onclick=()=>{if(row.previousElementSibling)list.insertBefore(row,row.previousElementSibling);update();markDirty();};
      row.querySelector('[data-image-later]').onclick=()=>{if(row.nextElementSibling)list.insertBefore(row.nextElementSibling,row);update();markDirty();};
      input(row,'cover').onchange=event=>{if(event.target.checked){list.insertBefore(row,list.firstElementChild);update();markDirty();}};
      input(row,'asset').addEventListener('change',()=>{
        const option=input(row,'asset').selectedOptions[0];revoke(row);if(file)file.value='';
        if(option?.dataset.preview){preview.href=option.dataset.preview;preview.querySelector('img').src=option.dataset.preview+'?variant=thumbnail';preview.hidden=false;for(const language of ['en','ar'])input(row,'alt_'+language).value=option.dataset[language==='en'?'altEn':'altAr']||'';}else preview.hidden=true;
        update();
      });
      if(file)file.addEventListener('change',()=>{
        if(!file.files[0])return;
        const selected=file.files[0];revoke(row);const url=URL.createObjectURL(selected);row.dataset.blob=url;blobUrls.add(url);preview.href=url;preview.querySelector('img').src=url;preview.querySelector('img').alt='Pending public image preview';preview.hidden=false;
        row.dataset.uploadError=selected.size>2*1024*1024?'Maximum size is 2 MB per image. Choose a smaller file.':'';row.querySelector('[data-file-error]').textContent=row.dataset.uploadError;
        input(row,'reviewed').checked=false;if(bulk)bulk.checked=false;
        row.querySelector('[data-image-remove]').setAttribute('aria-label',`Remove ${selected.name} from this chapter`);row.querySelector('.admin-image-metadata').open=true;update();
      });
      row.ondragstart=event=>{if(event.target.closest('input,textarea,select,button,a,summary')){event.preventDefault();return;}editor.dragged=row;row.classList.add('is-dragging');event.dataTransfer.effectAllowed='move';};
      row.ondragend=()=>{row.classList.remove('is-dragging');editor.dragged=null;};
      row.ondragover=event=>{if(editor.dragged)event.preventDefault();};
      row.ondrop=event=>{if(editor.dragged&&editor.dragged!==row){event.preventDefault();event.stopPropagation();list.insertBefore(editor.dragged,row);update();markDirty();}};
      showRemoval();counters(row);
    }
    rows().forEach(bind);update();
    function add(files){
      for(const file of files){
        if(rows().some(row=>{const other=input(row,'replacement')?.files[0];return other&&!removed(row)&&other.name===file.name&&other.size===file.size&&other.lastModified===file.lastModified;})){notify(`${file.name} is already selected.`);continue;}
        if(rows().filter(row=>!blank(row)&&!removed(row)).length>=20){notify('Maximum 20 images per gallery.');break;}
        let row=rows().find(row=>blank(row)&&!removed(row));
        if(!row){if(Number(total.value)>=60){notify('Save this gallery before adding more rows.');break;}const holder=document.createElement('div');holder.innerHTML=editor.querySelector('[data-gallery-empty]').innerHTML.replaceAll('__prefix__',total.value);row=holder.firstElementChild;list.append(row);total.value=String(Number(total.value)+1);bind(row);}
        try{const transfer=new DataTransfer();transfer.items.add(file);const picker=input(row,'replacement');picker.files=transfer.files;picker.dispatchEvent(new Event('change',{bubbles:true}));markDirty();}catch{notify('Use the individual image file pickers in this browser.');break;}
      }
      update();
    }
    const multiple=editor.querySelector('[data-gallery-multiple]');if(multiple)multiple.onchange=event=>{add([...event.target.files]);event.target.value='';};
    const zone=editor.querySelector('[data-upload-zone]');if(zone){zone.ondragover=event=>{event.preventDefault();zone.classList.add('is-over');};zone.ondragleave=()=>zone.classList.remove('is-over');zone.ondrop=event=>{event.preventDefault();zone.classList.remove('is-over');add([...event.dataTransfer.files]);};}
    if(bulk)bulk.onchange=()=>{rows().filter(row=>input(row,'replacement')?.files.length&&!removed(row)).forEach(row=>{input(row,'reviewed').checked=bulk.checked;});markDirty();};
  });
  document.querySelectorAll('[data-entry-list]').forEach(list=>{
    let dragged=null,busy=false;
    list.querySelectorAll('[data-entry-id]').forEach(row=>{
      row.querySelectorAll('img').forEach(image=>{image.draggable=false;});
      row.ondragstart=event=>{if(busy||event.target.closest('input,button,select,a')){event.preventDefault();return;}dragged=row;row.classList.add('is-dragging');event.dataTransfer.effectAllowed='move';};
      row.ondragend=()=>{row.classList.remove('is-dragging');dragged=null;};
      row.ondragover=event=>{if(dragged&&dragged.dataset.entryKind===row.dataset.entryKind)event.preventDefault();};
      row.ondrop=async event=>{
        if(!dragged||dragged===row||dragged.dataset.entryKind!==row.dataset.entryKind||busy)return;event.preventDefault();
        const previous=[...list.children],kind=dragged.dataset.entryKind;list.insertBefore(dragged,row);busy=true;
        const data=new URLSearchParams({kind,revision:list.dataset.revision,csrfmiddlewaretoken:document.querySelector('[name=csrfmiddlewaretoken]').value});
        [...list.querySelectorAll('[data-entry-id]')].filter(item=>item.dataset.entryKind===kind).forEach(item=>data.append('order',item.dataset.entryId));
        try{const response=await fetch(list.dataset.reorderUrl,{method:'POST',body:data,headers:{'X-Requested-With':'XMLHttpRequest'}}),result=await response.json();if(!response.ok||!result.ok)throw new Error(result.error||'Order could not be saved.');list.dataset.revision=result.revision;list.querySelectorAll('[data-entry-id]').forEach(item=>{const label=item.querySelector('[data-entry-order]');if(label&&result.positions)label.textContent='Order '+result.positions[item.dataset.entryId];});document.querySelectorAll('[name=revision]').forEach(field=>{field.value=result.revision;});notify('Draft order saved. Publish when ready.');}catch(error){previous.forEach(item=>list.append(item));notify(error.message||'Order could not be saved. Reload before retrying.');}finally{busy=false;}
      };
    });
  });
  document.addEventListener('submit',event=>{
    const form=event.target,button=event.submitter;
    if(button?.hasAttribute('data-admin-publish')&&dirty){event.preventDefault();notify('Save your changes before publishing the saved draft.');return;}
    if(dirty&&!form.matches('[data-editor-form]')&&!button?.hasAttribute('data-admin-publish')&&!confirm('You have unsaved edits. Continue without saving them?')){event.preventDefault();return;}
    if(button?.dataset.confirm&&!confirm(button.dataset.confirm)){event.preventDefault();return;}
    if(form.dataset.submitting){event.preventDefault();return;}
    const invalid=[...form.querySelectorAll('[data-file-error]')].find(row=>row.textContent&&!row.closest('[data-gallery-row]').classList.contains('is-pending-removal'));
    if(invalid){event.preventDefault();invalid.scrollIntoView({block:'center'});notify(invalid.textContent);return;}
    form.dataset.submitting='yes';
    const uploads=[...form.querySelectorAll('input[type=file]:not(:disabled)')].some(input=>input.files.length);
    if(!uploads||!form.matches('[data-editor-form]')){dirty=false;setTimeout(()=>{if(button)button.disabled=true;},0);return;}
    event.preventDefault();
    const data=new FormData(form);if(button?.name)data.set(button.name,button.value);
    const progress=form.querySelector('[data-upload-progress]'),message=form.querySelector('[data-upload-status]');
    if(progress){progress.hidden=false;progress.value=0;}if(message)message.textContent='Uploading reviewed copies…';if(button)button.disabled=true;
    const request=new XMLHttpRequest();request.open('POST',form.getAttribute('action')||location.href);request.setRequestHeader('X-Requested-With','XMLHttpRequest');request.responseType='json';
    request.upload.onprogress=event=>{if(event.lengthComputable&&progress){progress.value=Math.round(event.loaded/event.total*100);if(message)message.textContent=event.loaded===event.total?'Upload received. Saving draft…':`Uploading ${progress.value}%`;}};
    const failed=messageText=>{delete form.dataset.submitting;if(button)button.disabled=false;if(message)message.textContent=messageText;notify(messageText);};
    request.onerror=()=>failed('Connection failed. Your form is retained. Check the connection and retry.');
    request.onload=()=>{
      const result=request.response;
      if(request.status>=200&&request.status<300&&result?.ok){dirty=false;if(progress)progress.value=100;const target=new URL(result.redirect,location.href);if(target.origin===location.origin)location.assign(target.href);else failed('Unexpected redirect. Reload before retrying.');}
      else if(result?.html){dirty=false;blobUrls.forEach(url=>URL.revokeObjectURL(url));document.open();document.write(result.html);document.close();}
      else failed('The save was not confirmed. Check your sign-in and permissions, then retry; no success has been assumed.');
    };
    request.send(data);
  });
  const dialog=document.querySelector('[data-admin-preview-dialog]');let previewTrigger;
  document.addEventListener('click',event=>{
    const link=event.target.closest('[data-admin-preview]');if(!link||event.ctrlKey||event.metaKey||event.shiftKey||!dialog.showModal)return;
    const url=new URL(link.href,location.href);if(url.origin!==location.origin&&url.protocol!=='blob:')return;
    event.preventDefault();previewTrigger=link;const content=dialog.querySelector('[data-admin-preview-content]');content.replaceChildren();
    dialog.querySelector('#admin-preview-title').textContent=link.dataset.previewTitle||'Reviewed copy';
    const pdf=link.dataset.adminPreview==='pdf';dialog.querySelector('[data-admin-zoom]').hidden=pdf;dialog.classList.remove('is-zoomed');
    const media=document.createElement(pdf?'iframe':'img');media.src=url.href;if(pdf){media.title='Reviewed PDF public copy';}else{media.alt=link.querySelector('img')?.alt||'Reviewed image';}content.append(media);dialog.showModal();dialog.querySelector('[data-admin-close]').focus();
  });
  dialog.querySelector('[data-admin-close]').onclick=()=>dialog.close();dialog.querySelector('[data-admin-zoom]').onclick=()=>dialog.classList.toggle('is-zoomed');dialog.addEventListener('close',()=>{dialog.querySelector('[data-admin-preview-content]').replaceChildren();previewTrigger?.focus();});
  document.querySelectorAll('img').forEach(image=>image.addEventListener('error',()=>{image.hidden=true;const text=document.createElement('span');text.className='admin-failed-image';text.textContent='Preview unavailable';image.after(text);},{once:true}));
  document.querySelector('[data-error-summary]')?.focus();
  addEventListener('pagehide',()=>{clearTimeout(noticeTimer);blobUrls.forEach(url=>URL.revokeObjectURL(url));});
  addEventListener('pageshow',()=>{document.querySelectorAll('[data-submitting]').forEach(form=>{delete form.dataset.submitting;form.querySelectorAll('button:disabled').forEach(button=>{button.disabled=false;});});});
})();
