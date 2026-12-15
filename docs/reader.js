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
    openOriginalImage(figure.querySelector('canvas'),event.currentTarget,figure.dataset.figureTitle||'原图');
  });
  const observer = new IntersectionObserver(entries => {
    if (!entries.some(entry => entry.isIntersecting)) return;
    observer.disconnect();
    showPdfFigure(figure).catch(() => {
      const canvas=figure.querySelector('canvas'),context=canvas.getContext('2d');
      context.fillStyle='#fff';context.fillRect(0,0,canvas.width,canvas.height);
      figure.dataset.rendered = 'error';
      figure.querySelector('.source-figure-status').textContent = '原图暂时未能显示，可打开PDF查看。';
    });
  }, {rootMargin:'80% 0px'});
  observer.observe(figure.querySelector('canvas'));
}
for(const host of document.querySelectorAll('.source-image-view')) {
  const image=host.querySelector('img'),button=host.querySelector('.source-image-zoom');
  const loaded=()=>{if(image.naturalWidth>0&&image.naturalHeight>0)button.disabled=false;};
  image.addEventListener('load',loaded);if(image.complete)loaded();
  button.addEventListener('click',event=>{if(image.complete&&image.naturalWidth>0)openOriginalImage(image,event.currentTarget,host.dataset.imageTitle||'原图');});
}
function openOriginalImage(source,trigger,label) {
  const dialog=document.createElement('dialog');dialog.className='source-figure-dialog';dialog.setAttribute('aria-label',label);
  const header=document.createElement('div');header.className='source-figure-dialog-head';
  const title=document.createElement('strong');title.textContent=label;
  const close=document.createElement('button');close.type='button';close.textContent='关闭';
  close.addEventListener('click',()=>dialog.close());header.append(title,close);
  const area=document.createElement('div');area.className='source-figure-zoom-area';
  // Native SVG traces stay vector sources; rasterize at 4x for legible small handwritten fragments.
  const nativeScale=source.classList.contains('source-native-trace')&&/\.svg(?:$|[?#])/i.test(source.currentSrc||source.src)?4:1;
  const image=document.createElement('canvas');image.width=Math.round((source.naturalWidth||source.width)*nativeScale);image.height=Math.round((source.naturalHeight||source.height)*nativeScale);
  image.setAttribute('role','img');image.setAttribute('aria-label',label);
  const imageContext=image.getContext('2d',{alpha:false});
  imageContext.fillStyle='#fff';imageContext.fillRect(0,0,image.width,image.height);
  imageContext.drawImage(source,0,0,image.width,image.height);area.append(image);dialog.append(header,area);
  const previousOverflow=document.body.style.overflow;document.body.style.overflow='hidden';
  dialog.addEventListener('close',()=>{document.body.style.overflow=previousOverflow;dialog.remove();trigger.focus({preventScroll:true});},{once:true});
  document.body.append(dialog);dialog.showModal();close.focus();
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
const figureBytes = new Map();
const embeddedImageCandidates = new WeakMap();
async function figureData(uri,digest) {
  const url = new URL(uri, location.href);
  if (url.origin !== location.origin || !/\/(?:previews\/[0-9a-f]{20}|files\/[0-9a-f]{64})\.pdf$/.test(url.pathname) || !/^[0-9a-f]{64}$/.test(digest)) throw Error('Invalid original figure document');
  const key = url.href + ':' + digest;
  if (!figureBytes.has(key)) figureBytes.set(key, (async () => {
    const response = await fetch(url);
    if (!response.ok) throw Error('Original figure document unavailable');
    const bytes = await response.arrayBuffer();
    const hash = [...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(n => n.toString(16).padStart(2,'0')).join('');
    if (hash !== digest) throw Error('Original figure document changed');
    return new Uint8Array(bytes);
  })());
  return figureBytes.get(key);
}

async function figureDocument(uri,digest) {
  const key=new URL(uri,location.href).href+':'+digest;
  if(!figureDocuments.has(key))figureDocuments.set(key,(async()=>{
    const bytes=await figureData(uri,digest);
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

export async function drawEncodedSourceImage(canvas,uri,digest,binding,expectedRgb) {
  const {offset,length,mime,sha256}=binding;
  if(mime!=='image/jpeg'||!Number.isInteger(offset)||offset<0||!Number.isInteger(length)||length<1||!/^[0-9a-f]{64}$/.test(sha256)||!/^[0-9a-f]{64}$/.test(expectedRgb)||canvas.width<1||canvas.width>4096||canvas.height<1||canvas.height>4096||canvas.width*canvas.height>16000000)throw Error('Invalid original JPEG binding');
  const pdf=await figureData(uri,digest);
  if(offset+length>pdf.length)throw Error('Original JPEG stream outside PDF');
  const bytes=pdf.subarray(offset,offset+length);
  const hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(n=>n.toString(16).padStart(2,'0')).join('');
  if(hash!==sha256)throw Error('Original JPEG bytes changed');
  const url=URL.createObjectURL(new Blob([bytes],{type:mime}));
  try {
    const image=await new Promise((resolve,reject)=>{const image=new Image();image.onload=()=>resolve(image);image.onerror=reject;image.src=url;});
    if(image.naturalWidth!==canvas.width||image.naturalHeight!==canvas.height)throw Error('Original JPEG dimensions changed');
    const sample=new OffscreenCanvas(canvas.width,canvas.height);
    sample.getContext('2d',{alpha:false,willReadFrequently:true}).drawImage(image,0,0);
    if(await canvasRgbDigest(sample)!==expectedRgb)throw Error('Original JPEG display pixels changed');
    canvas.getContext('2d',{alpha:false,willReadFrequently:true}).drawImage(sample,0,0);
    sample.width=sample.height=1;
    return {rgb_sha256:expectedRgb,width:canvas.width,height:canvas.height,encoded_source_bytes_unchanged:true};
  } finally {URL.revokeObjectURL(url);}
}

function paintEmbeddedImage(canvas,image,ImageKind) {
  if (canvas.width!==image.width || canvas.height!==image.height) throw Error('Original image dimensions changed');
  const context=canvas.getContext('2d',{alpha:false,willReadFrequently:true});
  context.fillStyle='#fff';context.fillRect(0,0,canvas.width,canvas.height);
  if (image.bitmap) {context.drawImage(image.bitmap,0,0);return;}
  const pixels=new Uint8ClampedArray(image.width*image.height*4),input=image.data;
  if (!input) throw Error('Original image pixels unavailable');
  for (let y=0;y<image.height;y++) for(let x=0;x<image.width;x++) {
    const index=y*image.width+x,offset=index*4;
    if(image.kind===ImageKind.RGB_24BPP) {
      pixels[offset]=input[index*3];pixels[offset+1]=input[index*3+1];pixels[offset+2]=input[index*3+2];pixels[offset+3]=255;
    } else if(image.kind===ImageKind.RGBA_32BPP) pixels.set(input.subarray(offset,offset+4),offset);
    else if(image.kind===ImageKind.GRAYSCALE_1BPP) {
      const value=(input[y*Math.ceil(image.width/8)+(x>>3)]&(128>>(x&7)))?255:0;
      pixels[offset]=pixels[offset+1]=pixels[offset+2]=value;pixels[offset+3]=255;
    } else throw Error('Unsupported original image pixels');
  }
  const temporary=new OffscreenCanvas(image.width,image.height);
  temporary.getContext('2d').putImageData(new ImageData(pixels,image.width,image.height),0,0);
  context.drawImage(temporary,0,0);temporary.width=temporary.height=1;
}

async function canvasRgbDigest(canvas) {
  const rgba=canvas.getContext('2d',{willReadFrequently:true}).getImageData(0,0,canvas.width,canvas.height).data;
  const rgb=new Uint8Array(canvas.width*canvas.height*3);
  for(let i=0,j=0;i<rgba.length;i+=4){rgb[j++]=rgba[i];rgb[j++]=rgba[i+1];rgb[j++]=rgba[i+2];}
  return [...new Uint8Array(await crypto.subtle.digest('SHA-256',rgb))].map(n=>n.toString(16).padStart(2,'0')).join('');
}

export async function drawEmbeddedSourceImage(canvas,uri,digest,pageNumber,pages,expectedRgb) {
  if (!/^[0-9a-f]{64}$/.test(expectedRgb) || !Number.isInteger(pageNumber) || pageNumber<1 || pageNumber>pages || canvas.width<1 || canvas.height<1 || canvas.width>4096 || canvas.height>4096 || canvas.width*canvas.height>16000000) throw Error('Invalid original image binding');
  const pdf=await figureDocument(uri,digest);
  if(pdf.numPages!==pages)throw Error('Original image document changed');
  const page=await pdf.getPage(pageNumber),pdfjs=await import('./pdfjs/build/pdf.min.mjs');
  if(!embeddedImageCandidates.has(page)) embeddedImageCandidates.set(page,(async()=>{
    const operators=await page.getOperatorList(),ids=new Set(),images=[];
    for(let i=0;i<operators.fnArray.length;i++) {
      if([pdfjs.OPS.paintImageXObject,pdfjs.OPS.paintImageXObjectRepeat].includes(operators.fnArray[i]))ids.add(operators.argsArray[i][0]);
    }
    for(const id of ids) {
      const objects=id.startsWith('g_')?page.commonObjs:page.objs;
      const image=objects.has(id)?objects.get(id):await new Promise((resolve,reject)=>{
        const timer=setTimeout(()=>reject(Error('Original image decode timed out')),10000);
        objects.get(id,value=>{clearTimeout(timer);resolve(value);},error=>{clearTimeout(timer);reject(error);});
      });
      if(!image||image.width<1||image.height<1||image.width>4096||image.height>4096||image.width*image.height>16000000)continue;
      const sample=new OffscreenCanvas(image.width,image.height);
      paintEmbeddedImage(sample,image,pdfjs.ImageKind);
      images.push({image,id,rgb:await canvasRgbDigest(sample)});sample.width=sample.height=1;
    }
    return images;
  })());
  const candidates=await embeddedImageCandidates.get(page);
  const matches=candidates.filter(record=>record.rgb===expectedRgb&&record.image.width===canvas.width&&record.image.height===canvas.height);
  if(!matches.length)throw Error('Original image pixels do not match their source: '+JSON.stringify(candidates.map(r=>({id:r.id,width:r.image.width,height:r.image.height,rgb:r.rgb,kind:r.image.kind,bitmap:Boolean(r.image.bitmap)}))));
  paintEmbeddedImage(canvas,matches[0].image,pdfjs.ImageKind);
  if(await canvasRgbDigest(canvas)!==expectedRgb)throw Error('Displayed image pixels changed');
  return {rgb_sha256:expectedRgb,width:canvas.width,height:canvas.height,object_id:matches[0].id,bitmap:Boolean(matches[0].image.bitmap),kind:matches[0].image.kind};
}

async function showPdfFigure(host) {
  const canvas = host.querySelector('canvas');
  const pageNumber = Number(host.dataset.pdfPage),count = Number(host.dataset.pdfPages);
  const crop = host.dataset.pdfCrop.split(',').map(Number);
  if (!Number.isInteger(count)||count<1||!Number.isInteger(pageNumber) || pageNumber<1 || pageNumber>count || crop.length!==4 || crop.some(n=>!Number.isFinite(n)) || canvas.width<1 || canvas.width>4096 || canvas.height<1 || canvas.height>4096) throw Error('Invalid original figure bounds');
  if(host.dataset.embeddedImage==='true') {
    if(host.hasAttribute('data-encoded-offset'))await drawEncodedSourceImage(canvas,host.dataset.pdf,host.dataset.pdfSha256,
      {offset:Number(host.dataset.encodedOffset),length:Number(host.dataset.encodedLength),mime:'image/jpeg',sha256:host.dataset.encodedSha256||host.dataset.sourceImageSha256},host.dataset.sourceImageRgb);
    else await drawEmbeddedSourceImage(canvas,host.dataset.pdf,host.dataset.pdfSha256,pageNumber,count,host.dataset.sourceImageRgb);
    host.dataset.rendered='true';host.querySelector('.source-figure-status').hidden=true;
    const zoom=host.querySelector('.source-figure-zoom');if(zoom)zoom.disabled=false;
    return;
  }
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
// Complete scientific notebook source block-label alignment.
// Preserve the two original A_2 block labels: source \\multicolumn{2}{c}
// and \\raisebox{-.7ex}. This changes positions only, never mathematical text.
(() => {
  const labels = [...document.querySelectorAll('.source-scientific-block-label')];
  if (!labels.length) return;
  const align = () => {
    for (const label of labels) {
      const table = label.closest('mtable');
      const firstRow = table?.querySelector(':scope > mtr');
      if (!firstRow) continue;
      const cells = [...firstRow.children];
      const first = Number(label.getAttribute('data-source-first-column')) - 1;
      const last = Number(label.getAttribute('data-source-last-column')) - 1;
      if (first !== 1 || last !== 2 || cells.length !== 3) continue;
      // Keep native MathML script layout; an HTML inline-block would detach 2.
      label.style.removeProperty('display');
      label.style.transform = 'none';
      const left = cells[first].getBoundingClientRect();
      const right = cells[last].getBoundingClientRect();
      const box = label.getBoundingClientRect();
      const shift = (left.left + right.right - box.left - box.right) / 2;
      label.style.transform = `translate(${shift}px, .7ex)`;
      label.setAttribute('data-source-aligned', 'true');
    }
  };
  document.fonts.ready.then(() => requestAnimationFrame(align));
  window.addEventListener('resize', align);
  const observer = new ResizeObserver(align);
  for (const label of labels) observer.observe(label.closest('math'));
})();

(() => {
 const root=document.documentElement,prose=document.querySelector('.prose');
 if(prose&&document.getElementById('font-down')){let size=18;try{size=Number(localStorage.getItem('course-notes-font'))||18;}catch{}
 const apply=()=>{size=Math.min(24,Math.max(16,size));root.style.setProperty('--reader-size',(size/16)+'rem');document.getElementById('font-value').value=String(size);document.getElementById('font-down').disabled=size===16;document.getElementById('font-up').disabled=size===24;try{localStorage.setItem('course-notes-font',String(size));}catch{}};
 document.getElementById('font-down').onclick=()=>{size-=2;apply();};document.getElementById('font-up').onclick=()=>{size+=2;apply();};apply();
 document.getElementById('copy-location').onclick=async()=>{const status=document.getElementById('reader-feedback');try{await navigator.clipboard.writeText(location.href);status.textContent='链接已复制';}catch{status.textContent='请复制地址栏中的阅读链接';}};
 }
 document.querySelector('.toc-query')?.addEventListener('input',e=>{const q=e.target.value.normalize('NFKC').toLocaleLowerCase();for(const a of document.querySelectorAll('.toc a'))a.hidden=!a.textContent.normalize('NFKC').toLocaleLowerCase().includes(q);});
})();
