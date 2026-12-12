#!/usr/bin/env python3
"""Atualização incremental CineMax FREE; não modifica a lógica do player."""
import argparse, json, os, re, sys, urllib.request, urllib.parse, urllib.error, unicodedata
from pathlib import Path
from datetime import date
ROOT = Path(__file__).resolve().parent
MARK = 'window.CINE_CATALOGO = '
CHANNELS = {'UCWFovw8iyHBezTmaEWEV0RA': 'Adrenalina Pura TV BR'}
HANDLES = ['@filmeliertvbr', '@o2play']
SEED = [
 {'t':'Os Mercenários 2','year':2012,'genre':'Ação · Aventura','desc':'Uma equipe de mercenários enfrenta um novo inimigo. Com Sylvester Stallone, Jason Statham e Bruce Willis.','vid':'jBUaAHxS9NQ'},
 {'t':'6 Balas','year':2012,'genre':'Ação · Suspense','desc':'Um ex-mercenário ajuda a encontrar uma jovem sequestrada. Com Jean-Claude Van Damme.','vid':'2mvqfmLagfc'}]

def load():
 p=ROOT/'catalogo.js'; prefix, body=p.read_text(encoding='utf-8').split(MARK,1)
 return prefix,json.loads(body.strip().rstrip(';'))

def save(p, s):
 p=ROOT/p; t=p.with_suffix(p.suffix+'.tmp'); t.write_text(s,encoding='utf-8'); t.replace(p)

def api(resource, **params):
 key=os.environ.get('YOUTUBE_API_KEY','').strip()
 if not key: raise ValueError('Configure YOUTUBE_API_KEY apenas no terminal.')
 params['key']=key
 url='https://www.googleapis.com/youtube/v3/'+resource+'?'+urllib.parse.urlencode(params)
 try:
  with urllib.request.urlopen(url,timeout=25) as f: return json.load(f)
 except urllib.error.HTTPError as e: raise RuntimeError('YouTube API: HTTP '+str(e.code)) from None
 except (OSError, ValueError): raise RuntimeError('Falha de rede/API YouTube.') from None

def minutes(duration):
 m=re.fullmatch(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?',duration or '')
 if not m:return 0
 h,mi,s=(int(x or 0) for x in m.groups()); return h*60+mi+s/60

def norm(s):
 return ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(c)!='Mn')

def allowed(v, channels):
 sn=v.get('snippet',{}); st=v.get('status',{}); cd=v.get('contentDetails',{}); rr=cd.get('regionRestriction',{})
 title=norm(sn.get('title',''))
 return (sn.get('channelId') in channels and st.get('privacyStatus')=='public' and st.get('embeddable') is True and sn.get('liveBroadcastContent','none')=='none' and minutes(cd.get('duration'))>=60 and 'BR' not in rr.get('blocked',[]) and ('allowed' not in rr or 'BR' in rr['allowed']) and ('completo' in title or 'completa' in title) and not re.search(r'\b(trailer|teaser|react|resumo|episodio|compilacao|ao vivo)\b',title))

def video_id(it):
 try:
  u=urllib.parse.urlparse(it.get('url','')); return urllib.parse.parse_qs(u.query).get('v',[''])[0] if u.hostname in ('youtube.com','www.youtube.com','m.youtube.com') else ''
 except (TypeError,ValueError):return ''

def insert(data, rows):
 ids={it['id'] for it in data}; vids={video_id(it) for it in data}; count=0
 for row in rows:
  vid=row['vid'];
  if not re.fullmatch(r'[\w-]{11}',vid,re.ASCII): raise ValueError('ID inválido')
  if vid in vids:continue
  i=next(k for k in range(320,1000000) if k not in ids); ids.add(i); vids.add(vid)
  url='https://www.youtube.com/watch?v='+vid
  meta=row['genre']+' · Longa · '+row.get('language','Dublado')+' · '+str(row['year'])
  data.append(dict(id=i,t=row['t'],year=row['year'],cat='Filmes',meta=meta,desc=row['desc'],url=url,img='https://i.ytimg.com/vi/'+vid+'/hqdefault.jpg',external=False,discovery=False,liveAction=True,freeVerified=True,sourcePage=url,credit=row.get('channel','Adrenalina Pura TV BR')+' · Filme completo no player oficial YouTube; sujeito a anúncios e restrições.'))
  count+=1
 return count

def discover():
 # Apenas canais oficiais; outros handles exigem revisão do vínculo com distribuidora.
 channels=dict(CHANNELS)
 candidates=[]
 for cid in channels:
  r=api('channels',part='contentDetails',id=cid).get('items',[])
  if not r:continue
  uploads=r[0]['contentDetails']['relatedPlaylists']['uploads']
  for page in range(2):
   args=dict(part='contentDetails',playlistId=uploads,maxResults=50)
   if page:args['pageToken']=token
   pl=api('playlistItems',**args)
   vids=[x['contentDetails']['videoId'] for x in pl.get('items',[])];
   if vids:
    for v in api('videos',part='snippet,status,contentDetails',id=','.join(vids)).get('items',[]):
     if not allowed(v,channels):continue
     sn=v['snippet']; candidates.append(dict(vid=v['id'],titulo_publicado=sn['title'],canal=channels[cid],minutos=round(minutes(v['contentDetails']['duration'])),publicado=sn['publishedAt'],url='https://www.youtube.com/watch?v='+v['id'],observacao='Revisar título, ano real do filme, gênero, idioma e autorização antes de cadastrar.'))
   token=pl.get('nextPageToken');
   if not token:break
 _,data=load(); existing={video_id(x) for x in data}
 candidates=[x for x in candidates if x['vid'] not in existing]
 candidates.sort(key=lambda x:x['publicado'],reverse=True)
 save('candidatos_320.json',json.dumps(candidates,ensure_ascii=False,indent=2)+'\n'); print('Candidatos para revisão:',len(candidates))
 print('Nenhum candidato publicado automaticamente. Arquivo: candidatos_320.json')

def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--buscar',action='store_true'); args=ap.parse_args()
 if args.buscar:discover();return
 p=ROOT/'version.json'; v=json.loads(p.read_text(encoding='utf-8')); version=v.get('version')
 if version not in ('3.1.1','3.2'):raise SystemExit('Esperada versão FREE 3.1.1 ou 3.2; nada alterado.')
 html=(ROOT/'index.html').read_text(encoding='utf-8'); prefix,data=load()
 if 'function cineFreeAllowed(id)' not in html:raise SystemExit('Filtro FREE ausente; nada alterado.')
 if version=='3.1.1':
  for a,b in [('catalogo.js?v=311','catalogo.js?v=320'),("APP_VERSION='3.1.1'","APP_VERSION='3.2'"),('>v3.1.1</div>','>v3.2</div>')]:
   if a not in html:raise SystemExit('Layout incompatível: '+a)
   html=html.replace(a,b,1)
 count=insert(data,SEED)
 # A seleção automática é apenas de candidatos; não publicar conteúdo não revisado.
 v.update(version='3.2',note='CineMax FREE: longas de distribuidora oficial e busca de candidatos; player preservado.')
 save('catalogo.js',prefix+MARK+json.dumps(data,ensure_ascii=False,indent=2)+';\n');save('index.html',html);save('version.json',json.dumps(v,ensure_ascii=False,indent=2)+'\n')
 print('Novos longas:',count,'| Títulos gratuitos:',sum(x.get('freeVerified') is True for x in data));print('CINEMAX 3.2 PREPARADO — player preservado')
if __name__=='__main__':
 try:main()
 except (ValueError,RuntimeError,KeyError,OSError) as e: sys.exit(str(e))
