# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Thibaud Monteiro
# 1.0.2 : réglage « Hauteur minimale de l'astre » (Paramètres › Transits de l'ISS) : 5° par défaut, avertissement sous 2° (1,5° avant le 8 décembre 2026), note sous le tableau des transits,
# message de la zone quand le seuil change, zone recalculée quand les éléments orbitaux changent, valeur gardée sur l'appareil, 0 erreur JavaScript. Lieu : centre de Roanne ; TLE de démonstration.
# Usage : python3 test_iss_hauteur_minimale.py SITE_INSTALLE
import sys,subprocess,time,datetime,shutil,json
from playwright.sync_api import sync_playwright
SITE=sys.argv[1]; d='/tmp/test_iss_seuil'; shutil.rmtree(d,ignore_errors=True); shutil.copytree(SITE,d)
TLE="ISS (ZARYA)\n1 25544U 98067A   26309.50000000 -.00002182  00000-0 -11606-4 0  2928\n2 25544  51.6416 247.4627 0006703 130.5360 325.0288 15.72125391563537"
ST="localStorage.setItem('activeLoc','\"sroanne\"');localStorage.setItem('issSites',JSON.stringify([{id:'sroanne',name:'Roanne',lat:46.0345,lon:4.072,kind:'commune',on:true,alt:280}]));localStorage.setItem('issTle',JSON.stringify({text:%s,saved:'2026-11-05T12:00:00Z'}))"%json.dumps(TLE)
srv=subprocess.Popen([sys.executable,'-m','http.server','8961'],cwd=d,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1.5)
OK=[]; N=0
def v(nom,c,x=''):
    global N; N+=1; OK.append(bool(c)); print(('RÉUSSI ' if c else 'ÉCHEC ')+nom+('' if c else ' | '+str(x)))
try:
  with sync_playwright() as pw:
    b=pw.chromium.launch(); c=b.new_context(viewport={'width':411,'height':850},timezone_id='Europe/Paris',locale='fr-FR'); pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.add_init_script(ST)
    pg.clock.install(time=datetime.datetime(2026,11,6,21,0,tzinfo=datetime.timezone(datetime.timedelta(hours=1)))); pg.goto('http://localhost:8961/index.html'); pg.wait_for_timeout(8000)
    pg.evaluate("document.querySelector('.tabbar [data-tab=loc]').click()"); pg.wait_for_timeout(600)
    pg.evaluate("document.getElementById('issSitesBox').open=true"); pg.wait_for_timeout(600)
    f=pg.query_selector('#issMinAlt')
    v('champ présent, vide, 5 en indication, de 0 à 45',f and f.get_attribute('placeholder')=='5' and f.input_value()=='' and f.get_attribute('data-min')=='0' and f.get_attribute('data-max')=='45' and f.get_attribute('inputmode')=='decimal')
    v('avertissement masqué à 5°',pg.evaluate("document.getElementById('issMinWarn').hidden"))
    v('texte explicatif : 5° par défaut et risque sous 2°',all(k in pg.evaluate("document.getElementById('issMinTitle').nextElementSibling.textContent") for k in ('5° par défaut','Sous 2°','erreur de calcul')))
    # attendre la fin de la recherche des transits du lieu (400 jours), puis lire la note du tableau
    pg.evaluate("document.querySelector('.tabbar [data-tab=sys]').click()"); pg.wait_for_function("document.getElementById('issSitesTable')&&!/Calcul|Recherche/.test(document.getElementById('issSitesProg')?document.getElementById('issSitesProg').textContent:'x')",timeout=240000)
    note=lambda: pg.evaluate("document.getElementById('issSitesTable').textContent")
    v('note sous le tableau : « astre à 5° ou plus »','astre à 5° ou plus' in note(),note()[-300:])
    haut=lambda: pg.evaluate("[...document.querySelectorAll('#issSitesTable .issc .issh2')].slice(1).map(e=>parseFloat(e.textContent)).filter(x=>!isNaN(x))")
    h5=haut(); v('transits affichés à 5° ou plus (arrondis)',all(x>=5 for x in h5),h5)
    def regle(val):
        pg.evaluate("document.querySelector('.tabbar [data-tab=loc]').click()"); pg.wait_for_timeout(300); pg.evaluate("document.getElementById('issSitesBox').open=true")
        pg.fill('#issMinAlt',val); pg.dispatch_event('#issMinAlt','change'); pg.wait_for_timeout(500)
    regle('1')
    v('à 1° : avertissement visible',not pg.evaluate("document.getElementById('issMinWarn').hidden"))
    v('à 1° : valeur gardée sur l’appareil',pg.evaluate("JSON.parse(localStorage.getItem('issMinAlt'))")==1)
    pg.evaluate("document.querySelector('.tabbar [data-tab=sys]').click()"); pg.wait_for_timeout(800)
    v('à 1° : note « astre à 1° ou plus »','astre à 1° ou plus' in note())
    h1=haut(); v('à 1° : au moins autant de transits qu’à 5°',len(h1)>=len(h5),(h5,h1))
    regle('1,8'); v('à 1,8° : avertissement visible (seuil 2°)',not pg.evaluate("document.getElementById('issMinWarn').hidden"))
    regle('2'); v('à 2° : avertissement masqué',pg.evaluate("document.getElementById('issMinWarn').hidden"))
    regle('2,5'); v('à 2,5° : virgule acceptée, avertissement masqué',pg.evaluate("JSON.parse(localStorage.getItem('issMinAlt'))")==2.5 and pg.evaluate("document.getElementById('issMinWarn').hidden"))
    regle('80'); v('80° ramené à 45°',pg.evaluate("JSON.parse(localStorage.getItem('issMinAlt'))")==45)
    regle(''); v('champ vidé : retour à 5° (valeur par défaut)',pg.evaluate("localStorage.getItem('issMinAlt')") in (None,'null') and pg.evaluate("document.getElementById('issMinWarn').hidden"))
    # zone : le seuil figure dans le résultat ; un changement de seuil demande de relancer le calcul
    pg.wait_for_function("document.getElementById('issZoneOut')",timeout=240000); pg.wait_for_timeout(500)
    pg.wait_for_function("!/en cours/.test(document.getElementById('iszMsg').textContent)",timeout=240000)
    zt=pg.evaluate("document.getElementById('issZoneOut').parentElement.textContent")
    v('résultat de la zone : « astre à 5° ou plus »','astre à 5° ou plus' in zt,zt[:300])
    regle('3'); v('seuil changé : message pour relancer le calcul de la zone','relance le calcul' in pg.evaluate("document.getElementById('iszMsg').textContent"))
    # éléments orbitaux changés après le calcul de la zone (cas de la mise à jour automatique au démarrage) : la zone doit être recalculée
    TLE2="ISS (ZARYA)\n1 25544U 98067A   26339.90769925  .00008573  00000+0  15939-3 0  9992\n2 25544  51.6301 170.2480 0007327  98.9691 261.2127 15.49739650598373"
    ZONE="(()=>{const h=document.getElementById('issZoneOut'); if(!h) return ''; let t='', e=h.nextElementSibling; while(e&&e.tagName!=='H3'){ t+=e.textContent+'|'; e=e.nextElementSibling } return t})()"
    pg.evaluate("document.querySelector('.tabbar [data-tab=sys]').click()"); pg.wait_for_timeout(500); avant=pg.evaluate(ZONE)
    pg.evaluate("(t)=>{document.getElementById('issText').value=t; document.getElementById('issSave').click()}",TLE2); pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('.tabbar [data-tab=sys]').click()")
    pg.wait_for_function("(()=>{const h=document.getElementById('issZoneOut'); return h&&/astre à/.test(h.parentElement.innerHTML)&&!/nouveau calcul|Calcul en cours/.test(h.nextElementSibling?h.nextElementSibling.textContent:'')})()",timeout=240000)
    apres=pg.evaluate(ZONE)
    v('TLE changée : la zone est recalculée (résultat différent avec la nouvelle TLE)',avant and apres and avant!=apres and 'astre à' in apres,(avant[:160],apres[:160]))
    v('aucune erreur JavaScript',not errs,errs)
    b.close()
finally: srv.terminate()
print('BILAN :',sum(OK),'réussis sur',N); sys.exit(0 if all(OK) else 1)
