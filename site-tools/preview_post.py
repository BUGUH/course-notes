"""Preview a local Markdown draft with the website's article renderer."""
from pathlib import Path
from datetime import date
from html import escape
from urllib.parse import urlsplit
import argparse,functools,http.server,json,re,shutil,threading
from blog_content import ROOT,markdown,render_post_page
from render_pages import document

DRAFTS=ROOT.parent/'writing-drafts'
PUBLIC_URL='https://buguh.github.io/course-notes/'
ASSETS=('style.css','library.css','preferences.js','reader.js')

def draft_paths(slug):
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',slug):
        raise ValueError('草稿名只使用小写字母、数字与短横线')
    parent=DRAFTS.resolve();draft=(parent/slug).resolve();output=(draft/'preview').resolve()
    if not parent.is_relative_to(ROOT.parent.resolve()) or parent.is_relative_to(ROOT.resolve()):
        raise ValueError('草稿目录必须位于网站构建目录之外')
    if not draft.is_relative_to(parent) or not output.is_relative_to(draft):
        raise ValueError('草稿或预览目录指向了其他位置')
    for name in ('article.md','metadata.json'):
        if not (draft/name).resolve().is_relative_to(draft):
            raise ValueError('草稿文件指向了其他位置')
    return draft,output

def build_preview(slug):
    draft,output=draft_paths(slug)
    metadata=json.loads((draft/'metadata.json').read_text('utf8'))
    if metadata.get('slug',slug)!=slug:raise ValueError('草稿名与元数据中的 slug 不一致')
    post={key:metadata.get(key,default) for key,default in [('title',''),('type','文章'),('section','文章'),('summary',''),('published',None),('updated',None),('tags',[])]}
    for key in ('title','type','section','summary'):
        if not isinstance(post[key],str):raise ValueError(key+' 必须是文字')
    if not post['title'].strip():raise ValueError('请先填写文章标题')
    if not isinstance(post['tags'],list) or not all(isinstance(t,str)for t in post['tags']):raise ValueError('tags 必须是文字列表')
    for key in ('published','updated'):
        if post[key]:date.fromisoformat(post[key])
    text=(draft/'article.md').read_text('utf8')
    post['html'],post['headings']=markdown(text)
    def private_document(title,body,root='',article=False):
        notice='<p role="note" class="draft-preview">本地草稿预览 · 未发布 <button type="button" onclick="location.reload()">刷新预览</button></p>'
        empty='<p class="draft-empty">正文还是空的。编辑 article.md 后刷新预览。</p>' if not text.strip()else ''
        page=document(title+' · 草稿预览',notice+body+empty,root,article)
        page=page.replace('</head>','<meta name="robots" content="noindex,nofollow"><style>.draft-preview{padding:1em;border:1px solid var(--line);border-radius:.5rem;color:var(--muted)}.draft-preview button{margin-inline-start:.7em;min-height:44px}.draft-empty{color:var(--muted)}</style></head>')
        for name in ('index.html','posts.html','courses.html','about.html','archive.html','feed.xml'):
            page=page.replace('href="../'+name,'href="'+PUBLIC_URL+name)
        return page
    rendered=render_post_page(post,private_document)
    target=(output/'posts'/(slug+'.html')).resolve()
    if not target.is_relative_to(output):raise ValueError('预览输出指向了其他位置')
    target.parent.mkdir(parents=True,exist_ok=True)
    for name in ASSETS:
        source=ROOT/'docs'/name;destination=(output/name).resolve()
        if not destination.is_relative_to(output):raise ValueError('预览样式指向了其他位置')
        if not destination.exists()or destination.read_bytes()!=source.read_bytes():shutil.copyfile(source,destination)
    temporary=target.with_suffix('.tmp')
    if not temporary.resolve().is_relative_to(output):raise ValueError('预览临时文件指向了其他位置')
    temporary.write_text(rendered,encoding='utf8');temporary.replace(target)
    return output,target

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('slug');parser.add_argument('--serve',action='store_true',help='仅在本机打开预览；编辑后刷新即可重建')
    parser.add_argument('--port',type=int,default=0,help='本机端口，默认自动选择')
    args=parser.parse_args()
    if not 0<=args.port<=65535:parser.error('端口必须在 0 到 65535 之间')
    try:output,target=build_preview(args.slug)
    except (OSError,ValueError,TypeError)as error:parser.error(str(error))
    if not args.serve:
        print(target);return
    route='/posts/'+args.slug+'.html';lock=threading.Lock()
    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*unused):pass
        def end_headers(self):
            self.send_header('Cache-Control','no-store');super().end_headers()
        def do_GET(self):
            path=urlsplit(self.path).path
            if path=='/':
                self.send_response(302);self.send_header('Location',route);self.end_headers();return
            if path==route:
                try:
                    with lock:build_preview(args.slug)
                except (OSError,ValueError,TypeError)as error:
                    self.send_response(400);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers()
                    self.wfile.write(('<!doctype html><meta charset="utf-8"><h1>草稿暂时无法预览</h1><p>'+escape(str(error))+'</p><p>修正后刷新即可。</p>').encode('utf8'));return
            super().do_GET()
    with http.server.ThreadingHTTPServer(('127.0.0.1',args.port),functools.partial(Handler,directory=str(output)))as server:
        print('本地草稿预览（未发布）：http://127.0.0.1:'+str(server.server_port)+route,flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass

if __name__=='__main__':main()
