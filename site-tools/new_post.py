"""Create a local prose draft, outside every public build input."""
from pathlib import Path
import argparse,json,re
p=argparse.ArgumentParser(description=__doc__);p.add_argument('slug');p.add_argument('title');args=p.parse_args()
if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',args.slug):p.error('Use a lowercase ASCII slug with hyphens')
root=Path(__file__).resolve().parents[2]/'writing-drafts'/args.slug
root.mkdir(parents=True,exist_ok=False)
(root/'article.md').write_text('',encoding='utf8')
metadata=dict(id='post-'+args.slug,slug=args.slug,title=args.title,type='文章',section='文章',series=None,order=None,tags=[],summary='',published=None,updated=None,source='content/posts/'+args.slug+'.md',status='draft',sha256=None,downloads=[])
(root/'metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(root)
