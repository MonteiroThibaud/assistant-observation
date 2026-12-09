# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Thibaud Monteiro
# 1.0.1 : mode « explications allégées » du calendrier du mois (choix validés par l'utilisateur) : textes affichés et masqués dans chaque onglet et dans la fiche d'un essaim.
# Usage : python3 test_calendrier_allege.py SITE_INSTALLE
import sys,subprocess,time,datetime,shutil
from playwright.sync_api import sync_playwright
d='/tmp/test_allege'; shutil.rmtree(d,ignore_errors=True); shutil.copytree(sys.argv[1],d)
srv=subprocess.Popen([sys.executable,'-m','http.server','8882'],cwd=d,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(2)
ST="localStorage.setItem('activeLoc','\"sroanne\"');localStorage.setItem('issSites',JSON.stringify([{id:'sroanne',name:'Roanne',lat:46.0345,lon:4.072,kind:'commune',on:true,alt:280}]))"
ok_global=[]
TXT=lambda pg: pg.evaluate("document.getElementById('calBody').innerText.replace(/\\s+/g,' ')")
try:
  with sync_playwright() as pw:
    b=pw.chromium.launch(); c=b.new_context(viewport={'width':411,'height':850},timezone_id='Europe/Paris',locale='fr-FR'); pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.add_init_script(ST)
    pg.clock.install(time=datetime.datetime(2026,12,13,14,0,tzinfo=datetime.timezone(datetime.timedelta(hours=1)))); pg.goto('http://localhost:8882/index.html'); pg.wait_for_timeout(7000)
    pg.click('#calOpen'); pg.wait_for_selector('.calcell')
    for mode in ('détaillé','allégé'):
        if mode=='allégé': pg.evaluate("document.documentElement.dataset.detail='light'")
        res={}
        pg.click('.caltabs [data-cal=mois]'); pg.wait_for_timeout(800); t=TXT(pg); res['Mois : aide']='Chaque case va du lever' in t; res['Mois : légende']='heures de nuit noire sans Lune' in t; res['Mois : liste']='Pic des Géminides' in t
        pg.click('.caltabs [data-cal=lc]'); pg.wait_for_timeout(1200); t=TXT(pg); res['LC : aide']='Fais glisser le doigt' in t; res['LC : tableau']='Nuit sans Lune : 21:03–' in t; res['LC : légende']='crépuscule civil' in t
        pg.click('.caltabs [data-cal=lune]'); pg.wait_for_timeout(1000); t=TXT(pg); res['Phases : à 22 h']='Aspect et éclairement de la Lune à 22 h' in t; res['Phases : aide']='Touche une nuit pour ouvrir la carte' in t; res['Phases : périgée']='7 h avant le périgée' in t
        pg.click('.caltabs [data-cal=ef]'); pg.wait_for_timeout(1200); t=TXT(pg); res['EF : couleur fixe']='couleur fixe par essaim' in t; res['EF : invisibles']='2 essaims invisibles' in t; res['EF : aide']='Touche une bande' in t; res['EF : THZ défini']='taux horaire zénithal, nombre' in t; res['EF : cartes']='Conditions bonnes' in t
        pg.click('.efbande[data-code=GEM]'); pg.wait_for_timeout(1500); t=TXT(pg); res['Fiche : vue']='Vue vers l’est, dim. 13 à 23 h' in t; res['Fiche : 40–50°']='Regarde à 40–50° du radiant' in t; res['Fiche : traînées']='Les traînées semblent' in t; res['Fiche : formule']='Taux attendu : estimation' in t; res['Fiche : tableau']='THZ au pic 120' in t
        MASQ={'Mois : aide','LC : aide','Phases : aide','EF : couleur fixe','EF : aide','EF : THZ défini','Fiche : traînées','Fiche : formule'}
        for k,v in res.items():
            attendu = not (mode=='allégé' and k in MASQ)
            v_ok = v==attendu; ok_global.append(v_ok); print('OK   ' if v_ok else 'ÉCHEC', mode, k, 'affiché' if v else 'masqué')
        pg.click('.caltabs [data-cal=mois]'); pg.wait_for_timeout(500)
    ok_global.append(not errs); print('OK   ' if not errs else 'ÉCHEC','aucune erreur JavaScript'); b.close()
finally: srv.terminate()
print('RÉSULTAT :','tout est conforme' if all(ok_global) else 'ÉCHECS'); sys.exit(0 if all(ok_global) else 1)
