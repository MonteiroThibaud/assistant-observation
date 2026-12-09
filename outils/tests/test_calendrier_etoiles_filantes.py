# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Thibaud Monteiro
# 1.0.1 : calendrier du mois, onglet Étoiles filantes et fiche d'un essaim (Roanne ; décembre 2026 et août 2027).
# Valeurs recoupées : pics (Astronomy Engine en Python à partir des longitudes solaires de Stellarium), constellation du radiant (A.Constellation en Python).
# Usage : python3 test_calendrier_etoiles_filantes.py SITE_INSTALLE
import sys,subprocess,time,datetime,shutil
from playwright.sync_api import sync_playwright
d='/tmp/test_ef'; shutil.rmtree(d,ignore_errors=True); shutil.copytree(sys.argv[1],d)
srv=subprocess.Popen([sys.executable,'-m','http.server','8862'],cwd=d,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(2)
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
        pg.clock.install(time=datetime.datetime(*dt,tzinfo=datetime.timezone(datetime.timedelta(hours=tz)))); pg.goto('http://localhost:8862/index.html'); pg.wait_for_timeout(8000)
        pg.click('#calOpen'); pg.wait_for_selector('.calcell'); pg.click('.caltabs [data-cal=ef]'); pg.wait_for_selector('.efrow'); pg.wait_for_timeout(300); return pg,errs
    pg,errs=ouvre((2026,12,13,14,0),1)
    codes=pg.evaluate("[...new Set([...document.querySelectorAll('.efbande')].map(b=>b.dataset.code))]")
    v('essaims de décembre visibles d’ici',set(codes)=={'HYD','NTA','NOO','GEM','DLM','MON','COM','URS','QUA'})
    v('essaims de l’hémisphère sud masqués','2 essaims invisibles d’ici, masqués' in pg.evaluate("document.querySelector('#calBody .callegend').innerText"))
    v('Géminides : bande pleine (essaim fort), Comae Bérénicides atténuée',pg.evaluate("document.querySelector('.efbande[data-code=GEM]').classList.contains('fort')") and not pg.evaluate("document.querySelector('.efbande[data-code=COM]').classList.contains('fort')"))
    v('5 semaines, hauteur adaptée au nombre de bandes de chaque semaine (2 à 6)',pg.evaluate("[...document.querySelectorAll('.efrow')].map(r=>r.style.height).join(' ')")=='118px 103px 118px 73px 58px')
    cartes=pg.evaluate("[...document.querySelectorAll('.efcarte')].map(b=>b.innerText.replace(/\\s+/g,' '))")
    v('carte des Géminides',any('Géminides THZ 120 Pic : dim. 13 décembre · 05:52 (le 14) Conditions bonnes : Lune éclairée à 22 %, couchée à 21:03 ; radiant au plus haut vers 3 h (76°)' in x for x in cartes))
    v('carte des Ursides (pic le 22 en journée, nuit suivante sous la pleine Lune)',any('Ursides' in x and 'Pic : mar. 22 décembre · 14:20' in x and 'difficiles (Lune très lumineuse)' in x for x in cartes))
    pg.click('.efbande[data-code=GEM]'); pg.wait_for_timeout(1200)
    t=pg.evaluate("document.getElementById('calBody').innerText.replace(/\\s+/g,' ')")
    v('fiche des Géminides (tableau compact, nom et identification sur une ligne)','Géminides essaim IAU n° 4 · code GEM' in t and 'THZ au pic 120' in t and '35 km/s (lents)' in t and 'du 3 déc. au 19 déc.' in t and '7 h 28 min, +33° (Gémeaux)' in t and 'astéroïde (3200) Phaethon' in t and 'Taux attendu à 3 h environ 70 par heure' in t)
    v('vue vers l’est à 23 h, radiant à 47° (dérive du radiant comprise)','Vue vers l’est, dim. 13 à 23 h : le radiant (cercle doré) est à 47° de hauteur' in t)
    v('16 traînées au plus, horizon et points cardinaux',pg.evaluate("document.querySelectorAll('.efvue linearGradient').length")<=16 and pg.evaluate("document.querySelectorAll('.efvue linearGradient').length")>=12 and pg.evaluate("!!document.querySelector('.efvue .efsol')"))
    v('hauteur du radiant heure par heure (14 barres)',pg.evaluate("document.querySelectorAll('.efbar').length")==14)
    v('pas de bouton de retour dans la fiche',not pg.evaluate("!!document.getElementById('efRetour')"))
    pg.click('.caltabs [data-cal=ef]'); pg.wait_for_timeout(800); v('l’onglet Étoiles filantes ramène à la grille',pg.evaluate("document.querySelectorAll('.efrow').length")==5)
    v('aucune erreur JavaScript (décembre)',not errs)
    pg,errs=ouvre((2027,8,10,14,0),2)
    pg.click('.efcarte[data-code=PER]'); pg.wait_for_timeout(1200); t=pg.evaluate("document.getElementById('calBody').innerText.replace(/\\s+/g,' ')")
    v('fiche des Perséides','59 km/s (rapides)' in t and 'comète 109P/Swift-Tuttle' in t and '(Cassiopée)' in t and 'nuit du jeu. 12 au ven. 13 août, vers 00:34' in t)
    v('aucune erreur JavaScript (août)',not errs)
    pg,errs=ouvre((2026,12,13,14,0),1,320,568)
    v('320 points : pas de défilement horizontal',pg.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth"))
    v('aucune erreur JavaScript (320 points)',not errs)
    b.close()
finally: srv.terminate()
print('RÉSULTAT :','tout est conforme' if ok else 'ÉCHECS'); sys.exit(0 if ok else 1)
