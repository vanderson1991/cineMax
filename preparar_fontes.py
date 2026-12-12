#!/usr/bin/env python3
"""Refresh sources and film artwork from Blender Studio's public PeerTube instance.
No commercial stream extraction, downloads of videos, or credentials needed.
Run from repository root, before testing/publishing. Existing URLs are retained on failure.
"""
import json, re, sys, urllib.parse, urllib.request
from pathlib import Path

BASE = 'https://video.blender.org'
ROOT = Path(__file__).resolve().parent
CAT = ROOT / 'catalogo.js'
AGENT = 'CineCLT/2.95 (public open-film catalog)'

def get(url, limit=4_000_000, range_header=None):
    headers = {'User-Agent': AGENT}
    if range_header: headers['Range'] = range_header
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=12) as r:
        if range_header: return r.read(128), r.headers.get('Content-Type','')
        data = r.read(limit + 1)
        if len(data) > limit: raise ValueError('Resposta grande demais')
        return data, r.headers.get('Content-Type','')

def api(path): return json.loads(get(BASE + path)[0])
def local_url(url):
    u=urllib.parse.urljoin(BASE+'/',url)
    parsed=urllib.parse.urlparse(u)
    if parsed.scheme!='https' or parsed.hostname!='video.blender.org': raise ValueError('Fonte fora do servidor oficial')
    return u

def video(search, prefix):
    # Full video metadata, not search engine or third-party stream scraping.
    hits=api('/api/v1/search/videos?'+urllib.parse.urlencode({'search':search,'count':25}))['data']
    def norm(s): return re.sub(r'[^a-z0-9]+',' ',s.lower()).strip()
    for item in hits:
        ch=item.get('channel') or {}; acc=item.get('account') or {}
        if ch.get('displayName','').lower()!='blender open movies' or ch.get('host')!='video.blender.org' or acc.get('host')!='video.blender.org': continue
        title=norm(item.get('name',''))
        if not title.startswith(norm(prefix)): continue
        if any(x in title for x in ('trailer','teaser','making of','breakdown','preview')): continue
        return api('/api/v1/videos/'+str(item['uuid']))
    raise ValueError('Filme oficial não localizado')

def direct(v):
    files=[f for f in (v.get('files') or []) if f.get('fileUrl','').split('?')[0].lower().endswith('.mp4')]
    # Only progressive downloads, avoiding separate HLS audio/video tracks.
    def rank(f):
        h=(f.get('resolution') or {}).get('id',0)
        return (h>720,abs(h-480))
    for f in sorted(files,key=rank):
        try:
            url=local_url(f['fileUrl']); b,ctype=get(url,range_header='bytes=0-127')
            if b[4:8]==b'ftyp' and 'html' not in ctype.lower(): return url
        except Exception: continue
    raise ValueError('Nenhum MP4 progressivo do servidor oficial passou na verificação')

def cover(v,slug):
    url=local_url(v.get('previewPath') or v['thumbnailPath']); b,ctype=get(url)
    if b[:3]!=b'\xff\xd8\xff': raise ValueError('Imagem JPEG indisponível')
    path=ROOT/'capas'/('oficial-'+slug+'.jpg'); path.parent.mkdir(exist_ok=True); path.write_bytes(b)
    return 'capas/'+path.name

def main():
    data=json.loads(CAT.read_text().split('window.CINE_CATALOGO = ',1)[1].strip().rstrip(';'))
    by={x['id']:x for x in data}; ok=0; covers=0
    # Search strings refer to films shown on Blender Video's official channel.
    jobs=[(24,None,'Big Buck Bunny','Big Buck Bunny','big-buck-bunny'),(25,None,'Sintel','Sintel','sintel'),(26,0,'Caminandes Llama Drama','Caminandes','caminandes'),(26,1,'Caminandes Gran Dillama','Caminandes 2','caminandes-2'),(26,2,'Caminandes Llamigos','Caminandes 3','caminandes-3'),(27,None,'Charge','Charge','charge'),(28,None,'Wing It','Wing It','wing-it'),(29,None,'Singularity','Singularity','singularity')]
    for id,ep,search,prefix,slug in jobs:
        it=by[id]; dest=it if ep is None else it['episodes'][ep]
        try:
            v=video(search,prefix)
            # A generic prefix for the first Caminandes is insufficient; verify episode title.
            if ep==0 and 'llama drama' not in v.get('name','').lower(): raise ValueError('Episódio 1 não identificado com segurança')
            if ep==1 and 'gran dillama' not in v.get('name','').lower(): raise ValueError('Episódio 2 não identificado com segurança')
            if ep==2 and 'llamigos' not in v.get('name','').lower(): raise ValueError('Episódio 3 não identificado com segurança')
        except Exception as e:
            print('FONTE MANTIDA:',search,str(e)); continue
        try:
            dest['url']=direct(v); ok+=1; print('MP4 RESPONDEU:',search)
        except Exception as e: print('FONTE MANTIDA:',search,str(e))
        if ep is None or ep==0:
            try: it['img']=cover(v,slug); covers+=1; print('IMAGEM OFICIAL:',search)
            except Exception as e: print('CAPA MANTIDA:',search,str(e))
    # Keep all existing IDs and credit notices. Atomic rewrite.
    text='// Fontes autorizadas; IDs preservados.\nwindow.CINE_FONTES = {};\nwindow.CINE_CATALOGO = '+json.dumps(data,ensure_ascii=False,indent=2)+';\n'
    tmp=CAT.with_suffix('.tmp'); tmp.write_text(text,encoding='utf-8'); tmp.replace(CAT)
    print(f'RESUMO: {ok} MP4 responderam ao teste de rede; {covers} imagens oficiais salvas.')
    if not ok: print('AVISO: Nenhum MP4 novo confirmado. Não publique sem testar o player.')
    return 0 if ok else 2

if __name__=='__main__': sys.exit(main())
