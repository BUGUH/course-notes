"""Source-bound figure views that reuse a document's existing PDF payload."""
from html import escape
import math
import re


def validate(figures,row):
    assert len({f['key'] for f in figures})==len(figures)
    for f in figures:
        assert re.fullmatch(r'[a-z][a-z0-9-]{0,39}',f['key'])
        assert f['pdf_url']==row['url'] and f['pdf_sha256']==row['sha256']
        assert f['source_sha256']==row['typeset_source_sha256']
        assert re.fullmatch(r'(?:previews/[0-9a-f]{20}|files/[0-9a-f]{64})\.pdf',f['pdf_url'])
        assert type(f['page']) is int and 1<=f['page']<=row['pages']==f['pdf_pages']
        assert all(type(v) is int and 1<=v<=4096 for v in (f['width'],f['height']))
        assert f['width']*f['height']<=16_000_000
        assert len(f['crop'])==4 and len(f['page_size'])==2
        assert all(type(v) in (int,float) and math.isfinite(v) for v in f['crop']+f['page_size'])
        x0,y0,x1,y1=f['crop'];w,h=f['page_size']
        assert 0<=x0<x1<=w and 0<=y0<y1<=h
        assert abs((x1-x0)/(y1-y0)-f['width']/f['height'])<.0001
        assert type(f.get('zoomable',False)) is bool
        if 'display_width_em' in f:
            value=f['display_width_em']
            assert type(value) in (int,float) and math.isfinite(value) and 0<value<=64
        if f.get('kind','raster') in ('raster','embedded_image'):
            assert re.fullmatch(r'[0-9a-f]{64}',f['source_image_sha256'])
            if f.get('kind')=='embedded_image':
                assert re.fullmatch(r'[0-9a-f]{64}',f['source_image_rgb_sha256'])
                assert re.fullmatch(r'files/[0-9a-f]{64}\.(?:png|jpg)',f['original_url'])
                assert re.fullmatch(r'[a-z][a-z0-9-]*(?: [a-z][a-z0-9-]*)*',f['original_class'])
                assert f['original_url'].split('/')[-1].split('.')[0]==f['source_image_sha256']
                if 'encoded_image_offset' in f:
                    assert type(f['encoded_image_offset']) is int and f['encoded_image_offset']>=0
                    assert type(f['encoded_image_bytes']) is int and f['encoded_image_bytes']>0
                    assert f['encoded_image_mime']=='image/jpeg'
                    if 'encoded_image_sha256' in f:
                        assert re.fullmatch(r'[0-9a-f]{64}',f['encoded_image_sha256'])
        else:
            assert f['kind']=='vector_page'
            assert re.fullmatch(r'[0-9a-f]{64}',f['source_tikz_sha256'])
            assert re.fullmatch(r'[0-9a-f]{64}',f['source_pdf_page_content_sha256'])
            assert f['source_graph_math_blocks']>=0 and f['source_vector_commands']>0


def figure_html(f):
    number=lambda v:format(v,'.14g')
    crop=','.join(map(number,f['crop']))
    uri='../'+f['pdf_url'];page=str(f['page'])
    display_width=(' style="width:'+number(f['display_width_em'])+'em;max-width:100%;height:auto"') if 'display_width_em' in f else ''
    if f.get('kind')=='embedded_image':
        encoded=('data-encoded-offset="'+str(f['encoded_image_offset'])+'" data-encoded-length="'+str(f['encoded_image_bytes'])+'" ') if 'encoded_image_offset' in f else ''
        if 'encoded_image_sha256' in f:
            encoded+='data-encoded-sha256="'+f['encoded_image_sha256']+'" '
        result=(f'<span class="source-pdf-figure" data-figure="{escape(f["key"],quote=True)}" data-embedded-image="true" '+
            f'data-pdf="{escape(uri,quote=True)}" data-pdf-sha256="{f["pdf_sha256"]}" data-pdf-pages="{f["pdf_pages"]}" '+
            f'data-pdf-page="{page}" data-pdf-crop="{crop}" data-source-image-sha256="{f["source_image_sha256"]}" '+
            f'data-source-image-rgb="{f["source_image_rgb_sha256"]}" '+encoded+'>'+
            f'<canvas class="{escape(f["original_class"],quote=True)}" data-original-img-src="../{f["original_url"]}" '+
            f'width="{f["width"]}" height="{f["height"]}"'+display_width+' role="img" aria-label="原图"></canvas>'+
            '<span class="source-figure-caption"><span class="source-figure-status" role="status">正在载入原图。</span> '+
            f'<a href="{escape(uri,quote=True)}#page={page}">打开原图所在PDF页</a></span></span>')
        if f.get('zoomable'):
            result=result.replace('data-embedded-image="true" ',
                'data-embedded-image="true" data-figure-zoomable="true" data-figure-title="'+escape(f.get('original_title','原图'),quote=True)+'" ')
            result=result.replace(f'<a href="{escape(uri,quote=True)}#page={page}">',
                '<button class="source-figure-zoom" type="button" disabled>放大原图</button> '+f'<a href="{escape(uri,quote=True)}#page={page}">')
        return result
    title=('data-figure-title="'+escape(f.get('original_title','原图'),quote=True)+'" ') if f.get('zoomable') else ''
    zoom='<button class="source-figure-zoom" type="button" disabled>放大原图</button> ' if f.get('zoomable') else ''
    return (f'<span class="source-pdf-figure" data-figure="{escape(f["key"],quote=True)}" '+title+
        f'data-pdf="{escape(uri,quote=True)}" data-pdf-sha256="{f["pdf_sha256"]}" '
        f'data-pdf-pages="{f["pdf_pages"]}" data-pdf-page="{page}" data-pdf-crop="{crop}">'
        f'<canvas width="{f["width"]}" height="{f["height"]}"'+display_width+' role="img" aria-label="原图">原图可在PDF中查看。</canvas>'
        '<span class="source-figure-caption"><span class="source-figure-status" role="status">正在载入原图。</span> '+
        zoom+f'<a href="{escape(uri,quote=True)}#page={page}">打开原图所在PDF页</a></span></span>')


def verify_fragment(html,figures,row):
    validate(figures,row)
    assert html.count('class="source-pdf-figure"')==len(figures)
    for f in figures:assert html.count(figure_html(f))==1
