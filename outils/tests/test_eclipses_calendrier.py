# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Thibaud Monteiro
# 1.0.1 : éclipses dans les « Phénomènes de la nuit » et calculs du calendrier (apsides, saisons, crépuscules), comparés aux valeurs de référence
# calculées indépendamment avec Astronomy Engine en Python (paquet astronomy-engine), lieu de test : centre de Roanne.
# Les heures de l'application sont tronquées à la minute (09:57:49 s'affiche 09:57), comme partout ailleurs dans l'application.
# Usage : python3 test_eclipses_calendrier.py SITE_INSTALLE
import sys, os, shutil, subprocess, time, datetime
from playwright.sync_api import sync_playwright
site=sys.argv[1]; d='/tmp/test_eclipses'; shutil.rmtree(d,ignore_errors=True); shutil.copytree(site,d)
p=os.path.join(d,'index.html'); s=open(p,encoding='utf-8').read(); k=s.index("  $('featClose').onclick=")
s=s[:k]+"  window.__cal={eclipseLune,eclipseSoleil,apsidesLune,saisons,crepuscules};\n"+s[k:]; open(p,'w',encoding='utf-8').write(s)
srv=subprocess.Popen([sys.executable,'-m','http.server','8851'],cwd=d,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(2)
ok=True
def verifie(nom,cond):
    global ok; ok&=bool(cond); print(('OK   ' if cond else 'ÉCHEC'),nom)
try:
  with sync_playwright() as pw:
    b=pw.chromium.launch()
    def page(dt,tz):
        c=b.new_context(viewport={'width':411,'height':850},timezone_id='Europe/Paris',locale='fr-FR',geolocation={'latitude':46.0345,'longitude':4.072},permissions=['geolocation'])
        pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.clock.install(time=datetime.datetime(*dt,tzinfo=datetime.timezone(datetime.timedelta(hours=tz)))); pg.goto('http://localhost:8851/index.html'); pg.wait_for_timeout(8000)
        return pg,errs
    # éclipse partielle de Soleil du 2 août 2027 : créneau du jour (du lever du Soleil au lever suivant), donc page du 2 août
    pg,errs=page((2027,8,2,14,0),2)
    t=pg.evaluate("document.getElementById('tab-sys').innerText")
    l=[x for x in t.split('\n') if 'Éclipse' in x]; print('   ',l)
    verifie('éclipse de Soleil du 2 août 2027 sur la page du 2 août',l and 'Éclipse partielle de Soleil lundi 2 août' in l[0] and '09:57' in l[0] and '11:01' in l[0] and '12:09' in l[0] and '62 %' in l[0] and '45°' in l[0] and 'est-sud-est' in l[0] and 'Filtre solaire obligatoire' in l[0])
    verifie('aucune erreur JavaScript (août 2027)',not errs)
    # éclipse de Lune par la pénombre, nuit du 20 au 21 février 2027
    pg,errs=page((2027,2,20,21,0),1)
    t=pg.evaluate("document.getElementById('tab-sys').innerText")
    l=[x for x in t.split('\n') if 'Éclipse' in x]; print('   ',l)
    verifie('éclipse de Lune du 21 février 2027 annoncée',l and 'pénombre' in l[0] and '00:1' in l[0] and '52°' in l[0])
    # éclipse de Lune invisible (17 août 2027, Lune sous l'horizon) : aucune ligne
    pg,errs=page((2027,8,16,21,0),2)
    t=pg.evaluate("document.getElementById('tab-sys').innerText")
    verifie('éclipse de Lune du 17 août 2027 (invisible) non annoncée','Éclipse' not in t)
    # nuit sans éclipse
    pg,errs=page((2026,11,27,21,30),1)
    verifie('aucune éclipse la nuit du 27 novembre 2026','Éclipse' not in pg.evaluate("document.getElementById('tab-sys').innerText"))
    # calculs du calendrier : apsides, saisons, crépuscules (13 décembre 2026)
    r=pg.evaluate("""()=>{const A=window.Astronomy, f=d=>new Intl.DateTimeFormat('fr-FR',{timeZone:'Europe/Paris',day:'2-digit',hour:'2-digit',minute:'2-digit'}).format(d);
      const o=new A.Observer(46.0345,4.072,280), ap=__cal.apsidesLune(A,new Date('2026-12-01T00:00:00Z'),new Date('2026-12-31T23:00:00Z')).map(x=>x.type+' '+f(x.date)+' '+x.km);
      const sa=__cal.saisons(A,2026).map(x=>x.type+' '+f(x.date)), c=__cal.crepuscules(A,o,new Date(2026,11,13)); const cc={}; for(const k in c) cc[k]=f(c[k]); return {ap,sa,cc}}""")
    print('   ',r)
    verifie('apogée et périgée de décembre 2026',r['ap']==['apogee 11 07:44 406407','perigee 24 09:32 356641'])
    verifie('solstice d’hiver 2026','solstice-decembre 21 21:50' in r['sa'])
    cc=r['cc']; verifie('crépuscules de la nuit du 13 décembre 2026',cc['coucher']=='13 16:58' and cc['civilFin']=='13 17:32' and cc['nautiqueFin']=='13 18:10' and cc['astroFin']=='13 18:47' and cc['astroDebut']=='14 06:29' and cc['lever']=='14 08:18')
    verifie('aucune erreur JavaScript',not errs)
    b.close()
finally: srv.terminate()
print('RÉSULTAT :','tout est conforme' if ok else 'ÉCHECS')
sys.exit(0 if ok else 1)
