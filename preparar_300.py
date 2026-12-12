#!/usr/bin/env python3
"""Curated catalog; never scrapes protected commercial streams. Keep existing IDs and files."""
import json, re, sys, urllib.parse as u, urllib.request as r
from pathlib import Path
from html import escape
from preparar_fontes import video, cover
from preparar_296 import variants
ROOT=Path(__file__).resolve().parent
MARK='window.CINE_CATALOGO = '
WIKI='https://commons.wikimedia.org/wiki/'
CAT=ROOT/'catalogo.js'
# (id, title, year, meta, description, source, author/license, wiki filename or None)
MOVIES=[
(36,'Tears of Steel',2012,'Ação · Ficção científica · Curta · 12 min','Cientistas e combatentes tentam evitar uma catástrofe robótica.','https://studio.blender.org/projects/tears-of-steel/','Blender Foundation / Ian Hubert · CC BY 3.0 · https://creativecommons.org/licenses/by/3.0/',None),
(37,'SCP: 096',2020,'Terror · Suspense · Curta · 24 min','Uma investigação tenta esclarecer a fuga de uma criatura perigosa.',WIKI+'File:096_-_SCP_Short_Film.webm','MrKlay / Dark Math · CC BY-SA 3.0 conforme aviso do autor · https://creativecommons.org/licenses/by-sa/3.0/ · Fonte inclui legendas PT-BR.', '096 - SCP Short Film.webm'),
(38,'Payload',2012,'Aventura · Ficção científica · Curta · 18 min','Uma família luta pela sobrevivência em uma cidade distópica.',WIKI+'File:Payload.webm','Stu Willis · CC BY-SA 3.0 · https://creativecommons.org/licenses/by-sa/3.0/', 'Payload.webm'),
(39,'SCP: Containment Breach',2025,'Terror · Ficção científica · Projeto de curta · 12 min','Prévia narrativa de um projeto de longa, não é o longa completo.', 'https://www.youtube.com/watch?v=Fw4lLEfgQuo','Keter Labs / Zach Lona · CC BY-SA 3.0 declarado pelo autor · https://creativecommons.org/licenses/by-sa/3.0/ · Player oficial YouTube.',None),
(40,'Star Wreck: In the Pirkinning',2005,'Ação · Aventura · Longa · 103 min','Uma paródia espacial finlandesa com batalhas e humor.','https://www.youtube.com/watch?v=RHAPXlVq5lk','Samuli Torssonen / Timo Vuorensola · edição original não comercial e sem derivações CC BY-NC-ND 3.0 · https://creativecommons.org/licenses/by-nc-nd/3.0/ · YouTube.',None),
(41,'ONE OF ONE',2026,'Suspense · Mistério · Curta · 20 min','Um estilista conhece uma pessoa que o leva a questionar seus limites.','https://www.theindiefilmnetwork.com/movies/one-of-one','Dutch Boy House · Licença exclusiva à plataforma IFN; todos os direitos reservados. Assistir na fonte, não redistribuir.',None),
(42,'O Túnel',2011,'Terror · Suspense · Longa · 90 min','Uma equipe investiga túneis subterrâneos em Sydney.','https://watch.plex.tv/pt-BR/movie/the-tunnel-2011-1','Enzo Tedeschi / Julian Harvey · Acesso na plataforma Plex, disponibilidade regional variável.',None),
]

def get(url, limit=3_000_000, partial=False):
    req=r.Request(url,headers={'User-Agent':'CineCLT/3.0 (curated open film catalog)','Range':'bytes=0-127'} if partial else {'User-Agent':'CineCLT/3.0 (curated open film catalog)'})
    with r.urlopen(req,timeout=12) as res:
        b=res.read(128 if partial else limit+1)
        if not partial and len(b)>limit: raise ValueError('Resposta grande demais')
        return b

def media_ok(url):
    if not url.startswith('https://upload.wikimedia.org/') or not re.search(r'\.(mp4|webm)$',url,re.I):return False
    try:
        b=get(url,partial=True)
        return b[4:8]==b'ftyp' or b[:4]==b'\x1aE\xdf\xa3'
    except Exception:return False

def wiki_media(filename):
    api='https://commons.wikimedia.org/w/api.php?'+u.urlencode({'action':'query','format':'json','titles':'File:'+filename,'prop':'videoinfo','viprop':'url|derivatives','viurlwidth':640})
    info=next(iter(json.loads(get(api))['query']['pages'].values()))['videoinfo'][0]
    out={}
    for d in info.get('derivatives',[]):
        src=d.get('src',''); key=str(d.get('transcodekey',''))
        m=re.search(r'(240|360|480|720)p',key)
        h=int(m.group(1)) if m else int(d.get('height') or 0)
        if h not in (240,360,480,720):continue
        if h in out and not src.endswith('.mp4'):continue
        if media_ok(src):out[h]={'height':h,'url':src}
    return [out[h] for h in sorted(out)],info.get('thumburl')

def save_cover(url,slug):
    if not url or not url.startswith(('https://upload.wikimedia.org/','https://thumb.wikimedia.org/','https://i.ytimg.com/')):raise ValueError('Imagem não autorizada pela lista de fontes')
    b=get(url)
    ext='jpg' if b.startswith(b'\xff\xd8\xff') else 'png' if b.startswith(b'\x89PNG\r\n\x1a\n') else None
    if not ext: raise ValueError('Formato de imagem não reconhecido')
    path=ROOT/'capas'/('cinema-'+slug+'.'+ext);path.parent.mkdir(exist_ok=True)
    if not path.exists() or path.read_bytes()!=b:path.write_bytes(b)
    return 'capas/'+path.name

def fallback_cover(id,title):
    path=ROOT/'capas'/('cinema-'+str(id)+'.svg');path.parent.mkdir(exist_ok=True)
    lines=title.split(': '); text=''.join('<text x="180" y="%d" fill="#eee9ff" font-size="21" text-anchor="middle">%s</text>'%(238+i*28,escape(line)) for i,line in enumerate(lines))
    path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="360" height="500"><defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="#302050"/><stop offset="1" stop-color="#0b0d17"/></linearGradient></defs><rect width="360" height="500" rx="14" fill="url(#g)"/><path d="M30 175H330" stroke="#a78bfa" opacity=".6"/><text x="180" y="130" fill="#c4b5fd" font-size="17" text-anchor="middle">CINEMA INDEPENDENTE</text>'+text+'<text x="180" y="420" fill="#aaa4bb" font-size="14" text-anchor="middle">Imagem oficial indisponível</text></svg>',encoding='utf8')
    return 'capas/'+path.name

def main():
    prefix,body=CAT.read_text(encoding='utf8').split(MARK,1)
    data=json.loads(body.strip().rstrip(';')); by={x['id']:x for x in data}; count=0
    for id,title,year,meta,desc,source,credit,filename in MOVIES:
        old=by.get(id)
        if old and old.get('t')!=title:raise ValueError('ID ocupado: '+str(id))
        it=dict(old or dict(id=id,t=title,year=year,cat='Filmes',img=fallback_cover(id,title),url=source,external=True),meta=meta+' · '+str(year),desc=desc,credit=credit+' · Fonte: '+source,sourcePage=source,liveAction=True)
        if not old:data.append(it);by[id]=it
        else:data[data.index(old)]=it
        try:
            q=[]
            if id==36:
                v=video('Tears of Steel','Tears of Steel');q=variants(v)
                try:it['img']=cover(v,'tears-of-steel')
                except Exception as e:print('Capa:',title,e)
            elif filename:
                q,thumb=wiki_media(filename)
                try:it['img']=save_cover(thumb,str(id))
                except Exception as e:print('Capa:',title,e)
            elif id in (39,40):
                # Official embed; use thumbnail delivered by the official video platform.
                key=source.split('v=')[1];it['img']='https://i.ytimg.com/vi/'+key+'/hqdefault.jpg';it['external']=False
            if q:
                it['qualities']=q;it['url']=min(q,key=lambda x:(not x['url'].endswith('.mp4'),x['height']>480,abs(x['height']-360)))['url'];it['external']=False;count+=1
                print('PLAYER INTERNO:',title,', '.join(str(x['height'])+'p' for x in q))
            else:print('FONTE MANTIDA:',title, 'externa' if it.get('external') else 'player')
        except Exception as e:print('FONTE MANTIDA:',title,str(e))
    tmp=CAT.with_suffix('.tmp');tmp.write_text(prefix+MARK+json.dumps(data,ensure_ascii=False,indent=2)+';\n',encoding='utf8');tmp.replace(CAT)
    print('Fontes diretas com teste de cabeçalho:',count,'de 3; teste na TV ainda necessário.')
if __name__=='__main__':main()
