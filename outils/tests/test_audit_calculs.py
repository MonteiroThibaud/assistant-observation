# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Thibaud Monteiro
# Audit des calculs (1.0.1) : les valeurs affichées par l'application sont comparées à Astronomy Engine en Python (paquet astronomy-engine,
# observateur à 0 m comme l'application, heures tronquées à la minute) et entre onglets. Lieu : Roanne ; nuits des 13 et 27 décembre 2026.
#  1. Détail planète : lever, passage au plus haut et coucher de la Lune et des huit planètes, recherchés à partir du lever du Soleil du jour (règle de la nuit).
#  2. Système solaire et Lever-coucher : coucher et lever du Soleil, crépuscules, nuit noire, Lune.
#  3. Rapprochements : même résultat dans les phénomènes de la nuit et dans la vue mois.
#  4. Éclairement de la Lune « de la nuit » (22 h) : identique dans Système solaire, Lever-coucher et Phases lunaires.
# Usage : python3 test_audit_calculs.py SITE_INSTALLE
import sys,subprocess,time,datetime,shutil,re
import astronomy as A
from playwright.sync_api import sync_playwright
d='/tmp/test_audit'; shutil.rmtree(d,ignore_errors=True); shutil.copytree(sys.argv[1],d)
srv=subprocess.Popen([sys.executable,'-m','http.server','8888'],cwd=d,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(2)
ST="localStorage.setItem('activeLoc','\"sroanne\"');localStorage.setItem('issSites',JSON.stringify([{id:'sroanne',name:'Roanne',lat:46.0345,lon:4.072,kind:'commune',on:true,alt:280}]))"
o=A.Observer(46.0345,4.072,0); TZ=datetime.timedelta(hours=1); f=lambda t:(t.Utc()+TZ).strftime('%H:%M') if t else '—'
B={'moon':A.Body.Moon,'mercury':A.Body.Mercury,'venus':A.Body.Venus,'mars':A.Body.Mars,'jupiter':A.Body.Jupiter,'saturn':A.Body.Saturn,'uranus':A.Body.Uranus,'neptune':A.Body.Neptune,'pluto':A.Body.Pluto}
ok=[]
def v(nom,c,det=''):
    ok.append(bool(c)); print('OK   ' if c else 'ÉCHEC',nom,det)
try:
  with sync_playwright() as pw:
    b=pw.chromium.launch()
    for nuit in (13,27):
        c=b.new_context(viewport={'width':411,'height':850},timezone_id='Europe/Paris',locale='fr-FR'); pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.add_init_script(ST)
        pg.clock.install(time=datetime.datetime(2026,12,nuit,14,0,tzinfo=datetime.timezone(TZ))); pg.goto('http://localhost:8888/index.html'); pg.wait_for_timeout(7000)
        j0=A.SearchRiseSet(A.Body.Sun,o,A.Direction.Rise,A.Time.Make(2026,12,nuit-1,23,0,0),1)
        cartes=pg.evaluate("[...document.querySelectorAll('#list .planet')].map(a=>[a.dataset.k,a.textContent.replace(/\\s+/g,' ')])")
        ec=[]
        for k,txt in cartes:
            ref=(f(A.SearchRiseSet(B[k],o,A.Direction.Rise,j0,1)),f(A.SearchHourAngle(B[k],o,0,j0).time),f(A.SearchRiseSet(B[k],o,A.Direction.Set,j0,1)))
            m=re.search(r'lever à(\d\d:\d\d).*?Plus haut(\d\d:\d\d).*?Coucher(\d\d:\d\d)',txt)
            if not m or m.groups()!=ref: ec.append((k,m.groups() if m else None,ref))
        v('nuit du %d : lever, plus haut, coucher de 9 astres = référence'%nuit,not ec,ec or '')
        sys_t=pg.evaluate("document.getElementById('sky').innerText")
        ss=A.SearchRiseSet(A.Body.Sun,o,A.Direction.Set,j0,1); sr=A.SearchRiseSet(A.Body.Sun,o,A.Direction.Rise,ss,1)
        a18=A.SearchAltitude(A.Body.Sun,o,A.Direction.Set,j0,1,-18); b18=A.SearchAltitude(A.Body.Sun,o,A.Direction.Rise,ss,1,-18)
        v('nuit du %d : Soleil et nuit noire (Système solaire) = référence'%nuit,('coucher '+f(ss)+', lever le lendemain à '+f(sr)) in sys_t and ('Nuit noire de '+f(a18)+' à '+f(b18)) in sys_t)
        ill=round(A.Illumination(A.Body.Moon,A.Time.Make(2026,12,nuit,21,0,0)).phase_fraction*100)
        v('nuit du %d : éclairement à 22 h (Système solaire) = %d %%'%(nuit,ill),('éclairée à %d %%'%ill) in sys_t)
        phen=[x for x in pg.evaluate("[...document.querySelectorAll('#tab-sys .events li')].map(l=>l.textContent)") if 'Rapprochement' in x]
        pg.click('#calOpen'); pg.wait_for_selector('.calcell')
        mois=[x for x in pg.evaluate("[...document.querySelectorAll('#calBody .events li')].map(l=>l.textContent)") if ' et ' in x and '°' in x and x.startswith(('lun','mar','mer','jeu','ven','sam','dim')) and (' %d · '%nuit) in x]
        if phen or mois:
            p=re.search(r'^(\d\d:\d\d).* : ([\d,]+)° d',phen[0]) if phen else None; m=re.search(r'· (\d\d:\d\d).* à ([\d,]+)°$',mois[0]) if mois else None
            v('nuit du %d : rapprochement identique (page de la nuit / vue mois)'%nuit,p and m and p.groups()==m.groups(),(phen,mois))
        pg.click('.caltabs [data-cal=lc]'); pg.wait_for_selector('#calLCnuit .calcard'); pg.wait_for_timeout(300)
        lc=pg.evaluate("document.getElementById('calLCnuit').innerText.replace(/\\s+/g,' ')")
        v('nuit du %d : Lever-coucher (Soleil, crépuscule astronomique, Lune à 22 h) = référence'%nuit,('Nuit '+f(ss)+' '+f(sr)) in lc and ('(−18°) '+f(a18)+' '+f(b18)) in lc and ('Lune (%d %%)'%ill) in lc)
        pg.click('.caltabs [data-cal=lune]'); pg.wait_for_selector('.callune'); pg.wait_for_timeout(300)
        v('nuit du %d : Phases lunaires, éclairement à 22 h = %d %%'%(nuit,ill),('%d %%'%ill) in pg.evaluate("n=>document.querySelector('.callune[data-nuit=\"'+n+'\"]').textContent",nuit))
        pg.click('.tabbar [data-tab=det]'); pg.wait_for_timeout(800)
        v('nuit du %d : fiche de la Lune, « et à %d %% à 22 h (valeur de la nuit) »'%(nuit,ill),('et à %d %% à 22 h (valeur de la nuit)'%ill) in pg.evaluate("document.querySelector('#list .planet[data-k=moon]').textContent"))
        v('nuit du %d : aucune erreur JavaScript'%nuit,not errs); c.close()
    b.close()
finally: srv.terminate()
print('RÉSULTAT :','tout est conforme' if all(ok) else 'ÉCHECS'); sys.exit(0 if all(ok) else 1)
