const toc = document.querySelector('.toc details');
if (toc && matchMedia('(max-width:850px)').matches) toc.open = false;
const tocLinks = [...document.querySelectorAll('.toc a')];
let requestedHeading = null;
for (const a of tocLinks) a.addEventListener('click', () => {
  requestedHeading = decodeURIComponent(a.hash.slice(1));
  highlight(requestedHeading);
  if (!toc || !matchMedia('(max-width:850px)').matches) return;
  toc.open = false;
  requestAnimationFrame(() => document.getElementById(decodeURIComponent(a.hash.slice(1)))?.scrollIntoView({block:'start'}));
});
function highlight(id) {
  for (const a of tocLinks) {
    if (decodeURIComponent(a.hash.slice(1)) === id) a.setAttribute('aria-current','location');
    else a.removeAttribute('aria-current');
  }
}
const doc = document.querySelector('.facsimile');
for (const figure of document.querySelectorAll('.source-pdf-figure')) {
  figure.querySelector('.source-figure-zoom')?.addEventListener('click',event=>{
    if (figure.dataset.rendered!=='true') return;
    const source=figure.querySelector('canvas'),dialog=document.createElement('dialog');
    dialog.className='source-figure-dialog';dialog.setAttribute('aria-label',figure.dataset.figureTitle||'原图');
    const header=document.createElement('div');header.className='source-figure-dialog-head';
    const title=document.createElement('strong');title.textContent=figure.dataset.figureTitle||'原图';
    const close=document.createElement('button');close.type='button';close.textContent='关闭';
    close.addEventListener('click',()=>dialog.close());header.append(title,close);
    const area=document.createElement('div');area.className='source-figure-zoom-area';
    const image=document.createElement('canvas');image.width=source.width;image.height=source.height;
    image.setAttribute('role','img');image.setAttribute('aria-label',title.textContent);
    image.getContext('2d',{alpha:false}).drawImage(source,0,0);area.append(image);dialog.append(header,area);
    const previousOverflow=document.body.style.overflow;document.body.style.overflow='hidden';
    const trigger=event.currentTarget;
    dialog.addEventListener('close',()=>{document.body.style.overflow=previousOverflow;dialog.remove();trigger.focus({preventScroll:true});},{once:true});
    document.body.append(dialog);dialog.showModal();close.focus();
  });
  const observer = new IntersectionObserver(entries => {
    if (!entries.some(entry => entry.isIntersecting)) return;
    observer.disconnect();
    showPdfFigure(figure).catch(() => {
      figure.dataset.rendered = 'error';
      figure.querySelector('.source-figure-status').textContent = '原图暂时未能显示，可打开PDF查看。';
    });
  }, {rootMargin:'80% 0px'});
  observer.observe(figure);
}
if (!doc) {
  const headings = tocLinks.map(a => document.getElementById(decodeURIComponent(a.hash.slice(1)))).filter(Boolean);
  function updateHeading() {
    const requested = headings.find(h => h.id === requestedHeading);
    if (requested) {
      const box = requested.getBoundingClientRect();
      // Near the document end, the clicked heading cannot always reach the top.
      if (box.bottom > 0 && box.top < innerHeight) {highlight(requested.id);return;}
    }
    requestedHeading = null;
    const line = Math.min(270,innerHeight * .3);
    const current = headings.filter(h => h.getBoundingClientRect().top <= line).at(-1) || headings[0];
    if (current) highlight(current.id);
  }
  let queued = false;
  function scheduleHeading() {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => {queued=false;updateHeading();});
  }
  function readHash() {
    const id = decodeURIComponent(location.hash.slice(1));
    requestedHeading = tocLinks.some(a => decodeURIComponent(a.hash.slice(1)) === id) ? id : null;
    scheduleHeading();
  }
  addEventListener('scroll',scheduleHeading,{passive:true});
  addEventListener('resize',scheduleHeading,{passive:true});
  addEventListener('hashchange',readHash);
  readHash();
} else {
  showOriginal(doc).catch(() => {
    const status = document.getElementById('reader-status');
    status.hidden = false;
    status.textContent = '当前浏览器无法显示原页，请用上方的「打开 PDF」阅读。';
  });
}
async function showOriginal(host) {
  const count = Number(host.dataset.pages);
  const first = Number(host.dataset.startPage || 1);
  const last = Number(host.dataset.endPage || count);
  if (!Number.isInteger(first) || !Number.isInteger(last) || first < 1 || last > count || first > last) throw Error('Invalid chapter range');
  const stack = document.getElementById('sheets');
  const number = document.getElementById('page-number');
  const status = document.getElementById('reader-status');
  const pages = [];
  const holders = document.createDocumentFragment();
  for (let n=first;n<=last;n++) {
    const el=document.createElement('div');
    el.className='sheet'; el.id='page-'+n; el.dataset.n=n;
    el.setAttribute('role','img');el.setAttribute('aria-label','第 '+n+' 页原文');
    el.style.aspectRatio=host.dataset.ratio;
    holders.append(el); pages.push(el);
  }
  stack.append(holders);
  function go(n) {
    if (!Number.isInteger(n)||n<first||n>last) {number.value=String(first);return;}
    const page=pages[n-first];
    page.scrollIntoView({block:'start'});
    history.replaceState(null,'','#'+page.id);
    number.value=String(n);
  }
  number.addEventListener('change',()=>go(Number(number.value)));
  number.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();go(Number(number.value));}});
  if (/^#page-\d+$/.test(location.hash)) go(Number(location.hash.slice(6)));
  const pdfjs=await import('./pdfjs/build/pdf.min.mjs');
  pdfjs.GlobalWorkerOptions.workerSrc=new URL('./pdfjs/build/pdf.worker.min.mjs',import.meta.url).href;
  const base=new URL('./pdfjs/',import.meta.url);
  const pdf=await pdfjs.getDocument({
    url:host.dataset.url,cMapUrl:new URL('cmaps/',base).href,cMapPacked:true,
    standardFontDataUrl:new URL('standard_fonts/',base).href,wasmUrl:new URL('wasm/',base).href,
    iccUrl:new URL('iccs/',base).href,isEvalSupported:false,enableXfa:false
  }).promise;
  if (pdf.numPages!==count) throw Error('Page count mismatch');
  const jobs=new Map();const visible=new Set();
  const queue=new Set();
  let active=0;
  function pump() {
    while(active<2 && queue.size) {
      const [el]=queue;queue.delete(el);
      if (!visible.has(el)||jobs.has(el))continue;
      active++; const record={};jobs.set(el,record);
      draw(el,record).catch(err=>{
        if (err?.name!=='RenderingCancelledException' && visible.has(el)) {
          status.hidden=false;status.textContent='有原页未能显示，可用「打开 PDF」查看。';
        }
      }).finally(()=>{active--;pump();});
    }
  }
  async function draw(el,record) {
    const sheet=await pdf.getPage(Number(el.dataset.n));
    if(!visible.has(el)||jobs.get(el)!==record)return;
    const v=sheet.getViewport({scale:1});
    const pixels=Math.min(2,window.devicePixelRatio||1);
    const scale=Math.min(2250/v.width,Math.max(1,el.clientWidth)*pixels/v.width);
    const viewport=sheet.getViewport({scale});
    el.style.aspectRatio=v.width+'/'+v.height;
    const canvas=document.createElement('canvas');
    canvas.width=Math.ceil(viewport.width);canvas.height=Math.ceil(viewport.height);
    canvas.setAttribute('aria-hidden','true');el.replaceChildren(canvas);
    record.task=sheet.render({canvas,canvasContext:canvas.getContext('2d',{alpha:false}),viewport});
    await record.task.promise;
    status.hidden=true;
  }
  const nearby=new IntersectionObserver(entries=>{
    for(const item of entries) {
      const el=item.target;
      if(item.isIntersecting){visible.add(el);if(!jobs.has(el))queue.add(el);}
      else{
        visible.delete(el);queue.delete(el);
        const r=jobs.get(el); if(r?.task)r.task.cancel();
        jobs.delete(el); el.replaceChildren();
      }
    }
    pump();
  },{rootMargin:'80% 0px'});
  const current=new IntersectionObserver(entries=>{
    for(const item of entries)if(item.isIntersecting){
      const page=Number(item.target.dataset.n);
      if(document.activeElement!==number)number.value=String(page);
      const label=[...tocLinks].reverse().find(a=>a.hash.startsWith('#page-')&&Number(a.hash.slice(6))<=page);
      if(label)highlight(label.hash.slice(1));
    }
  },{rootMargin:'0px 0px -65% 0px'});
  for(const el of pages){nearby.observe(el);current.observe(el);}
}

const figureDocuments = new Map();
async function figureDocument(uri, digest) {
  const url = new URL(uri, location.href);
  if (url.origin !== location.origin || !/\/(?:previews\/[0-9a-f]{20}|files\/[0-9a-f]{64})\.pdf$/.test(url.pathname) || !/^[0-9a-f]{64}$/.test(digest)) throw Error('Invalid original figure document');
  const key = url.href + ':' + digest;
  if (!figureDocuments.has(key)) figureDocuments.set(key, (async () => {
    const response = await fetch(url);
    if (!response.ok) throw Error('Original figure document unavailable');
    const bytes = await response.arrayBuffer();
    const hash = [...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(n => n.toString(16).padStart(2,'0')).join('');
    if (hash !== digest) throw Error('Original figure document changed');
    const pdfjs = await import('./pdfjs/build/pdf.min.mjs');
    pdfjs.GlobalWorkerOptions.workerSrc = new URL('./pdfjs/build/pdf.worker.min.mjs',import.meta.url).href;
    const base = new URL('./pdfjs/',import.meta.url);
    return pdfjs.getDocument({data:new Uint8Array(bytes),
      cMapUrl:new URL('cmaps/',base).href,cMapPacked:true,
      standardFontDataUrl:new URL('standard_fonts/',base).href,
      wasmUrl:new URL('wasm/',base).href,iccUrl:new URL('iccs/',base).href,
      isEvalSupported:false,enableXfa:false}).promise;
  })());
  return figureDocuments.get(key);
}

async function showPdfFigure(host) {
  const canvas = host.querySelector('canvas');
  const pageNumber = Number(host.dataset.pdfPage),count = Number(host.dataset.pdfPages);
  const crop = host.dataset.pdfCrop.split(',').map(Number);
  if (!Number.isInteger(pageNumber) || pageNumber<1 || pageNumber>count || crop.length!==4 || crop.some(n=>!Number.isFinite(n)) || canvas.width<1 || canvas.width>4096 || canvas.height<1 || canvas.height>4096) throw Error('Invalid original figure bounds');
  const pdf = await figureDocument(host.dataset.pdf,host.dataset.pdfSha256);
  if (pdf.numPages!==count) throw Error('Original figure page count changed');
  const page = await pdf.getPage(pageNumber),normal = page.getViewport({scale:1});
  const [x0,y0,x1,y1] = crop;
  if (normal.rotation!==0 || x0<0 || y0<0 || x1<=x0 || y1<=y0 || x1>normal.width || y1>normal.height || Math.abs((x1-x0)/(y1-y0)-canvas.width/canvas.height)>.0001) throw Error('Original figure crop is outside its source page');
  const scale=canvas.width/(x1-x0),viewport=page.getViewport({scale});
  await page.render({canvas,canvasContext:canvas.getContext('2d',{alpha:false,willReadFrequently:true}),viewport,
    transform:[1,0,0,1,-x0*scale,-y0*scale]}).promise;
  host.dataset.rendered='true';
  host.querySelector('.source-figure-status').hidden=true;
  const zoom=host.querySelector('.source-figure-zoom');if(zoom)zoom.disabled=false;
}
