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
        for page in discovery[rid]['pages']:
            # Whitespace has never affected matching. Collapse PDF layout spaces once at build time.
            text=re.sub(r'\s+',' ',page['text']).strip()
            pages.append(dict(page=page['page'],text=text))
        groups[row['course']].append(dict(id=rid,sha256=row['sha256'],pdf_reader=not bool(row.get('web_reading')),
            page_anchors=sorted(set(fragments.get(rid,{}).get('page_anchors',[])+[a['page'] for a in meta.get(rid,{}).get('chapter_aliases',[])])),
            pages=pages,chapters=[dict(title=c['name'],href='articles/'+c['slug']+'.html') for c in chapters.get(rid,[])]))
    out=docs/'search';out.mkdir(exist_ok=True)
    for course,records in sorted(groups.items()):
        data=compact(records);digest=hashlib.sha256(data).hexdigest();name=digest+'.json';(out/name).write_bytes(data)
        manifest['courses'].append(dict(course=course,subject=subjects.get(course,'应用与专题'),url='search/'+name,sha256=digest,bytes=len(data),ids=[r['id'] for r in records]))
    (docs/'search-index.json').write_bytes(compact(manifest))
def write_site_map(docs,rows,books):
    origin='https://buguh.github.io/course-notes/'
    routes=['index.html','courses.html','series.html','categories.html','tags.html','archive.html']
    routes+=['articles/'+r['id']+'.html' for r in rows]
    routes+=['series/'+b['id']+'.html' for b in books]
    routes+=['articles/'+c['slug']+'.html' for b in books for c in b['chapters']]
    root=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for route in routes:ET.SubElement(ET.SubElement(root,'url'),'loc').text=origin+route
    (docs/'sitemap.xml').write_bytes(ET.tostring(root,encoding='utf8',xml_declaration=True))
    (docs/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+origin+'sitemap.xml\n',encoding='utf8')
