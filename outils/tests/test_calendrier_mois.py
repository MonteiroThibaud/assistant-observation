# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Thibaud Monteiro
# 1.0.1 : vue « Calendrier du mois », onglet Mois (Roanne ; décembre 2026 et août 2027). Usage : python3 test_calendrier_mois.py SITE_INSTALLE
import sys,subprocess,time,datetime,shutil
from playwright.sync_api import sync_playwright
d='/tmp/test_calendrier'; shutil.rmtree(d,ignore_errors=True); shutil.copytree(sys.argv[1],d)
srv=subprocess.Popen([sys.executable,'-m','http.server','8856'],cwd=d,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(2)
ST="localStorage.setItem('activeLoc','\"sroanne\"');localStorage.setItem('issSites',JSON.stringify([{id:'sroanne',name:'Roanne',lat:46.0345,lon:4.072,kind:'commune',on:true,alt:280}]))"
ok=True
def v(nom,c):
    global ok; ok&=bool(c); print('OK   ' if c else 'ÉCHEC',nom)
try:
  with sync_playwright() as pw:
    b=pw.chromium.launch()
    def ouvre(dt,tz):
        c=b.new_context(viewport={'width':411,'height':850},timezone_id='Europe/Paris',locale='fr-FR',geolocation={'latitude':46.0345,'longitude':4.072},permissions=['geolocation'])
        pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.add_init_script(ST)
        pg.clock.install(time=datetime.datetime(*dt,tzinfo=datetime.timezone(datetime.timedelta(hours=tz)))); pg.goto('http://localhost:8856/index.html'); pg.wait_for_timeout(8000)
        pg.click('#calOpen'); pg.wait_for_selector('.calcell'); pg.wait_for_timeout(300); return pg,errs
    pg,errs=ouvre((2026,12,13,21,0),1)
    cell=lambda j: pg.evaluate("j=>document.querySelector('.calcell[data-nuit=\"'+j+'\"]').outerHTML",j)
    liste=pg.evaluate("[...document.querySelectorAll('#calBody .events li')].map(l=>l.textContent)")
    v('titre et 31 nuits',pg.evaluate("document.getElementById('calTitle').textContent")=='décembre 2026' and pg.evaluate("document.querySelectorAll('.calcell').length")==31)
    v('onglet Mois actif',pg.evaluate("document.querySelector('.caltabs [data-cal=mois]').getAttribute('aria-pressed')")=='true')
    v('nuit choisie (13) entourée','calcell sel' in cell(13))
    v('pic des Géminides (14 à 05:52, avant l’aube) dans la case du 13','Gémin.' in cell(13) and any(x.startswith('dim. 13 · 05:52 (le 14) Pic des Géminides (THZ 120)') for x in liste))
    v('apogée (11 à 07:44, avant le lever : case du 10), périgée (24 à 09:32, après le lever : case du 24)','>A<' in cell(10) and '>P<' in cell(24))
    v('solstice le 21',any('Solstice d’hiver' in x and '21:50' in x for x in liste))
    v('rapprochement Lune–Jupiter le 27 (vu de Roanne, Jupiter levé : 4,2° à 22:12, comme la page de la nuit)',any('Lune et Jupiter à 4,2°' in x and '22:12' in x for x in liste) and 'circle cx="12.5"' in cell(27))
    v('jauge de nuit noire plus longue le 11 que le 24',pg.evaluate("parseFloat(document.querySelector('.calcell[data-nuit=\"11\"] .caljauge i').style.width)>parseFloat(document.querySelector('.calcell[data-nuit=\"24\"] .caljauge i').style.width)"))
    pg.clock.fast_forward(6*60*1000); pg.wait_for_timeout(2500)   # rafraîchissement automatique de la page (toutes les 5 minutes)
    v('calendrier ouvert : après le rafraîchissement automatique, la vue de la nuit reste masquée',pg.evaluate("document.getElementById('sky').getBoundingClientRect().height===0&&!document.getElementById('cal').hidden"))
    pg.click('#calNext'); pg.wait_for_timeout(300); pg.wait_for_selector('.calcell'); v('mois suivant',pg.evaluate("document.getElementById('calTitle').textContent")=='janvier 2027')
    pg.click('#calPrev'); pg.wait_for_timeout(300); pg.wait_for_selector('.calcell')
    pg.click('.calcell[data-nuit="24"]'); pg.wait_for_timeout(2500)
    v('toucher une nuit ouvre cette nuit',pg.evaluate("document.getElementById('nightTitle').textContent")=='jeu. 24–25 déc.' and pg.evaluate("document.getElementById('cal').hidden"))
    v('aucune erreur JavaScript (décembre)',not errs)
    pg,errs=ouvre((2027,8,1,21,0),2)
    cell=lambda j: pg.evaluate("j=>document.querySelector('.calcell[data-nuit=\"'+j+'\"]').outerHTML",j)
    liste=pg.evaluate("[...document.querySelectorAll('#calBody .events li')].map(l=>l.textContent)")
    v('éclipse de Soleil (2 août 2027 à 11:01) dans la case du 2 (règle du lever du Soleil)','r="4.6"' in cell(2) and any('Éclipse partielle de Soleil' in x and '62 %' in x for x in liste))
    v('éclipse de Lune du 17 (09:13, après le lever du Soleil) grisée dans la case du 17','caldim' in cell(17) and any('invisible d’ici' in x for x in liste))
    v('pic des Perséides la nuit du 12','Perséi.' in cell(12))
    v('liste datée par case, date réelle entre parenthèses (Perséides le 13 à 00:34 : case du 12)',any(x.startswith('jeu. 12 · 00:34 (le 13) Pic des Perséides') for x in liste))
    v('aucune erreur JavaScript (août)',not errs)
    b.close()
finally: srv.terminate()
print('RÉSULTAT :','tout est conforme' if ok else 'ÉCHECS'); sys.exit(0 if ok else 1)
