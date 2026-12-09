# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Thibaud Monteiro
# 1.0.1 : bandeau d'azimut sous la carte « Pour trouver l'objet » (Détail planète, 8 astres : direction comparée à Astronomy Engine en Python, à 1° près) sous la carte des fiches du ciel profond (graduations sur toute la largeur ; M31 près du zénith, M42, M13 : comparées à Python), sous la vue du radiant d'un essaim (Géminides) et sous le Telrad (10°, 20°, 40°, Maintenant, glissement du ciel : le triangle doré reste au centre et l'étiquette donne la direction de la visée, qui change). Roanne, 14 décembre 2026 à 03:00.
# Usage : python3 test_bandeau_azimut.py SITE_INSTALLE
import sys,subprocess,time,datetime,shutil,re
import astronomy as A
from playwright.sync_api import sync_playwright
d='/tmp/test_bandeau'; shutil.rmtree(d,ignore_errors=True); shutil.copytree(sys.argv[1],d)
srv=subprocess.Popen([sys.executable,'-m','http.server','8911'],cwd=d,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(2)
ST="localStorage.setItem('activeLoc','\"sroanne\"');localStorage.setItem('issSites',JSON.stringify([{id:'sroanne',name:'Roanne',lat:46.0345,lon:4.072,kind:'commune',on:true,alt:280}]))"
o=A.Observer(46.0345,4.072,0); TZ=datetime.timezone(datetime.timedelta(hours=1))
def pyaz(body,dt):
    t=A.Time.Make(dt.year,dt.month,dt.day,dt.hour-1,dt.minute,0); e=A.Equator(body,t,o,True,True); return A.Horizon(t,o,e.ra,e.dec,A.Refraction.Normal).azimuth
B={'mercury':A.Body.Mercury,'venus':A.Body.Venus,'mars':A.Body.Mars,'jupiter':A.Body.Jupiter,'saturn':A.Body.Saturn,'uranus':A.Body.Uranus,'neptune':A.Body.Neptune,'pluto':A.Body.Pluto}
OK=[]
try:
  with sync_playwright() as pw:
    b=pw.chromium.launch()
    for w,h in ((411,850),(1280,800)):
        c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=2 if w<500 else 1,timezone_id='Europe/Paris',locale='fr-FR'); pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.add_init_script(ST)
        pg.clock.install(time=datetime.datetime(2026,12,14,3,0,tzinfo=TZ)); pg.goto('http://localhost:8911/index.html'); pg.wait_for_timeout(7000)
        pg.evaluate("if(document.documentElement.dataset.night==='red') document.getElementById('redBtn').click()"); pg.wait_for_timeout(300)
        pg.click('.tabbar [data-tab=det]'); pg.wait_for_timeout(800)
        res=[]
        for k in range(9):
            info=pg.evaluate("(()=>{const a=document.querySelector('#list .planet:not([hidden])'), sv=a.querySelector('svg.finder'); if(!sv) return [a.dataset.k,null]; const h=a.querySelector('.finderhelp').textContent, lb=[...sv.querySelectorAll('.azband text')].map(t=>t.textContent); return [a.dataset.k,lb,h]})()")
            if info[1] is not None and info[0] in B:
                hh=re.search(r'à (\d\d):(\d\d)',info[2]); H_=int(hh.group(1)); tv=datetime.datetime(2026,12,14 if H_<12 else 13,H_,int(hh.group(2)))
                ref=round(pyaz(B[info[0]],tv))%360; lab=info[1][-1]; app=int(re.search(r'(\d+)°',lab).group(1))
                res.append((info[0],lab,ref,abs(app-ref)<=1))
                if info[0]=='mars': pg.query_selector('#list .planet:not([hidden]) .finderbox').screenshot(path=f'/tmp/test_bandeau_impl_finder_{w}.png')
            pg.evaluate("document.querySelectorAll('#list .planet:not([hidden]) .pnav')[1].click()"); pg.wait_for_timeout(400)
        print(w,'carte :',res); OK.append(len(res)==8 and all(r[3] for r in res))
        # Ciel profond : M31 (près du zénith, hauteur de référence plafonnée à 60°), M42, M13, comparés à Astronomy Engine (J2000 → horizon du lieu)
        def pyazJ(ra,dec,dt):
            t=A.Time.Make(dt.year,dt.month,dt.day,dt.hour-1,dt.minute,0); v=A.VectorFromSphere(A.Spherical(dec,ra,1),t); return A.HorizonFromVector(A.RotateVector(A.Rotation_EQJ_HOR(t,o),v),A.Refraction.Normal).lon
        pg.click('.tabbar [data-tab=deep]'); pg.wait_for_timeout(1500)
        for m,ra,de in (('M31',10.6847,41.2692),('M42',83.8221,-5.3911),('M13',250.4235,36.4613)):
            pg.evaluate(f"(()=>{{const a=document.querySelector('article.dso[data-dso=\"{m}\"]'); a.scrollIntoView(); a.querySelector('.dhead').click()}})()"); pg.wait_for_timeout(1200)
            lab,hlp=pg.evaluate(f"(()=>{{const a=document.querySelector('article.dso[data-dso=\"{m}\"]'); return [[...a.querySelectorAll('svg.finder .azband text')].map(t=>t.textContent).pop(), a.querySelector('.finderhelp').textContent]}})()")
            hh=re.search(r'à (\d\d):(\d\d)',hlp); H_=int(hh.group(1)); tv=datetime.datetime(2026,12,14 if H_<12 else 13,H_,int(hh.group(2)))
            ref=round(pyazJ(ra,de,tv))%360; app=int(re.search(r'(\d+)°',lab).group(1)); print(w,m,lab,'Python :',ref); OK.append(abs(app-ref)<=1)
            cv=pg.evaluate(f"(()=>{{const s=document.querySelector('article.dso[data-dso=\"{m}\"] svg.finder'), xs=[...s.querySelectorAll('.azband line')].map(l=>+l.getAttribute('x1')); return [Math.min(...xs),Math.max(...xs),s.viewBox.baseVal.width]}})()")
            print(w,m,'graduations de',round(cv[0]),'à',round(cv[1]),'sur',cv[2]); OK.append(cv[0]<=20 and cv[1]>=cv[2]-20)   # bandeau sur toute la largeur (M31 près du zénith)
            if m=='M31': pg.query_selector('article.dso[data-dso="M31"] .finderbox').screenshot(path=f'/tmp/test_bandeau_cp_{w}.png')
            pg.evaluate(f"document.querySelector('article.dso[data-dso=\"{m}\"] .dhead').click()"); pg.wait_for_timeout(400)
        # Essaim : bandeau sous la vue du radiant, repère au milieu (radiant au centre de la vue), direction cohérente avec la phrase « Vue vers … »
        pg.click('.tabbar [data-tab=sys]'); pg.wait_for_timeout(800); pg.click('#calOpen'); pg.wait_for_timeout(1500); pg.click('[data-cal=ef]'); pg.wait_for_timeout(3000)
        pg.click('.efbande[data-code="GEM"]'); pg.wait_for_timeout(2500)
        lab,tri,W_,hint=pg.evaluate("(()=>{const s=document.querySelector('.efvue'); return [[...s.querySelectorAll('.azband text')].map(t=>t.textContent).pop(), +s.querySelector('.azband path').getAttribute('d').match(/L([-\\d.]+) [-\\d.]+ Z/)[1], s.viewBox.baseVal.width, [...document.querySelectorAll('#calBody .calhint')].map(x=>x.textContent).find(x=>/^Vue vers/.test(x))]})()")
        az=int(re.search(r'(\d+)°',lab).group(1)); sect=['le nord','le nord-est','l’est','le sud-est','le sud','le sud-ouest','l’ouest','le nord-ouest'][round(az/45)%8]
        print(w,'essaim GEM :',lab,'| repère',tri,'/',W_/2,'|',hint[:40]); OK.append(abs(tri-W_/2)<0.6 and hint.startswith('Vue vers '+sect))
        pg.query_selector('.efvue').screenshot(path=f'/tmp/test_bandeau_ef_{w}.png')
        # Telrad sur Mars
        pg.click('.tabbar [data-tab=det]'); pg.wait_for_timeout(800)
        for k in range(9):
            if pg.evaluate("document.querySelector('#list .planet:not([hidden])').dataset.k")=='mars': break
            pg.evaluate("document.querySelectorAll('#list .planet:not([hidden]) .pnav')[1].click()"); pg.wait_for_timeout(300)
        pg.click('#list .planet:not([hidden]) .eyelink'); pg.wait_for_timeout(1500)
        for z in range(3):
            pg.click('#epChips [data-ep=telrad]'); pg.wait_for_timeout(1500)
            t=pg.evaluate("document.getElementById('eyeAltaz').textContent"); lb=pg.evaluate("[...document.querySelectorAll('#eyeSvg .azband text')].map(t=>t.textContent)")
            fit=pg.evaluate("(()=>{const r=document.getElementById('eyeSvg').getBoundingClientRect(), b=document.querySelector('.tabbar').getBoundingClientRect(); return [Math.round(r.bottom),Math.round(b.top)]})()")
            print(w,'Telrad',z,t.strip(),'| bandeau :',lb,'| bas du cadre / barre :',fit)
            pg.query_selector('.eyeview').screenshot(path=f'/tmp/test_bandeau_impl_telrad_{w}_{z}.png')
        pg.click('#tab-eye .nowall'); pg.wait_for_timeout(1500)
        print(w,'Telrad, Maintenant :',pg.evaluate("document.getElementById('eyeAltaz').textContent"),pg.evaluate("[...document.querySelectorAll('#eyeSvg .azband text')].map(t=>t.textContent)"))
        pg.query_selector('.eyeview').screenshot(path=f'/tmp/test_bandeau_impl_telrad_{w}_now.png')
        # glisser le ciel : triangle au centre, étiquette = direction de la visée
        centre="(()=>{const s=document.getElementById('eyeSvg'), p=s.querySelector('.azband path'), m=p.getAttribute('d').match(/L([-\\d.]+) [-\\d.]+ Z/); return [+m[1], s.viewBox.baseVal.width/2]})()"
        lab="[...document.querySelectorAll('#eyeSvg .azband text')].map(t=>t.textContent).pop()"
        avant=pg.evaluate(lab); c0=pg.evaluate(centre)
        bx=pg.query_selector('#eyeSvg').bounding_box(); pg.mouse.move(bx['x']+bx['width']/2,bx['y']+bx['height']/3); pg.mouse.down(); pg.mouse.move(bx['x']+bx['width']*0.2,bx['y']+bx['height']/3,steps=8); pg.mouse.up(); pg.wait_for_timeout(800)
        apres=pg.evaluate(lab); c1=pg.evaluate(centre)
        print(w,'glissement :',avant,'→',apres,'| triangle / centre :',c0,c1,'|',pg.evaluate("document.getElementById('eyeAltaz').textContent"))
        OK.append(abs(c0[0]-c0[1])<0.6 and abs(c1[0]-c1[1])<0.6 and avant!=apres)
        print(w,'erreurs JS :',errs or 'aucune'); OK.append(not errs); c.close()
    b.close()
finally: srv.terminate()
print('RÉSULTAT :','tout est conforme' if all(OK) else 'ÉCHECS'); sys.exit(0 if all(OK) else 1)
