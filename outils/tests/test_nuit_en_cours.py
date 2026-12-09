# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Thibaud Monteiro
# Règle générale : une nuit datée J va du lever du Soleil du jour J au lever du Soleil du jour J+1. Lieu : Roanne ; lever du Soleil le dimanche 29 novembre 2026
# à 08:02:38 (Astronomy Engine en Python). Vérifie la nuit affichée au démarrage dans chaque onglet, le passage automatique au lever du Soleil,
# « Maintenant » et la nuit encadrée dans le calendrier. Usage : python3 test_nuit_en_cours.py SITE_INSTALLE
import sys,subprocess,time,datetime,shutil
from playwright.sync_api import sync_playwright
d='/tmp/test_nuit'; shutil.rmtree(d,ignore_errors=True); shutil.copytree(sys.argv[1],d)
srv=subprocess.Popen([sys.executable,'-m','http.server','8873'],cwd=d,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(2)
ST="localStorage.setItem('activeLoc','\"sroanne\"');localStorage.setItem('issSites',JSON.stringify([{id:'sroanne',name:'Roanne',lat:46.0345,lon:4.072,kind:'commune',on:true,alt:280}]))"
TZ=datetime.timezone(datetime.timedelta(hours=1)); ok=True
def v(nom,c):
    global ok; ok&=bool(c); print('OK   ' if c else 'ÉCHEC',nom)
try:
  with sync_playwright() as pw:
    b=pw.chromium.launch()
    def ouvre(h,m,s=0):
        c=b.new_context(viewport={'width':411,'height':850},timezone_id='Europe/Paris',locale='fr-FR'); pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.add_init_script(ST)
        pg.clock.install(time=datetime.datetime(2026,11,29,h,m,s,tzinfo=TZ)); pg.goto('http://localhost:8873/index.html'); pg.wait_for_timeout(7000); return pg,errs
    titres=lambda pg: {k:pg.evaluate("i=>(document.getElementById(i)||{}).textContent||''",i) for k,i in (('sys','nightTitle'),('date','date'))}
    pg,errs=ouvre(10,0)
    t=titres(pg); v('dimanche 10 h : nuit du dimanche au lundi (Système solaire)',t['sys']=='dim. 29–30 nov.')
    v('date de l’application : 29 novembre',pg.evaluate("document.getElementById('date').value")=='2026-11-29')
    for tab,el in (('det','tab-det'),('deep','tab-deep'),('eye','tab-eye'),('moon','tab-moon')):
        pg.click('.tabbar [data-tab='+tab+']'); pg.wait_for_timeout(1200)
        v('dimanche 10 h, onglet '+tab+' : nuit du dimanche','dim. 29–30 nov.' in pg.evaluate("t=>document.getElementById(t).innerText",el))
    pg.click('.tabbar [data-tab=sys]'); pg.wait_for_timeout(500); pg.click('#calOpen'); pg.wait_for_selector('.calcell')
    v('calendrier : la case du 29 est encadrée',pg.evaluate("document.querySelector('.calcell.sel').dataset.nuit")=='29')
    v('aucune erreur JavaScript (10 h)',not errs)
    pg,errs=ouvre(6,0)
    v('dimanche 6 h (avant le lever) : encore la nuit du samedi au dimanche',titres(pg)['sys']=='sam. 28–29 nov.')
    pg,errs=ouvre(8,1,0)
    v('dimanche 8 h 01 (1 min 38 s avant le lever) : nuit du samedi',titres(pg)['sys']=='sam. 28–29 nov.')
    pg.clock.fast_forward(5*60*1000); pg.wait_for_timeout(1500)
    pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_timeout(1500)
    v('page restée ouverte : passage seul à la nuit du dimanche après le lever',titres(pg)['sys']=='dim. 29–30 nov.')
    v('aucune erreur JavaScript (8 h)',not errs)
    pg,errs=ouvre(10,0); pg.click('#prev2'); pg.wait_for_timeout(800); pg.click('.tabbar [data-tab=moon]'); pg.wait_for_timeout(1200); pg.click('#tab-moon .nowall'); pg.wait_for_timeout(1500)
    v('« Maintenant » (barre de date de l’onglet Lune) ramène à la nuit du dimanche',pg.evaluate("document.getElementById('date').value")=='2026-11-29')
    for tab in ('sys','det','deep','eye'):
        pg.click('.tabbar [data-tab='+tab+']'); pg.wait_for_timeout(600); pg.click('#tab-'+tab+' .nightbar [aria-label^="Nuit suivante"], #tab-'+tab+' .nightbar [aria-label^="Jour suivant"]'); pg.wait_for_timeout(600)
        pg.click('#tab-'+tab+' .nightbar .nowall'); pg.wait_for_timeout(900)
        v('« Maintenant » de l’onglet '+tab+' : nuit en cours et heure actuelle (bouton enfoncé)',pg.evaluate("document.getElementById('date').value")=='2026-11-29' and pg.evaluate("t=>document.querySelector('#tab-'+t+' .nowall').getAttribute('aria-pressed')",tab)=='true')
    v('anciens boutons « Maintenant » de l’oculaire et de la Lune retirés',not pg.evaluate("!!document.getElementById('eyeNow')||!!document.getElementById('mapNow')"))
    v('aucune erreur JavaScript (Maintenant)',not errs)
    b.close()
finally: srv.terminate()
print('RÉSULTAT :','tout est conforme' if ok else 'ÉCHECS'); sys.exit(0 if ok else 1)
