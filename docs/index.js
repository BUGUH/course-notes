'use strict';
(() => {
 const get=id=>document.getElementById(id), rows=[...document.querySelectorAll('.entry')], groups=[...document.querySelectorAll('section.course')];
 const fields=['subject','course','type','fmt','tag','term'], fold=t=>t.normalize('NFKC').toLocaleLowerCase().replace(/\s+/g,'');
 const records=new Map(),pending=new Map(),failures=new Set(),loaded=new Set(),allowed=new Map(rows.map(r=>[r.dataset.id,r.dataset.sha]));
 const options=new Map(fields.map(f=>[f,[...get(f).options].map(o=>({value:o.value,label:o.textContent}))]));
 let manifest=null,manifestPromise=null,manifestError=false,generation=0,timer;
 for(const r of rows){r.baseHref=r.querySelector('.title').getAttribute('href');r.meta=fold(r.dataset.search+' '+r.dataset.tags);}
 const valueMatches=(r,f,v)=>f==='fmt'?r.dataset.editions.split('|').includes(v):f==='tag'?r.dataset.tags.split('|').includes(v):r.dataset[f]===v;
 const matches=(r,except)=>fields.every(f=>f===except||!get(f).value||valueMatches(r,f,get(f).value));
 async function manifestReady(){if(manifest)return manifest;if(!manifestPromise)manifestPromise=fetch('search-index.json').then(r=>{if(!r.ok)throw Error('index');return r.json();}).then(d=>{if(d.schema!==2)throw Error('schema');return manifest=d;}).catch(()=>{manifestError=true;return null;});return manifestPromise;}
 async function shard(e){if(loaded.has(e.url)||failures.has(e.url))return;if(!pending.has(e.url))pending.set(e.url,fetch(e.url).then(r=>{if(!r.ok)throw Error('shard');return r.json();}).then(data=>{
  if(!Array.isArray(data)||data.length!==e.ids.length||data.some(r=>allowed.get(r.id)!==r.sha256||!e.ids.includes(r.id)))throw Error('stale shard');
  for(const r of data)records.set(r.id,{...r,folded:fold(r.pages.map(p=>p.text).join(' ')),chapterFolded:fold(r.chapters.map(c=>c.title).join(' '))});loaded.add(e.url);
 }).catch(()=>failures.add(e.url)).finally(()=>pending.delete(e.url)));await pending.get(e.url);}
 async function searchBodies(token){const m=await manifestReady();if(token!==generation)return;if(!m){render();return;}const wanted=new Set(rows.filter(r=>matches(r)).map(r=>r.dataset.id));const queue=m.courses.filter(c=>c.ids.some(id=>wanted.has(id))&&!loaded.has(c.url)&&!failures.has(c.url));
  await Promise.all(Array.from({length:Math.min(3,queue.length)},async()=>{while(queue.length&&token===generation){await shard(queue.shift());if(token===generation)render();}}));if(token===generation)render();}
 function render(){if(fields.some(f=>get(f).value))document.querySelector('.more-filters').open=true;const words=get('q').value.trim().split(/\s+/).filter(Boolean).map(fold);let count=0,waiting=false,error=manifestError;
  for(const row of rows){const record=records.get(row.dataset.id),eligible=matches(row),corpus=row.meta+(record?.folded||'')+(record?.chapterFolded||'');const visible=eligible&&words.every(w=>corpus.includes(w));row.hidden=!visible;
   if(eligible&&words.length&&!record){const e=manifest?.courses.find(c=>c.ids.includes(row.dataset.id));if(e&&failures.has(e.url))error=true;else if(!manifestError)waiting=true;}
   const title=row.querySelector('.title'),excerpt=row.querySelector('.search-excerpt');title.href=row.baseHref;excerpt.replaceChildren();excerpt.hidden=true;if(!visible)continue;count++;
   if(words.length&&record){const p=record.pages.find(p=>words.every(w=>fold(p.text).includes(w)))||record.pages.find(p=>words.some(w=>fold(p.text).includes(w)));if(p){const plain=p.display_text||p.text,i=plain.toLocaleLowerCase().indexOf(get('q').value.trim().toLocaleLowerCase()),start=Math.max(0,i-40),located=Boolean(p.anchor)||record.pdf_reader||record.page_anchors.includes(p.page);excerpt.textContent=(p.anchor?p.label+' · ':located?'第 '+p.page+' 页 · ':'')+(start?'…':'')+plain.slice(start,start+150)+(plain.length>start+150?'…':'');excerpt.hidden=false;if(located)title.href=row.baseHref+'#'+(p.anchor?encodeURIComponent(p.anchor):'page-'+p.page);}
    const chapters=record.chapters.filter(c=>words.every(w=>fold(c.title).includes(w))).slice(0,3);if(chapters.length){const links=document.createElement('div');links.className='chapter-hits';for(const c of chapters){const a=document.createElement('a');a.href=c.href;a.textContent=c.title;links.append(a);}excerpt.append(links);excerpt.hidden=false;}}
  }
  for(const row of rows)row.querySelector('.entry-read').href=row.querySelector('.title').href;
  for(const g of groups)g.hidden=!g.querySelector('.entry:not([hidden])');
  for(const f of fields)for(const [i,o] of [...get(f).options].entries()){const spec=options.get(f)[i];if(!spec.value)continue;const n=rows.filter(r=>matches(r,f)&&valueMatches(r,f,spec.value)).length;o.textContent=spec.label+' · '+n;o.disabled=n===0&&get(f).value!==spec.value;}
  get('count').textContent='找到 '+count+' 份资料'+(words.length&&waiting?' · 正在检索正文…':words.length&&error?' · 部分正文暂不可用，仍可按题名与分类查找':'');get('empty').hidden=waiting||count>0;get('clear-filters').disabled=!get('q').value&&!fields.some(f=>get(f).value);get('active-filters').replaceChildren();
  for(const f of fields)if(get(f).value){const b=document.createElement('button');b.type='button';b.textContent=get(f).value+' ×';b.setAttribute('aria-label','移除筛选：'+get(f).value);b.onclick=()=>{get(f).value='';changed();};get('active-filters').append(b);}
 }
 function changed(save=true){generation++;clearTimeout(timer);render();if(save){const u=new URL(location.href);for(const f of ['q',...fields])get(f).value?u.searchParams.set(f,get(f).value):u.searchParams.delete(f);history.replaceState(null,'',u);}if(get('q').value.trim())timer=setTimeout(()=>searchBodies(generation),180);}
 function restore(){const p=new URLSearchParams(location.search);for(const f of ['q',...fields])get(f).value=p.get(f)||'';changed(false);}
 for(const f of ['q',...fields])get(f).addEventListener('input',()=>changed());get('clear-filters').onclick=()=>{for(const f of ['q',...fields])get(f).value='';changed();get('q').focus();};addEventListener('popstate',restore);
 document.addEventListener('keydown',e=>{if(e.key==='/'&&!e.ctrlKey&&!e.metaKey&&!['INPUT','TEXTAREA','SELECT'].includes(document.activeElement.tagName)){e.preventDefault();get('q').focus();}});restore();
})();
