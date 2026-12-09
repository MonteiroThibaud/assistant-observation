# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Thibaud Monteiro
# 1.0.1 : audit du calendrier du mois aux cinq formats d'écran, en mode jour et en mode rouge : erreurs JavaScript, défilement horizontal,
# onglets sur une seule ligne et dans l'écran, alignement vertical des éléments d'une même rangée (même règle que audit_alignement_boites.py ;
# la barre du titre du mois est comparée à celle de la nuit, validée à l'encre par audit_alignement_encre.py),
# captures de chaque onglet et de la fiche d'un essaim dans DOSSIER. Usage : python3 audit_calendrier.py SITE_INSTALLE DOSSIER
import sys,subprocess,time,datetime,shutil,os,json
from playwright.sync_api import sync_playwright
site,dos=sys.argv[1],sys.argv[2]; os.makedirs(dos,exist_ok=True)
d='/tmp/audit_cal'; shutil.rmtree(d,ignore_errors=True); shutil.copytree(site,d)
srv=subprocess.Popen([sys.executable,'-m','http.server','8864'],cwd=d,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(2)
ST="localStorage.setItem('activeLoc','\"sroanne\"');localStorage.setItem('issSites',JSON.stringify([{id:'sroanne',name:'Roanne',lat:46.0345,lon:4.072,kind:'commune',on:true,alt:280}]))"
ALIGN="""
(()=>{
  const out=[];
  const vis=e=>{const r=e.getBoundingClientRect(); const cs=getComputedStyle(e); return r.width>1&&r.height>1&&cs.visibility!=='hidden'&&cs.display!=='none'};
  const tcenter=e=>{ // centre vertical du texte (sinon de la boîte)
    const w=document.createTreeWalker(e,NodeFilter.SHOW_TEXT,{acceptNode:n=>n.textContent.trim()?NodeFilter.FILTER_ACCEPT:NodeFilter.FILTER_REJECT}); let n=w.nextNode(); if(!n){const r=e.getBoundingClientRect(); return [r.top+r.height/2,r.height,false]}
    const rg=document.createRange(); rg.selectNodeContents(n); const rs=[...rg.getClientRects()]; if(!rs.length){const r=e.getBoundingClientRect(); return [r.top+r.height/2,r.height,false]}
    const f=rs[0]; return [f.top+f.height/2,f.height,rs.length>1];
  };
  document.querySelectorAll('#cal *').forEach(c=>{
    if(!vis(c)) return; const cs=getComputedStyle(c);
    if(!(cs.display==='flex'||cs.display==='inline-flex')) return; if(cs.flexDirection!=='row'&&cs.flexDirection!=='row-reverse') return;
    const kids=[...c.children].filter(vis).filter(k=>(k.textContent||'').trim()||k.getBoundingClientRect().height<0.6*c.getBoundingClientRect().height);   // un décor sans texte étiré sur toute la hauteur (bande de couleur) n'est pas un élément à centrer if(kids.length<2) return;
    const info=kids.map(k=>{const t=tcenter(k); return {tag:k.tagName.toLowerCase()+(k.className&&typeof k.className==='string'?'.'+k.className.split(' ')[0]:''),centre:t[0],multi:t[2],texte:(k.textContent||'').trim().slice(0,22)}});
    if(info.some(i=>i.multi)) return;        // texte sur plusieurs lignes : l'alignement vertical n'a pas de sens
    const cs_=info.map(i=>i.centre); const dev=Math.max(...cs_)-Math.min(...cs_);
    const tops=kids.map(k=>k.getBoundingClientRect().top), hh=Math.max(...kids.map(k=>k.getBoundingClientRect().height)); if(Math.max(...tops)-Math.min(...tops)>0.7*hh+4 && cs.flexWrap!=='nowrap') return;   // rangée repliée sur plusieurs lignes
    if(dev>0.8){ const r=c.getBoundingClientRect(); out.push({conteneur:c.tagName.toLowerCase()+'.'+String(c.className).split(' ').join('.')+(c.id?'#'+c.id:''),ecart:+dev.toFixed(1),alignItems:cs.alignItems,enfants:info.map(i=>[i.tag,i.texte,+(i.centre-Math.min(...cs_)).toFixed(1)])}) }
  });
  return out;
})()
"""
FORMATS=[(411,850,2),(360,780,2),(320,568,2),(891,411,2),(1280,800,1)]
bilan=[]; total=0
try:
  with sync_playwright() as pw:
    b=pw.chromium.launch()
    for w,h,dpr in FORMATS:
      for mode in ('jour','rouge'):
        c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=dpr,timezone_id='Europe/Paris',locale='fr-FR',geolocation={'latitude':46.0345,'longitude':4.072},permissions=['geolocation'])
        pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.add_init_script(ST)
        pg.clock.install(time=datetime.datetime(2026,12,13,14,0,tzinfo=datetime.timezone(datetime.timedelta(hours=1)))); pg.goto('http://localhost:8864/index.html'); pg.wait_for_timeout(8000)
        if mode=='rouge': pg.evaluate("document.getElementById('redBtn').click()"); pg.wait_for_timeout(400)
        ref=pg.evaluate(ALIGN.replace("#cal *","#sky > .nightbar")); ref=ref[0]['ecart'] if ref else 0
        pg.click('#calOpen'); pg.wait_for_selector('.calcell'); pg.wait_for_timeout(300)
        for onglet in ('mois','lc','lune','ef','fiche'):
            if onglet=='fiche': pg.click('.efbande[data-code=GEM]'); pg.wait_for_timeout(1200)
            else: pg.click('.caltabs [data-cal='+onglet+']'); pg.wait_for_timeout(1500)
            pb=[]
            if pg.evaluate("document.getElementById('sky').getBoundingClientRect().height>0"): pb.append('la vue de la nuit reste affichée sous le calendrier')
            if pg.evaluate("document.documentElement.scrollWidth>document.documentElement.clientWidth+1"): pb.append('défilement horizontal')
            t=pg.evaluate("""()=>{const box=document.querySelector('.caltabs').getBoundingClientRect(); return [...document.querySelectorAll('.caltabs .chip')].map(b=>{const r=document.createRange(); r.selectNodeContents(b); const q=b.getBoundingClientRect(); return {n:r.getClientRects().length, dehors:q.right>box.right+0.5||q.left<box.left-0.5, t:b.textContent}})}""")
            for x in t:
                if x['n']>1: pb.append('onglet « %s » sur deux lignes'%x['t'])
                if x['dehors']: pb.append('onglet « %s » hors de la rangée'%x['t'])
            al=pg.evaluate(ALIGN)
            for x in al:
                if x['conteneur'].startswith('div.nightbar') and abs(x['ecart']-ref)<=0.3: continue   # même écart que la barre de titre de la nuit, validée à l'encre (audit_alignement_encre.py)
                pb.append('rangée mal centrée %s (%.1f px)'%(x['conteneur'][:60],x['ecart']))
            nom='%s-%dx%d-%s'%(onglet,w,h,mode); pg.evaluate("document.getElementById('cal').scrollIntoView({block:'start'})"); pg.wait_for_timeout(200)
            pg.screenshot(path=os.path.join(dos,nom+'.png'),full_page=True)
            if pb: bilan.append((nom,pb))
            total+=1
        if errs: bilan.append(('%dx%d-%s'%(w,h,mode),['erreurs JavaScript : '+'; '.join(errs[:2])]))
        c.close()
    b.close()
finally: srv.terminate()
print('vues auditées :',total)
for nom,pb in bilan: print(' ',nom,':',' | '.join(pb))
print('RÉSULTAT :','aucun défaut' if not bilan else '%d vue(s) à revoir'%len(bilan))
