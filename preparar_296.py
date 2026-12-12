#!/usr/bin/env python3
"""Adds verified progressive variants to the *existing* 2.95 catalog, preserving local covers and IDs."""
import json, re, sys
from pathlib import Path
from preparar_fontes import video, local_url, get
ROOT=Path(__file__).resolve().parent
CAT=ROOT/'catalogo.js'
MARK='window.CINE_CATALOGO = '
NEW=[
 (33,'Timefall',2026,'Ficção científica · 67 min','Quatro pessoas enfrentam as consequências de manipular o tempo.','timefall-2026','https://vod-static.plex.tv/thumbnails/6af485da1e2fc7a70b8d17ae/fe364dd7-3a5c-4c40-9f91-c9273cce56f9/thumb2.jpg'),
 (34,'Vain',2025,'Terror · 71 min','Uma equipe que grava um documentário encontra pistas sobre uma jovem desaparecida.','vain-2025','https://metadata-static.plex.tv/3/gracenote/31b2c8653f5a119f58aa04ab0a03264d.jpg'),
 (35,'Simon Says',2025,'Terror · Suspense · 88 min','Um grupo é atraído para um castelo e fica preso em um jogo mortal.','simon-says-2025','https://metadata-static.plex.tv/b/gracenote/babb5cbcba6a886378a47c6e93d69027.jpg')]
from urllib.parse import quote

def variants(v):
    out={}
    for f in sorted(v.get('files') or [],key=lambda f: f.get('size') or 0):
        h=(f.get('resolution') or {}).get('id',0)
        if not isinstance(h,int) or h not in (144,240,360,480,720) or h in out: continue
        try:
            url=local_url(f['fileUrl'])
            if not url.split('?')[0].lower().endswith('.mp4'): continue
            b,ctype=get(url,range_header='bytes=0-127')
            if b[4:8]!=b'ftyp' or 'html' in ctype.lower(): continue
            out[h]={'height':h,'url':url}
        except Exception: continue
    return [out[h] for h in sorted(out)]

def main():
    text=CAT.read_text(encoding='utf-8'); prefix,body=text.split(MARK,1)
    data=json.loads(body.strip().rstrip(';')); by={it['id']:it for it in data}
    jobs=[(24,None,'Big Buck Bunny','Big Buck Bunny'),(25,None,'Sintel','Sintel'),(26,0,'Caminandes Llama Drama','Caminandes'),(26,1,'Caminandes Gran Dillama','Caminandes 2'),(26,2,'Caminandes Llamigos','Caminandes 3'),(27,None,'Charge','Charge'),(28,None,'Wing It','Wing It'),(29,None,'Singularity','Singularity')]
    count=0
    for id,ep,search,title in jobs:
        try:
            item=by[id]; entry=item if ep is None else item['episodes'][ep]
            v=video(search,title)
            if ep is not None and ['llama drama','gran dillama','llamigos'][ep] not in v.get('name','').lower(): raise ValueError('episódio não confirmado')
            q=variants(v)
            if not q: raise ValueError('nenhuma variante verificada')
            entry['qualities']=q; count+=1
            print(search+': '+', '.join(str(x['height'])+'p' for x in q),flush=True)
        except Exception as e: print('Fonte anterior mantida:',search,e,flush=True)
    for id,name,year,meta,desc,slug,cover in NEW:
        url='https://watch.plex.tv/pt-BR/movie/'+slug
        if id in by:
            if by[id].get('url')!=url: raise ValueError('ID em uso: '+str(id))
            continue
        data.append(dict(id=id,t=name,cat='Filmes',year=year,meta=meta+' · '+str(year)+' · Plex',desc=desc,img='https://images.plex.tv/photo?scale=1&size=large-1920&url='+quote(cover,safe=''),url=url,external=True,credit='Disponibilidade gratuita e idioma variam por país. Reprodução na plataforma Plex, com anúncios e conforme suas condições.'))
    tmp=CAT.with_suffix('.tmp');tmp.write_text(prefix+MARK+json.dumps(data,ensure_ascii=False,indent=2)+';\n',encoding='utf-8');tmp.replace(CAT)
    print('Títulos com qualidades verificadas:',count,'de',len(jobs))
    print('3 longas de 2025/2026 cadastrados como plataformas externas. Capas remotas, sujeitas a disponibilidade.')
    if count==0: print('AVISO: nenhuma qualidade alternativa verificada; não espere melhora automática no buffer.')
    return 0
if __name__=='__main__':sys.exit(main())
