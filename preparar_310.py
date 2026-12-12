#!/usr/bin/env python3
"""Incremental discovery catalog; never inserts commercial movie streams."""
import json, os, re, textwrap, urllib.request, urllib.parse
from pathlib import Path
from html import escape
ROOT=Path(__file__).resolve().parent
MARK='window.CINE_CATALOGO = '
# ID, title, original title, year, franchise, genre, JustWatch BR slug, synopsis
MOVIES=[
(100,'Superman','Superman',2025,'DC','Ação · Aventura','superman-legacy','Clark Kent tenta conciliar sua vida humana com a responsabilidade de proteger o mundo.'),
(101,'Venom: A Última Rodada','Venom: The Last Dance',2024,'Marvel','Ação · Ficção científica','venom-3-2024','Eddie e seu simbionte enfrentam inimigos de dois mundos.'),
(102,'Vingadores: Ultimato','Avengers: Endgame',2019,'Marvel','Ação · Aventura','vingadores-endgame','Os heróis restantes se unem para tentar reverter uma tragédia universal.'),
(103,'Capitão América: Admirável Mundo Novo','Captain America: Brave New World',2025,'Marvel','Ação · Aventura','captain-america-new-world-order','Sam Wilson investiga uma conspiração internacional e enfrenta o Hulk Vermelho.'),
(104,'O Incrível Hulk','The Incredible Hulk',2008,'Marvel','Ação · Ficção científica','o-incrivel-hulk','Bruce Banner busca controlar sua transformação enquanto enfrenta um rival poderoso.'),
(105,'Thunderbolts* / Os Novos Vingadores','Thunderbolts*',2025,'Marvel','Ação · Aventura','thunderbolts','Um grupo de anti-heróis precisa cooperar em uma missão perigosa.'),
(106,'Quarteto Fantástico: Primeiros Passos','The Fantastic Four: First Steps',2025,'Marvel','Ação · Aventura','the-fantastic-four','Uma família de heróis protege a Terra de uma ameaça cósmica.'),
(107,'Kraven, o Caçador','Kraven the Hunter',2024,'Marvel','Ação · Aventura','kraven-o-cacador','Um caçador enfrenta seu passado e o legado de sua família.'),
(108,'Venom: Tempo de Carnificina','Venom: Let There Be Carnage',2021,'Marvel','Ação · Ficção científica','venom-let-there-be-carnage','Eddie Brock enfrenta um novo simbionte perigoso.'),
(109,'Os Vingadores','The Avengers',2012,'Marvel','Ação · Aventura','marvels-the-avengers','Heróis de diferentes origens se reúnem para defender a Terra.'),
(110,'Vingadores: Guerra Infinita','Avengers: Infinity War',2018,'Marvel','Ação · Aventura','vingadores-guerra-do-infinito','Os heróis enfrentam Thanos em uma batalha pelo destino do universo.'),
(111,'Hulk','Hulk',2003,'Marvel','Ação · Ficção científica','hulk','Um cientista descobre uma transformação extraordinária após um acidente.'),
(112,'Max Steel','Max Steel',2016,'Heróis','Ação · Aventura','max-steel','Um adolescente e um aliado alienígena descobrem poderes especiais.'),
(113,'Jurassic World: Recomeço','Jurassic World Rebirth',2025,'Cinema','Ação · Aventura','jurassic-world-4','Uma expedição científica busca material genético em uma região habitada por dinossauros.'),
(114,'Pânico 7','Scream 7',2026,'Cinema','Terror · Suspense','gritos-7','Uma nova ameaça de Ghostface coloca sobreviventes em perigo.'),
(115,'Projeto Hail Mary','Project Hail Mary',2026,'Cinema','Aventura · Ficção científica','projeto-hail-mary','Um astronauta precisa encontrar uma forma de salvar a humanidade.'),
(116,'Premonição 6: Laços de Sangue','Final Destination Bloodlines',2025,'Cinema','Terror · Suspense','o-ultimo-destino-6','Uma jovem tenta impedir que uma antiga tragédia alcance sua família.'),
(117,'Missão: Impossível — O Acerto Final','Mission: Impossible - The Final Reckoning',2025,'Cinema','Ação · Aventura','missao-impossivel-ajuste-de-contas-parte-dois','Ethan Hunt encara uma ameaça tecnológica de alcance global.')]

def swap(s,old,new):
    if old not in s: raise ValueError('Layout incompatível: '+old[:100])
    return s.replace(old,new,1)

def patch_html(s):
    s=re.sub(r'catalogo\.js\?v=(300|301|310)(?=")','catalogo.js?v=310',s)
    s=re.sub(r"APP_VERSION='(?:3\.0(?:\.1)?|3\.1)'","APP_VERSION='3.1'",s)
    s=re.sub(r'>v(?:3\.0(?:\.1)?|3\.1)</div>','>v3.1</div>',s)
    if 'function discoveryRows()' in s:return s
    s=swap(s,'function currentRows(){', '''function discoveryRows(){
  var d=catalog.filter(function(x){return x.discovery;}).sort(function(a,b){return (b.year||0)-(a.year||0);});
  function pick(test){return d.filter(test).map(function(x){return x.id;});}
  return [{title:'Marvel • onde assistir',items:pick(function(x){return x.franchise==='Marvel';})},
    {title:'DC e outros heróis • onde assistir',items:pick(function(x){return x.franchise==='DC'||x.franchise==='Heróis';})},
    {title:'Grandes lançamentos 2025–2026 • onde assistir',items:pick(function(x){return x.year>=2025;})},
    {title:'Ação, aventura e terror • onde assistir',items:pick(function(x){return x.franchise==='Cinema';})}].filter(function(r){return r.items.length;});
}
function visibleTitle(id){return !!(catalog[id]&&(catalog[id].discovery||hasMedia(id)));}
function currentRows(){
  if(activeCat==='descobrir')return discoveryRows();''')
    s=swap(s,"{title:'Player interno • todos os títulos',items:ids(function(it){return !it.external;})}].filter(function(r){return r.items.length;});","{title:'Player interno • todos os títulos',items:ids(function(it){return !it.external;})}].filter(function(r){return r.items.length;}).concat(discoveryRows());")
    s=s.replace('.filter(hasMedia);return [{title:', '.filter(visibleTitle);return [{title:')
    s=swap(s,'<span class="nav-link focusable" data-cat="series" tabindex="0">SÉRIES</span>','<span class="nav-link focusable" data-cat="series" tabindex="0">SÉRIES</span><span class="nav-link focusable" data-cat="descobrir" tabindex="0">HERÓIS +</span>')
    s=swap(s,"(c.external?'OFICIAL':'PLAYER')","(c.discovery?(c.freeHint?'GRÁTIS?':'ONDE ASSISTIR'):(c.external?'OFICIAL':'PLAYER'))")
    s=swap(s,"S('btnDetailPlay').textContent=it.external?'Abrir plataforma oficial':'▶ Assistir';","S('btnDetailPlay').textContent=it.discovery?'Onde assistir no Brasil':(it.external?'Abrir plataforma oficial':'▶ Assistir');")
    s=swap(s,"  if(!validUrl(url)){toast('Nenhuma fonte de vídeo cadastrada para este título.');return;}","  if(it&&it.discovery){if(validUrl(it.watchPage)&&/^https:\\/\\/www\\.justwatch\\.com\\/br\\/filme\\/[a-z0-9-]+$/.test(it.watchPage)){location.href=it.watchPage;}else{toast('Guia indisponível.');}return;}\n  if(!validUrl(url)){toast('Nenhuma fonte de vídeo cadastrada para este título.');return;}")
    s=swap(s,"||/^https:\\/\\/images\\.plex\\.tv\\/photo\\?", "||/^https:\\/\\/image\\.tmdb\\.org\\/t\\/p\\/w342\\/[A-Za-z0-9_-]+\\.(jpg|png)$/.test(it.img)||/^https:\\/\\/images\\.plex\\.tv\\/photo\\?")
    s=swap(s,'<div id="versionTag">v3.1</div>','<div id="versionTag">v3.1</div><div style="position:absolute;bottom:8px;left:16px;font-size:10px;color:#b4adc5;pointer-events:none">Guia: JustWatch · Capas opcionais: TMDB</div>')
    return s

def tile(i,title,year,franchise):
    p=ROOT/'capas'/('descobrir-%s.svg'%i);p.parent.mkdir(exist_ok=True)
    color={'Marvel':'#e34b56','DC':'#42a5ff','Heróis':'#36c9be','Cinema':'#ac83ff'}[franchise]
    lines=textwrap.wrap(title,width=20,break_long_words=False)
    ts=''.join('<text x="180" y="%s" text-anchor="middle" font-size="25" font-weight="bold" fill="#ffffff">%s</text>'%(225+k*30,escape(l)) for k,l in enumerate(lines))
    p.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="360" height="520" viewBox="0 0 360 520"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#241a3b"/><stop offset="1" stop-color="#080b13"/></linearGradient></defs><rect width="360" height="520" fill="url(#g)"/><rect x="12" y="12" width="336" height="496" rx="18" fill="none" stroke="'+color+'" stroke-width="2"/><path d="M38 154L322 94M38 179L322 119" stroke="'+color+'" opacity=".3" stroke-width="3"/><text x="180" y="80" font-size="18" text-anchor="middle" fill="'+color+'">'+escape(franchise.upper())+' · '+str(year)+'</text>'+ts+'<text x="180" y="445" text-anchor="middle" font-size="15" fill="#c9c5d5">ONDE ASSISTIR</text><text x="180" y="473" text-anchor="middle" font-size="12" fill="#a9a3bc">Cartão editorial • sem pôster oficial</text></svg>',encoding='utf-8')
    return 'capas/'+p.name

def tmdb_poster(original,year,token):
    q=urllib.parse.urlencode({'query':original,'year':year,'language':'pt-BR','include_adult':'false'})
    req=urllib.request.Request('https://api.themoviedb.org/3/search/movie?'+q,headers={'Authorization':'Bearer '+token,'Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=10) as f: data=json.load(f)
    norm=lambda s:re.sub(r'[^a-z0-9]','',s.lower())
    match=[x for x in data.get('results',[]) if norm(x.get('original_title',''))==norm(original) and x.get('release_date','')[:4]==str(year)]
    if len(match)!=1:return None
    path=match[0].get('poster_path') or ''
    if re.fullmatch(r'/[A-Za-z0-9_-]+\.(jpg|png)',path):return 'https://image.tmdb.org/t/p/w342'+path
    return None

def main():
    cat=ROOT/'catalogo.js'; page=ROOT/'index.html'; ver=ROOT/'version.json'
    v=json.loads(ver.read_text(encoding='utf-8'))
    if v.get('version') not in ('3.0','3.0.1','3.1'):raise SystemExit('Base esperada: 3.0, 3.0.1 ou 3.1. Nenhuma alteração feita.')
    html=patch_html(page.read_text(encoding='utf-8'))
    prefix,body=cat.read_text(encoding='utf-8').split(MARK,1); data=json.loads(body.strip().rstrip(';'))
    ids={x['id']:x for x in data}
    if len(ids)!=len(data):raise ValueError('IDs duplicados na base.')
    for i,t,*_ in MOVIES:
        if i in ids and (not ids[i].get('discovery') or ids[i]['t']!=t):raise ValueError('ID ocupado: '+str(i))
    token=os.environ.get('TMDB_TOKEN','').strip(); posters=0
    for i,t,original,y,brand,genre,slug,desc in MOVIES:
        old=ids.get(i,{}); img=old.get('img') or tile(i,t,y,brand)
        if token:
            try:
                poster=tmdb_poster(original,y,token)
                if poster:img=poster
            except Exception as e:print('Capa não obtida:',t,type(e).__name__)
        tm=img.startswith('https://image.tmdb.org/')
        if tm:posters+=1
        hint=' Opção gratuita com anúncios relatada no Runtime; confirme no guia.' if i==112 else ''
        item=dict(id=i,t=t,cat='Filmes',year=y,franchise=brand,meta=genre+' · '+str(y)+' · Guia de disponibilidade',desc=desc+' Não é uma fonte de vídeo interna.'+hint,img=img,discovery=True,freeHint=i==112,watchPage='https://www.justwatch.com/br/filme/'+slug,credit='Disponibilidade no Brasil: JustWatch. Pode exigir assinatura, aluguel ou compra. Nenhum filme completo foi incorporado.'+(' Imagem: TMDB. This product uses the TMDB API but is not endorsed or certified by TMDB.' if tm else ''))
        if old:data[data.index(old)]=item
        else:data.append(item)
    v.update(version='3.1',note='Catálogo de descoberta Marvel, DC e lançamentos; player 3.0 preservado.')
    for p,s in [(cat,prefix+MARK+json.dumps(data,ensure_ascii=False,indent=2)+';\n'),(page,html),(ver,json.dumps(v,ensure_ascii=False,indent=2)+'\n')]:
        tmp=p.with_name(p.name+'.tmp');tmp.write_text(s,encoding='utf-8');tmp.replace(p)
    print('18 filmes no guia; pôsteres TMDB:',posters,'de 18. Player original preservado.')
    if not token:print('Sem TMDB_TOKEN: cartões editoriais temporários. Nenhuma chave gravada.')
if __name__=='__main__':main()
