"""Small, dependency-free prose adapter; mathematics retains its reviewed pipeline."""
from pathlib import Path
from html import escape
from urllib.parse import urlsplit,quote
import hashlib,json,re
ROOT=Path(__file__).resolve().parent.parent

def safe_url(url):
    if urlsplit(url).scheme not in ('','https','http','mailto'):raise ValueError('Unsupported link protocol')
    return escape(url,quote=True)

def inline(text):
    # Parse source tokens before escaping; generated HTML is never reparsed.
    tokens=re.compile(r'`([^`]+)`|\[([^\]]+)\]\(([^\s)]+)\)|\*\*([^*]+)\*\*|(?<!\*)\*([^*]+)\*(?!\*)')
    out=[];end=0
    for match in tokens.finditer(text):
        out.append(escape(text[end:match.start()]))
        code,label,url,strong,emphasis=match.groups()
        if code is not None:out.append('<code>'+escape(code)+'</code>')
        elif label is not None:out.append('<a href="'+safe_url(url)+'">'+inline(label)+'</a>')
        elif strong is not None:out.append('<strong>'+inline(strong)+'</strong>')
        else:out.append('<em>'+inline(emphasis)+'</em>')
        end=match.end()
    out.append(escape(text[end:]));return ''.join(out)


def markdown(text):
    out=[];paragraph=[];code=None;listing=None;heads=[];used={}
    def flush():
        if paragraph:out.append('<p>'+inline(' '.join(paragraph))+'</p>');paragraph.clear()
    def close_list():
        nonlocal listing
        if listing:out.append('</'+listing+'>');listing=None
    for line in text.splitlines():
        if line.startswith('```'):
            flush();close_list()
            if code is None:code=[]
            else:out.append('<pre><code>'+escape('\n'.join(code))+'</code></pre>');code=None
            continue
        if code is not None:code.append(line);continue
        if not line.strip():flush();close_list();continue
        heading=re.match(r'^(#{1,6})\s+(.+)$',line)
        item=re.match(r'^(?:([-*])|\d+\.)\s+(.+)$',line)
        if heading:
            flush();close_list();level=min(6,len(heading[1])+1);title=heading[2]
            stem='section-'+hashlib.sha256(title.encode()).hexdigest()[:12];used[stem]=used.get(stem,0)+1
            anchor=stem+('-'+str(used[stem]) if used[stem]>1 else '')
            out.append(f'<h{level} id="{anchor}">{inline(title)}</h{level}>');heads.append((anchor,title,level))
        elif item:
            flush();kind='ul' if item[1] else 'ol'
            if listing!=kind:close_list();out.append('<'+kind+'>');listing=kind
            out.append('<li>'+inline(item[2])+'</li>')
        elif line.startswith('> '):flush();close_list();out.append('<blockquote><p>'+inline(line[2:])+'</p></blockquote>')
        elif line.strip()=='---':flush();close_list();out.append('<hr>')
        else:close_list();paragraph.append(line)
    if code is not None:raise ValueError('Unclosed code fence')
    flush();close_list();return ''.join(out),heads

def load_posts():
    path=ROOT/'content/articles.json'
    if not path.exists():return []
    manifest=json.loads(path.read_text('utf8'));assert manifest['schema']==1
    result=[];seen=set()
    for spec in manifest['articles']:
        if spec.get('status')!='approved':continue
        row=dict(spec)
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',row['slug']):raise ValueError('Invalid article slug')
        if row['id'] in seen or row['slug'] in seen:raise ValueError('Duplicate article identity')
        seen.update((row['id'],row['slug']))
        source=(ROOT/row['source']).resolve()
        if not source.is_relative_to((ROOT/'content/posts').resolve()) or source.suffix!='.md':raise ValueError('Source outside public posts')
        raw=source.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=row['sha256']:raise ValueError('Article changed since approval: '+row['id'])
        for key in ('published','updated'):
            if row.get(key):
                from datetime import date
                date.fromisoformat(row[key])
        row['html'],row['headings']=markdown(raw.decode('utf8'));row['href']='posts/'+row['slug']+'.html'
        for key in ('title','type','section','summary'):assert isinstance(row[key],str) and row[key]
        row.setdefault('tags',[]);result.append(row)
    return result

def render_post_page(p,document):
    date=f'<time datetime="{p["published"]}">{p["published"]}</time>' if p.get('published') else ''
    tags=' · '.join(escape(t) for t in p['tags'])
    toc='<aside class="toc"><details open><summary>目录</summary><nav>'+''.join(f'<a href="#{a}" class="depth-1">{escape(t)}</a>' for a,t,_ in p['headings'])+'</nav></details></aside>'
    body=f'<a class="back" href="../posts.html">全部文章</a><div class="reading-grid"><article><header class="article-header"><div class="pubmeta">{escape(p["section"])} · {escape(p["type"])} {date}</div><h1>{escape(p["title"])}</h1><p class="summary">{escape(p["summary"])}</p><p class="tags">{tags}</p><div class="rule"></div></header><div class="prose">{p["html"]}</div></article>{toc}</div>'
    from render_pages import versioned_asset
    body+='<script type="module" src="'+versioned_asset('../','reader.js')+'"></script>'
    return document(p['title'],body,'../',True)


def render_posts(docs,document):
    posts=load_posts();(docs/'posts').mkdir(exist_ok=True)
    for p in posts:
        (docs/p['href']).write_text(render_post_page(p,document),encoding='utf8')
    return posts


def add_to_list(docs,posts):
    if not posts:return
    page=docs/'posts.html';text=page.read_text('utf8');entries='<section class="course"><h2>文章</h2>'
    for p in posts:
        attrs={'id':p['id'],'sha':p['sha256'],'tags':'|'.join(p['tags']),'subject':p['section'],'course':p['section'],'type':p['type'],'term':'','fmt':'网页','editions':'网页','search':' '.join([p['title'],p['summary'],p['section'],*p['tags']])}
        data=' '.join('data-'+k+'="'+escape(v,quote=True)+'"' for k,v in attrs.items())
        entries+=f'<div class="entry" {data}><div><a class="title" href="{p["href"]}">{escape(p["title"])}</a><div class="sub">{escape(p["summary"])}</div><nav class="entry-actions"><a class="entry-read" href="{p["href"]}">阅读正文</a></nav><div class="search-excerpt" hidden></div></div><small>{escape(p.get("published") or p["type"])}</small></div>'
    entries+='</section>';text=text.replace('<section class="course">',entries+'<section class="course">',1)
    options={'subject':{p['section'] for p in posts},'course':{p['section'] for p in posts},'type':{p['type'] for p in posts},'fmt':{'网页'},'tag':{t for p in posts for t in p['tags']}}
    for field,values in options.items():
        pattern=r'(<select id="'+field+r'">)(.*?)(</select>)'
        def extend(m):
            existing=m[2]
            return m[1]+existing+''.join(f'<option value="{escape(v,quote=True)}">{escape(v)}</option>' for v in sorted(values) if 'value="'+escape(v,quote=True)+'"' not in existing)+m[3]
        text=re.sub(pattern,extend,text)
    page.write_text(text,encoding='utf8')
