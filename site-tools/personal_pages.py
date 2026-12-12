"""Author-facing routes assembled only from the public catalogue."""
from html import escape as esc
from library_index import CONFIG, subjects

def make_personal_pages(docs, rows, books, discovery, document):
    from blog_content import render_posts,add_to_list
    posts=render_posts(docs,document);add_to_list(docs,posts)
    by_id={r['id']:r for r in rows}; by_book={b['id']:b for b in books}
    featured=[by_id[rid] for rid in CONFIG['site']['featured'] if rid in by_id]
    home='<section class="personal-hero"><div><p class="eyebrow">个人网站 / 博客</p><h1>BUGUH<span>写下所学，<br>留待重读。</span></h1><p class="hero-description">这里收录文章与学习笔记。<br>从数学出发，也为今后的写作留一处空间。</p><div class="hero-links"><a class="primary-link" href="posts.html">浏览文章</a><a href="about.html">关于本站</a></div></div><aside class="hero-aside"><span class="aside-label">正在整理的专题</span><a href="courses.html"><h2>数学笔记</h2></a><p>分析、代数、几何与计算。<br>按主题重读，循章节深入。</p><a href="courses.html">进入数学专题</a></aside></section>'
    home+='<section class="editorial-section"><div class="section-heading"><h2>从这里开始</h2><a href="posts.html">全部文章</a></div><div class="featured-posts">'
    for row in featured:
        tags=discovery.get(row['id'],{}).get('tags',[])[:4]
        book=by_book.get(row['id']);chapter_count=len(book['chapters']) if book else 0
        home+=f'<article class="featured-post"><p class="post-kicker">{esc(row["course"])} · {esc(row["type"])}</p><h3><a href="articles/{row["id"]}.html">{esc(row["title"])}</a></h3><p class="post-topics">{esc(" / ".join(tags))}</p><a class="post-read" href="articles/{row["id"]}.html">阅读正文</a>'
        if chapter_count:home+=f'<a class="post-chapters" href="series/{row["id"]}.html">{chapter_count} 节目录</a>'
        home+='</article>'
    home+='</div></section><section class="editorial-section topic-section"><div><p class="eyebrow">沿着主题读下去</p><h2>数学，分门而入。</h2><p>完整正文与章节目录相互连接，<br>需要离线阅读时，再取一份 PDF。</p></div><div class="topic-links">'
    from urllib.parse import urlencode
    for subject in CONFIG['subjects']:
        selected=[r for r in rows if subjects.get(r['course'])==subject]
        if selected:
            courses=list(dict.fromkeys(r['course'] for r in selected))
            home+=f'<a href="posts.html?{esc(urlencode({"subject":subject}))}"><strong>{esc(subject)}</strong><span>{esc(" · ".join(courses[:3]))}</span></a>'
    home+='</div></section>'
    compatibility='<script>if(location.search||location.hash==="#q"){location.replace("posts.html"+location.search+location.hash)}</script>'
    (docs/'index.html').write_text(document('BUGUH · 个人网站与博客',home+compatibility),encoding='utf8')
    about='<section class="about-intro"><p class="eyebrow">关于</p><h1>BUGUH</h1><p class="about-lead">一个用来写作、整理与重读的地方。</p><div class="about-prose"><p>这里是 BUGUH 的个人网站与博客。当前收录的内容以数学课程笔记、复习与专题文章为主。</p><p>正文可以直接在网页中阅读，长篇笔记另有章节目录。数学是本站的一个专题，今后的文章也会从这里继续生长。</p><p>文章末尾提供现有的 PDF 或源文件下载；原稿记录与勘校说明保留各自的标识。没有注明日期的文章，不以网站重建时间代替写作日期。</p></div><nav class="about-links"><a href="posts.html">文章</a><a href="courses.html">数学专题</a><a href="feed.xml">RSS 订阅</a><a href="https://github.com/BUGUH/course-notes">GitHub</a></nav></section>'
    (docs/'about.html').write_text(document('关于',about),encoding='utf8')

    # One public content index: optional dates stay absent, downloads stay optional.
    import json,xml.etree.ElementTree as ET
    model=[dict(id=r['id'],slug=r['id'],title=r['title'],type=r['type'],section='数学',series=r['course'],order=None,tags=discovery.get(r['id'],{}).get('tags',[]),summary=' / '.join(discovery.get(r['id'],{}).get('tags',[])[:5]),published=None,updated=None,source=r.get('web_reading'),href='articles/'+r['id']+'.html',downloads=[r['url']]) for r in rows]
    model += [{k:v for k,v in p.items() if k not in ('html','headings','status','sha256')} for p in posts]
    (docs/'content-index.json').write_text(json.dumps(model,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    if posts:
        from datetime import datetime,timezone
        from email.utils import format_datetime
        feed=ET.parse(docs/'feed.xml');channel=feed.getroot().find('channel')
        for post in posts:
            item=ET.SubElement(channel,'item')
            for key,value in [('title',post['title']),('link','https://buguh.github.io/course-notes/'+post['href']),('description',post['summary'])]:ET.SubElement(item,key).text=value
            ET.SubElement(item,'guid',isPermaLink='false').text='urn:buguh:post:'+post['id']
            if post.get('published'):ET.SubElement(item,'pubDate').text=format_datetime(datetime.fromisoformat(post['published']).replace(tzinfo=timezone.utc))
        feed.write(docs/'feed.xml',encoding='utf8',xml_declaration=True)
