# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Thibaud Monteiro
# 1.0.1 : calendrier du mois, onglet Phase lunaire (Roanne, décembre 2026 ; phases et apsides recoupées avec Astronomy Engine en Python).
# Usage : python3 test_calendrier_phase_lunaire.py SITE_INSTALLE
import sys,subprocess,time,datetime,shutil
from playwright.sync_api import sync_playwright
d='/tmp/test_pl'; shutil.rmtree(d,ignore_errors=True); shutil.copytree(sys.argv[1],d)
srv=subprocess.Popen([sys.executable,'-m','http.server','8860'],cwd=d,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(2)
ST="localStorage.setItem('activeLoc','\"sroanne\"');localStorage.setItem('issSites',JSON.stringify([{id:'sroanne',name:'Roanne',lat:46.0345,lon:4.072,kind:'commune',on:true,alt:280}]))"
ok=True
def v(nom,c):
    global ok; ok&=bool(c); print('OK   ' if c else 'ÉCHEC',nom)
try:
  with sync_playwright() as pw:
    b=pw.chromium.launch()
    for w,h in ((411,850),(320,568)):
        c=b.new_context(viewport={'width':w,'height':h},timezone_id='Europe/Paris',locale='fr-FR',geolocation={'latitude':46.0345,'longitude':4.072},permissions=['geolocation'])
        pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.add_init_script(ST)
        pg.clock.install(time=datetime.datetime(2026,12,13,14,0,tzinfo=datetime.timezone(datetime.timedelta(hours=1)))); pg.goto('http://localhost:8860/index.html'); pg.wait_for_timeout(8000)
        pg.click('#calOpen'); pg.wait_for_selector('.calcell'); pg.click('.caltabs [data-cal=lune]'); pg.wait_for_selector('.callune'); pg.wait_for_timeout(300)
        t=pg.evaluate("document.getElementById('calBody').innerText.replace(/\\s+/g,' ')")
        cel=lambda j: pg.evaluate("j=>document.querySelector('.callune[data-nuit=\"'+j+'\"]').outerHTML",j)
        if w==411:
            v('31 nuits, onglet Phase lunaire actif',pg.evaluate("document.querySelectorAll('.callune').length")==31 and pg.evaluate("document.querySelector('.caltabs [data-cal=lune]').getAttribute('aria-pressed')")=='true')
            v('éclairement à 22 h (13 : 20 %, 23 : 100 %)','20 %' in cel(13) and '100 %' in cel(23))
            v('phases principales cerclées (8, 16, 23, 30) et pas les autres',all('calphase' in cel(j) for j in (8,16,23,30)) and 'calphase' not in cel(13))
            v('frise des phases (cases du lever au lever)','NL mar. 8 01:52 (le 9)' in t and 'PQ mer. 16 06:43 (le 17)' in t and 'PL mer. 23 02:28 (le 24)' in t and 'DQ mer. 30 20:00' in t)
            v('apogée et périgée','Apogée jeu. 10 · 07:44 (le 11) 406 407 km' in t and 'Périgée jeu. 24 · 09:32 356 641 km' in t)
            v('pleine Lune proche du périgée','7 h avant le périgée : diamètre apparent de 33,5′' in t)
            pg.click('.callune[data-nuit="23"]'); pg.wait_for_timeout(2500)
            pass
        if w==411:
            pg.click('.tabbar [data-tab=det]'); pg.wait_for_timeout(1000)
            v('Détail planète : bouton « Phases lunaires » sur la fiche de la Lune seulement',pg.evaluate("!!document.querySelector('#list .planet[data-k=moon] .detcal')&&!document.querySelector('#list .planet:not([data-k=moon]) .detcal')"))
            pg.click('#list .planet[data-k=moon] .detcal'); pg.wait_for_timeout(1200)
            v('Détail planète : le bouton ouvre la vue mois sur Phases lunaires',pg.evaluate("document.querySelector('.caltabs [aria-pressed=true]').dataset.cal")=='lune' and not pg.evaluate("document.getElementById('cal').hidden"))
            pg.click('.callune[data-nuit="23"]'); pg.wait_for_timeout(2500)
            v('toucher une nuit ouvre la carte de la Lune à cette date',not pg.evaluate("document.getElementById('tab-moon').hidden") and pg.evaluate("document.getElementById('date').value")=='2026-12-23')
        else:
            v('320 points : pas de défilement horizontal',pg.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth"))
        v('aucune erreur JavaScript (%d points)'%w,not errs); c.close()
    b.close()
finally: srv.terminate()
print('RÉSULTAT :','tout est conforme' if ok else 'ÉCHECS'); sys.exit(0 if ok else 1)
