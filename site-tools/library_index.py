"""One taxonomy and a versioned, course-sharded search contract for the static site.

The public catalogue is the allowlist. Only its already reviewed text is indexed.
Do not index filesystem directories or private source material here.
"""
from pathlib import Path
from collections import defaultdict
import hashlib,json,re
import xml.etree.ElementTree as ET
CONFIG=json.loads(Path(__file__).with_name('site_config.json').read_text('utf8'))
SUBJECTS=CONFIG['subjects']
subjects={course:subject for subject,courses in SUBJECTS.items() for course in courses}
if len(subjects)!=sum(len(courses) for courses in SUBJECTS.values()):raise ValueError('Duplicate course taxonomy')
def compact(value):return json.dumps(value,ensure_ascii=False,separators=(',',':')).encode('utf8')
def build_search(docs,rows,discovery,fragments,meta,books):
    groups=defaultdict(list);chapters={book['id']:book['chapters'] for book in books}
    manifest=dict(schema=2,courses=[],documents=len(rows),chapters=sum(len(b['chapters']) for b in books))
    for row in rows:
        rid=row['id'];pages=[]
        if row.get('web_reading'):
            # Search the exact approved web body, including its TeX annotations.
            pages=body_sections((docs/row['web_reading']).read_text('utf8'))
        else:
            pages=[dict(page=p['page'],text=re.sub(r'\s+',' ',p['text']).strip()) for p in discovery[rid]['pages']]
        groups[row['course']].append(dict(id=rid,sha256=row['sha256'],pdf_reader=not bool(row.get('web_reading')),
            page_anchors=sorted(set(fragments.get(rid,{}).get('page_anchors',[])+[a['page'] for a in meta.get(rid,{}).get('chapter_aliases',[])])),
            pages=pages,chapters=[dict(title=c['name'],href='articles/'+c['slug']+'.html') for c in chapters.get(rid,[])]))
    from blog_content import load_posts
    for post in load_posts():
        groups[post['section']].append(dict(id=post['id'],sha256=post['sha256'],pdf_reader=False,page_anchors=[],pages=body_sections(post['html']),chapters=[]))
        manifest['documents']+=1
    out=docs/'search';out.mkdir(exist_ok=True)
    for course,records in sorted(groups.items()):
        data=compact(records);digest=hashlib.sha256(data).hexdigest();name=digest+'.json';(out/name).write_bytes(data)
        manifest['courses'].append(dict(course=course,subject=subjects.get(course,'应用与专题'),url='search/'+name,sha256=digest,bytes=len(data),ids=[r['id'] for r in records]))
    (docs/'search-index.json').write_bytes(compact(manifest))
def write_site_map(docs,rows,books):
    origin='https://buguh.github.io/course-notes/'
    routes=['index.html','posts.html','about.html','courses.html','series.html','categories.html','tags.html','archive.html']
    routes+=['articles/'+r['id']+'.html' for r in rows]
    routes+=['series/'+b['id']+'.html' for b in books]
    routes+=['articles/'+c['slug']+'.html' for b in books for c in b['chapters']]
    from blog_content import load_posts
    routes += [p['href'] for p in load_posts()]
    root=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for route in routes:ET.SubElement(ET.SubElement(root,'url'),'loc').text=origin+route
    (docs/'sitemap.xml').write_bytes(ET.tostring(root,encoding='utf8',xml_declaration=True))
    (docs/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+origin+'sitemap.xml\n',encoding='utf8')


from html.parser import HTMLParser
class BodySections(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.sections=[];self.parts=[];self.anchor='main';self.label='正文';self.heading=None;self.page=None;self.ignored_depth=0;self.clean_excerpt=False;self.display_parts=[];self.annotation_depth=0;self.heading_caption_only=False
    def flush(self):
        text=re.sub(r'\s+',' ',' '.join(self.parts)).strip()
        if text:
            section=dict(anchor=self.anchor,label=self.label,page=self.page,text=text)
            if self.clean_excerpt:section['display_text']=re.sub(r'\s+',' ',' '.join(self.display_parts)).strip()
            self.sections.append(section)
        self.parts=[];self.display_parts=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        void=tag in ('area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr')
        if self.ignored_depth:
            if not void:self.ignored_depth+=1
            return
        if attrs.get('data-search-ignore')=='true':
            if attrs.get('id','').startswith('page-'):
                try:self.page=int(attrs['id'][5:])
                except ValueError:pass
            if not void:self.ignored_depth=1
            return
        if attrs.get('data-search-clean')=='true':self.clean_excerpt=True
        if self.clean_excerpt and tag=='annotation':self.annotation_depth+=1
        if tag in ('h1','h2','h3','h4','h5','h6') and attrs.get('id'):
            self.flush();self.anchor=attrs['id'];self.heading=[];self.heading_caption_only=attrs.get('data-search-caption')=='true'
        if attrs.get('id','').startswith('page-'):
            try:self.page=int(attrs['id'][5:])
            except ValueError:pass
        if tag=='img' and attrs.get('alt'):self.parts.append(attrs['alt'])
    def handle_data(self,data):
        if self.ignored_depth:return
        if self.heading is None or not self.heading_caption_only:self.parts.append(data)
        if self.clean_excerpt and not self.annotation_depth and self.heading is None:self.display_parts.append(data)
        if self.heading is not None:self.heading.append(data)
    def handle_endtag(self,tag):
        if self.ignored_depth:
            self.ignored_depth-=1
            return
        if self.clean_excerpt and tag=='annotation':self.annotation_depth-=1
        if tag in ('h1','h2','h3','h4','h5','h6') and self.heading is not None:
            self.label=''.join(self.heading).strip();self.heading=None;self.heading_caption_only=False

def body_sections(html):
    parser=BodySections();parser.feed(html);parser.flush();return parser.sections
