# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Thibaud Monteiro
# Usage : python3 mesure_premiere_installation.py SITE_INSTALLE   (le site est copié, la condition https est levée sur la copie : localhost est un contexte sécurisé)
# Mesure, côté serveur, des octets envoyés lors d'une PREMIÈRE installation avec service worker actif (localhost = contexte sécurisé)
import threading, http.server, socketserver, functools, collections, sys, shutil, os, time
from playwright.sync_api import sync_playwright
site=sys.argv[1]; tmp='/tmp/mesure_site'; shutil.rmtree(tmp,ignore_errors=True); shutil.copytree(site,tmp)
p=tmp+'/index.html'; s=open(p,encoding='utf-8').read(); assert "location.protocol==='https:'" in s
open(p,'w',encoding='utf-8').write(s.replace("location.protocol==='https:'","true"))
LOG=collections.Counter(); N=collections.Counter(); C304=collections.Counter()
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
    def end_headers(self):
        self.send_header('Cache-Control','public, max-age=0, must-revalidate'); super().end_headers()
    def send_response(self,code,msg=None):
        if code==304: C304[self.path.split('?')[0]]+=1
        super().send_response(code,msg)
    def copyfile(self,src,dst):
        n=0
        while True:
            b=src.read(65536)
            if not b: break
            dst.write(b); n+=len(b)
        LOG[self.path.split('?')[0]]+=n; N[self.path.split('?')[0]]+=1
class S(socketserver.ThreadingMixIn,http.server.HTTPServer): daemon_threads=True; allow_reuse_address=True
srv=S(('127.0.0.1',8890),functools.partial(H,directory=tmp)); threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    b=pw.chromium.launch(); c=b.new_context(viewport={'width':411,'height':850},service_workers='allow')
    pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto('http://localhost:8890/index.html'); t0=time.time(); fini=False
    while time.time()-t0<200:
        pg.wait_for_timeout(3000)
        fini=pg.evaluate("""async()=>{for(const k of await caches.keys()){ if(k.endsWith('donnees')) continue; const c=await caches.open(k); if(await c.match('./manifeste-sw.json')) return true } return false}""")
        if fini: break
    pg.wait_for_timeout(8000)
    fine=pg.evaluate("document.getElementById('fineBtn').textContent+' | '+document.getElementById('fineText').textContent.slice(0,140)")
    # deuxième ouverture, puis hors ligne
    pg.reload(); pg.wait_for_timeout(6000)
    ctl=pg.evaluate("!!navigator.serviceWorker.controller")
    c.set_offline(True); pg.reload(); pg.wait_for_timeout(8000)
    hl=pg.evaluate("document.title+' | '+document.getElementById('fineText').textContent.slice(0,80)")
    print('rechargement contrôlé :',ctl,'| hors ligne :',hl)
    b.close()
srv.shutdown()
print('installation terminée :',fini,'en',round(time.time()-t0),'s | erreurs JS :',errs[:2] or 'aucune','| relief fin :',fine)
print('octets envoyés : %.1f Mo, requêtes %d, réponses 304 : %d'%(sum(LOG.values())/1e6,sum(N.values()),sum(C304.values())))
for u,n in LOG.most_common(6): print('  %.2f Mo × %d  %s'%(n/1e6,N[u],u))
for u,n in C304.most_common(6): print('  304 × %d  %s'%(n,u))
