# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Thibaud Monteiro
# 1.0.1 : la nuit noire et la présence de la Lune annoncées par le Système solaire et par l'onglet Lever-coucher de la vue mois sont identiques (instants exacts).
# Usage : python3 test_coherence_nuit.py SITE_INSTALLE
import sys,subprocess,time,datetime,shutil
from playwright.sync_api import sync_playwright
d='/tmp/test_coherence'; shutil.rmtree(d,ignore_errors=True); shutil.copytree(sys.argv[1],d)
srv=subprocess.Popen([sys.executable,'-m','http.server','8885'],cwd=d,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(2)
ST="localStorage.setItem('activeLoc','\"sroanne\"');localStorage.setItem('issSites',JSON.stringify([{id:'sroanne',name:'Roanne',lat:46.0345,lon:4.072,kind:'commune',on:true,alt:280}]))"
ok=[]
ATT={30:('Ciel noir sans Lune de 18:47 à 23:54','Nuit sans Lune : 18:47–23:54'),13:('ciel noir sans Lune de 21:03 à 06:29','Nuit sans Lune : 21:03–06:29'),24:('levée pendant toute la nuit noire','Pas de nuit sans Lune (Lune levée)')}
try:
  with sync_playwright() as pw:
    b=pw.chromium.launch()
    for jour in (30,13,24):
        mois=11 if jour==30 else 12
        c=b.new_context(viewport={'width':411,'height':850},timezone_id='Europe/Paris',locale='fr-FR'); pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.add_init_script(ST)
        pg.clock.install(time=datetime.datetime(2026,mois,jour,14,0,tzinfo=datetime.timezone(datetime.timedelta(hours=1)))); pg.goto('http://localhost:8885/index.html'); pg.wait_for_timeout(7000)
        t=pg.evaluate("[...document.querySelectorAll('#tab-sys .nightq')].map(p=>p.innerText).join(' | ')")
        ts=t.split(' | ')[0] if t else ''
        pg.click('#calOpen'); pg.wait_for_selector('.calcell'); pg.click('.caltabs [data-cal=lc]'); pg.wait_for_selector('#calLCnuit .calcard'); pg.wait_for_timeout(300)
        tl=pg.evaluate("document.querySelector('.calnoir').innerText.replace(/\\s+/g,' ')")
        r=ATT[jour][0] in ts and ATT[jour][1] in tl and not errs; ok.append(r)
        print('OK   ' if r else 'ÉCHEC','nuit du',jour,'/',mois,': Système solaire « '+ts+' » ; Lever-coucher « '+tl+' »')
        c.close()
    b.close()
finally: srv.terminate()
print('RÉSULTAT :','tout est conforme' if all(ok) else 'ÉCHECS'); sys.exit(0 if all(ok) else 1)
