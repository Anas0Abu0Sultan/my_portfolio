(() => {
  const editor = document.querySelector('[data-media-editor]'); if (!editor) return;
  const list = editor.querySelector('[data-image-list]'), total = editor.querySelector('[name$="-TOTAL_FORMS"]');
  const rows = () => [...list.querySelectorAll('[data-image-row]')];
  const update = () => { rows().forEach((r,i) => {r.querySelector('[name$="-position"]').value=i;}); editor.querySelector('[data-pending-count]').textContent=`${rows().filter(r=>r.querySelector('[name$="-DELETE"]').checked).length} images marked for removal`; };
  function bind(r) {
    r.querySelector('[data-image-actions]').hidden=false; r.querySelector('.delete-field').hidden=true;
    const file=r.querySelector('input[type=file]'), preview=r.querySelector('[data-preview]');
    file.addEventListener('change',()=>{ if(file.files[0]) {if(r.dataset.blob) URL.revokeObjectURL(r.dataset.blob); const url=URL.createObjectURL(file.files[0]); r.dataset.blob=url; preview.href=url; preview.querySelector('img').src=url; preview.hidden=false;r.querySelector('[data-remove]').setAttribute('aria-label',`Remove ${file.files[0].name}`);} });
    r.querySelector('[data-remove]').onclick=()=>{r.querySelector('[name$="-DELETE"]').checked=true; file.disabled=true; r.classList.add('pending-removal'); r.querySelector('[data-undo]').hidden=false; update();};
    r.querySelector('[data-undo]').onclick=()=>{r.querySelector('[name$="-DELETE"]').checked=false; file.disabled=false; r.classList.remove('pending-removal'); r.querySelector('[data-undo]').hidden=true;update();};
    r.querySelector('[data-earlier]').onclick=()=>{if(r.previousElementSibling) list.insertBefore(r,r.previousElementSibling);update();};
    r.querySelector('[data-later]').onclick=()=>{if(r.nextElementSibling) list.insertBefore(r.nextElementSibling,r);update();};
    r.querySelector('[name$="-is_cover"]').onchange=e=>{if(e.target.checked) rows().filter(x=>x!==r).forEach(x=>x.querySelector('[name$="-is_cover"]').checked=false);};
    r.ondragstart=e=>{if(e.target!==r){e.preventDefault();return;} editor.dragged=r;};r.ondragover=e=>e.preventDefault();r.ondrop=e=>{if(editor.dragged&&editor.dragged!==r){e.preventDefault();e.stopPropagation();list.insertBefore(editor.dragged,r);editor.dragged=null;update();}};
  }
  const blank = r => !r.querySelector('[name$="-id"]').value && !r.querySelector('input[type=file]').files.length && !r.querySelector('[name$="-caption"]').value && !r.querySelector('[name$="-alt_text"]').value;
  rows().sort((a,b)=>Number(blank(a))-Number(blank(b)) || Number(a.querySelector('[name$="-position"]').value)-Number(b.querySelector('[name$="-position"]').value)).forEach(r=>{list.append(r);bind(r);}); update();
  function add(files) {
    for(const file of files){
      const active=rows().filter(r=>!blank(r)&&!r.querySelector('[name$="-DELETE"]').checked);
      if(active.length>=30 || Number(total.value)>=60){alert('Maximum 30 screenshots. Save your changes before adding more.');break;}
      let row=rows().find(r=>blank(r)&&!r.querySelector('[name$="-DELETE"]').checked);
      if(!row){const holder=document.createElement('div');holder.innerHTML=editor.querySelector('template').innerHTML.replaceAll('__prefix__',total.value);row=holder.firstElementChild;list.append(row);total.value=Number(total.value)+1;bind(row);}
      const dt=new DataTransfer();dt.items.add(file);const input=row.querySelector('input[type=file]');input.files=dt.files;input.dispatchEvent(new Event('change'));
    }
    update();
  }
  editor.querySelector('[data-multiple]').onchange=e=>{add(e.target.files);e.target.value='';};
  editor.addEventListener('dragover',e=>e.preventDefault()); editor.addEventListener('drop',e=>{e.preventDefault(); if(e.dataTransfer.files.length)add(e.dataTransfer.files);});
})();
