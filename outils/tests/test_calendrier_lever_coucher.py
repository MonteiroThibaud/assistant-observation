# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Thibaud Monteiro
# 1.0.1 : calendrier du mois, onglet Lever-coucher (Roanne). Valeurs attendues recoupées avec Astronomy Engine en Python, observateur à 0 m comme dans
# l’application, heures tronquées à la minute (coucher de la Lune le 13 décembre 2026 : 21:03:02).
# Usage : python3 test_calendrier_lever_coucher.py SITE_INSTALLE
import sys,subprocess,time,datetime,shutil
from playwright.sync_api import sync_playwright
d='/tmp/test_lc'; shutil.rmtree(d,ignore_errors=True); shutil.copytree(sys.argv[1],d)
srv=subprocess.Popen([sys.executable,'-m','http.server','8858'],cwd=d,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(2)
ST="localStorage.setItem('activeLoc','\"sroanne\"');localStorage.setItem('issSites',JSON.stringify([{id:'sroanne',name:'Roanne',lat:46.0345,lon:4.072,kind:'commune',on:true,alt:280}]))"
ok=True
def v(nom,c):
    global ok; ok&=bool(c); print('OK   ' if c else 'ÉCHEC',nom)
try:
  with sync_playwright() as pw:
    b=pw.chromium.launch()
    def ouvre(dt,tz,w=411,h=850):
        c=b.new_context(viewport={'width':w,'height':h},timezone_id='Europe/Paris',locale='fr-FR',geolocation={'latitude':46.0345,'longitude':4.072},permissions=['geolocation'])
        pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.add_init_script(ST)
        pg.clock.install(time=datetime.datetime(*dt,tzinfo=datetime.timezone(datetime.timedelta(hours=tz)))); pg.goto('http://localhost:8858/index.html'); pg.wait_for_timeout(8000)
        pg.click('#calOpen'); pg.wait_for_selector('.calcell'); pg.click('.caltabs [data-cal=lc]'); pg.wait_for_selector('#calLCnuit .calcard'); pg.wait_for_timeout(300); return pg,errs
    pg,errs=ouvre((2026,12,13,14,0),1)
    t=pg.evaluate("document.getElementById('calLCnuit').innerText.replace(/\\s+/g,' ')")
    v('onglet Lever-coucher actif',pg.evaluate("document.querySelector('.caltabs [data-cal=lc]').getAttribute('aria-pressed')")=='true')
    v('nuit du 13 au 14 décembre par défaut','Nuit du dim. 13 au lun. 14' in t)
    v('coucher et lever du Soleil','Nuit 16:58 08:18' in t)
    v('crépuscules civil, nautique, astronomique','(−6°) 17:32 07:43' in t and '(−12°) 18:10 07:05' in t and '(−18°) 18:47 06:29' in t)
    v('lever et coucher de la Lune rapportés à la nuit','Lune (20 %) 11:27 dim. 13 21:03 dim. 13' in t)
    v('nuit noire sans Lune','Nuit sans Lune : 21:03–06:29 (9 h 26)' in t)
    v('graphique du mois (sélection) et nuit noire resserrée',pg.evaluate("!!document.getElementById('lcSel')") and 'échelle réduite' in pg.evaluate("document.querySelector('.callcsvg').textContent"))
    v('titre de la nuit sur la ligne « début / fin » (tableau resserré)',pg.evaluate("!!document.querySelector('#calLCnuit .lchead .lctitre')"))
    v('tableau de la nuit au-dessus du graphique',pg.evaluate("document.getElementById('calLCnuit').compareDocumentPosition(document.querySelector('.callcsvg'))&4"))
    pg.evaluate("document.querySelector('.callcsvg').scrollIntoView({block:'center'})"); pg.wait_for_timeout(200)
    bx=pg.query_selector('.callcsvg').bounding_box(); xv=lambda j: bx['x']+(26+(j-0.5)*318/31)/346*bx['width']
    pg.mouse.move(xv(13),bx['y']+bx['height']/2); pg.mouse.down(); pg.mouse.move(xv(24),bx['y']+bx['height']/2,steps=10); pg.mouse.up(); pg.wait_for_timeout(300)
    v('glisser le doigt sur le graphique change la nuit (13 → 24)',pg.evaluate("document.querySelector('#calLCnuit h3').textContent")=='Nuit du jeu. 24 au ven. 25')
    pg.click('#calBack'); pg.wait_for_timeout(300); pg.click('#calOpen'); pg.wait_for_selector('.calcell'); pg.wait_for_timeout(300)
    v('le bouton « Calendrier du mois » rouvre toujours l’onglet Mois',pg.evaluate("document.querySelector('.caltabs [data-cal=mois]').getAttribute('aria-pressed')")=='true')
    v('aucune erreur JavaScript (décembre)',not errs)
    pg,errs=ouvre((2027,6,20,14,0),2)
    t=pg.evaluate("document.getElementById('calLCnuit').innerText.replace(/\\s+/g,' ')")
    v('juin : Lune levée toute la nuit noire','Pas de nuit sans Lune (Lune levée)' in t and 'Lune (97 %) 23:05 dim. 20 07:47 lun. 21' in t)
    v('aucune erreur JavaScript (juin)',not errs)
    pg,errs=ouvre((2026,12,13,14,0),1,320,568)
    v('320 points : pas de défilement horizontal',pg.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth"))
    v('aucune erreur JavaScript (320 points)',not errs)
    b.close()
finally: srv.terminate()
print('RÉSULTAT :','tout est conforme' if ok else 'ÉCHECS'); sys.exit(0 if ok else 1)
