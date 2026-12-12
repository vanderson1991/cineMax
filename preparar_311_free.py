#!/usr/bin/env python3
"""CineMax 3.1.1: catalogo gratuito, sem alterar o motor de video."""
import json, re, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
MARK='window.CINE_CATALOGO = '
# Obras já cadastradas com fonte aberta ou publicação oficial identificada.
APPROVED={24,25,26,27,28,29,36,37,38,40,48,200,201,202,203}
NEW=[
 (200,'Love Kills',2026,'Terror · Ação · Vampiros · Longa · Português','Uma jovem vampira conhece um garçom no centro de São Paulo.','kfrz_DYAMg4','O2 Play / Filmland Internacional. Filme completo publicado pela distribuidora em 26/08/2026.'),
 (201,'A Percepção do Medo',None,'Terror · Ação · Longa · Português','Marcus enfrenta uma crise existencial e suas consequências.','Zy3AJxjhE2g','O2 Play / Infravermelho Filmes. Filme completo publicado em 15/10/2026; obra anterior a 2026.'),
 (202,'Um Estado de Liberdade',2016,'Ação · Guerra · Drama · Longa · Dublado','Um desertor lidera uma resistência durante a Guerra Civil Americana.','mZAac2S1tWc','Filmelier TV BR. Filme completo dublado, com Matthew McConaughey, publicado no canal oficial.'),
 (203,'Lukas',2018,'Ação · Suspense · Longa · Dublado','Um segurança é recrutado para investigar uma rede criminosa enquanto tenta proteger sua filha.','pZrmKxrB3UI','Adrenalina Pura TV BR. Filme completo dublado com Jean-Claude Van Damme, publicado no canal oficial.')]

def swap(s,a,b):
    if s.count(a)!=1: raise ValueError('Trecho incompatível: '+a[:100])
    return s.replace(a,b,1)

def patch_html(s):
    if 'function cineFreeAllowed(id)' in s:return s
    s=swap(s,'catalogo.js?v=310','catalogo.js?v=311')
    s=swap(s,"APP_VERSION='3.1'","APP_VERSION='3.1.1'")
    s=s.replace('>v3.1</div>','>v3.1.1</div>')
    s=swap(s,'<span class="nav-link focusable" data-cat="descobrir" tabindex="0">HERÓIS +</span>','')
    start=s.index('function discoveryRows(){'); end=s.index('function currentRows(){',start)
    s=s[:start]+"function discoveryRows(){return [];}\nfunction visibleTitle(id){return hasMedia(id);}\n"+s[end:]
    s=swap(s,'function hasMedia(id){var it=catalog[id];', '''function cineFreeAllowed(id){var it=catalog[id];return !!(it&&it.freeVerified===true&&!it.discovery&&!it.external);}
function hasMedia(id){if(!cineFreeAllowed(id))return false;var it=catalog[id];''')
    s=swap(s,'if(!catalog[id])return;\n      var c=catalog[id];','if(!hasMedia(id))return;\n      var c=catalog[id];')
    s=swap(s,'function openDetail(id){\n  var it=catalog[id];','function openDetail(id){\n  if(!hasMedia(id)){toast("Sem fonte gratuita confirmada.");return;}\n  var it=catalog[id];')
    s=swap(s,'function playVideo(id,epIndex){\n  var it=catalog[id];','function playVideo(id,epIndex){\n  if(!hasMedia(id)){toast("Sem fonte gratuita confirmada.");return;}\n  var it=catalog[id];')
    # Defesa adicional: remover rotas para guias e plataformas não autorizadas.
    s=re.sub(r'  if\(it&&it\.discovery\)\{[^\n]*\}\n','',s,count=1)
    s=swap(s,"  if(it.external){var tab=window.open(url,'_blank');if(!tab){location.href=url;}return;}","  if(it.external||it.discovery){toast('Sem fonte gratuita confirmada.');return;}")
    s=swap(s,"(c.discovery?(c.freeHint?'GRÁTIS?':'ONDE ASSISTIR'):(c.external?'OFICIAL':'PLAYER'))","'GRÁTIS'")
    s=swap(s,"it.discovery?'Onde assistir no Brasil':(it.external?'Abrir plataforma oficial':'▶ Assistir')","'▶ Assistir grátis'")
    s=s.replace("{title:'Cinema gratuito • plataformas oficiais',items:ids(function(it){return it.external;})},","")
    # Priorizar novos longas na página inicial sem modificar reprodução.
    s=swap(s,"return [{title:'Continuar assistindo',items:resume},","return [{title:'Continuar assistindo',items:resume},{title:'Longas gratuitos • filmes completos',items:ids(function(it){return it.liveAction&&/Longa/i.test(it.meta||'');})},")
    return s

def main():
    cat=ROOT/'catalogo.js'; page=ROOT/'index.html'; ver=ROOT/'version.json'
    v=json.loads(ver.read_text(encoding='utf-8'))
    if v.get('version') not in ('3.1','3.1.1'):raise SystemExit('Versão esperada 3.1. Nenhuma alteração feita.')
    html=patch_html(page.read_text(encoding='utf-8'))
    prefix,body=cat.read_text(encoding='utf-8').split(MARK,1)
    data=json.loads(body.strip().rstrip(';')); by={x['id']:x for x in data}
    if len(by)!=len(data):raise ValueError('IDs duplicados')
    for i,t,y,meta,desc,vid,credit in NEW:
        url='https://www.youtube.com/watch?v='+vid
        old=by.get(i)
        if old and old['t']!=t:raise ValueError('ID em uso: '+str(i))
        item=dict(id=i,t=t,cat='Filmes',meta=meta+((' · '+str(y)) if y else ''),desc=desc,url=url,img='https://i.ytimg.com/vi/'+vid+'/hqdefault.jpg',external=False,liveAction=True,sourcePage=url,credit=credit+' Reprodução pelo player oficial YouTube; anúncios, região e incorporação sujeitos à plataforma.')
        if y:item['year']=y
        if old:data[data.index(old)]=item
        else:data.append(item)
    # Não remover fichas/IDs: favoritos antigos permanecem salvos, mas ocultos.
    for it in data:
        it['freeVerified']=it['id'] in APPROVED and not it.get('discovery') and not it.get('external')
    active=[x for x in data if x['freeVerified']]
    v.update(version='3.1.1',note='CineMax FREE: somente fontes gratuitas selecionadas, sem guias pagos; player preservado.')
    for p,s in ((cat,prefix+MARK+json.dumps(data,ensure_ascii=False,indent=2)+';\n'),(page,html),(ver,json.dumps(v,ensure_ascii=False,indent=2)+'\n')):
        tmp=p.with_name(p.name+'.tmp');tmp.write_text(s,encoding='utf-8');tmp.replace(p)
    print('Títulos gratuitos selecionados:',len(active),'| Fichas ocultas:',len(data)-len(active))
    print('4 longas de canais oficiais cadastrados. Player de vídeo preservado.')
    print('Teste na TV: disponibilidade, anúncios e permissão de incorporação podem variar.')
if __name__=='__main__': main()
