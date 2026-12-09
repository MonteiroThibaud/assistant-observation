# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Thibaud Monteiro
# Les trois preuves en une commande, entre deux sites installés construits (avant, après) :
#  1. empreintes des 13 tables de connaissances (instantane_donnees.py), comparées à une référence ;
#  2. déclarations du code (const, let, var, function) disparues entre avant et après, et contrôle de syntaxe (node --check) ;
#  3. comparaison d'images de 12 vues au pixel près et erreurs JavaScript (cmp_vues_avant_apres.py).
# Usage : python3 preuves.py SITE_AVANT SITE_APRES DOSSIER_REFERENCE
import sys, os, re, shutil, subprocess, time, tempfile
ICI=os.path.dirname(os.path.abspath(__file__))
avant,apres,ref=sys.argv[1:4]
sys.path.insert(0,ICI); import instantane_donnees as I
print('1. empreintes des tables')
man=I.instantane(os.path.join(apres,'index.html'),'/tmp/preuves_tables'); bad=I.compare(man,ref)
print('   ',len(man),'tables :','identiques à la référence' if not bad else 'DIFFÉRENCES : '+', '.join(bad))
print('2. déclarations et syntaxe')
def scripts(p):
    s=open(p,encoding='utf-8').read()
    return [m for m in re.findall(r'<script(?![^>]*src=)[^>]*>(.*?)</script>',s,flags=re.S) if m.strip()]
def noms(p):
    t='\n'.join(scripts(p)); n=set(re.findall(r'\bfunction\s+([A-Za-z_$][\w$]*)',t))
    for m in re.finditer(r'\b(?:const|let|var)\s+([^;=]+?)\s*=',t):
        for x in re.split(r'\s*,\s*',m.group(1)):
            if re.fullmatch(r'[A-Za-z_$][\w$]*',x): n.add(x)
    return n
na,nb=noms(os.path.join(avant,'index.html')),noms(os.path.join(apres,'index.html'))
print('    disparues :',sorted(na-nb) or 'aucune','| nouvelles :',sorted(nb-na) or 'aucune')
err=0
for k,sc in enumerate(scripts(os.path.join(apres,'index.html'))):
    f=tempfile.NamedTemporaryFile('w',suffix='.js',delete=False,encoding='utf-8'); f.write(sc); f.close()
    r=subprocess.run(['node','--check',f.name],capture_output=True,text=True); err+=r.returncode!=0
    if r.returncode: print('    erreur de syntaxe, script',k,':',r.stderr[:300])
print('    node --check :','aucune erreur' if not err else f'{err} script(s) en erreur')
print('3. images et erreurs JavaScript')
srv=[]
for nom,site,port in (('a',avant,8841),('b',apres,8842)):
    d=f'/tmp/preuves_{nom}'; shutil.rmtree(d,ignore_errors=True); shutil.copytree(site,d)
    p=os.path.join(d,'index.html'); s=open(p,encoding='utf-8').read(); k=s.index("  $('featClose').onclick=")
    s=s[:k]+"  window.__show=showFeat; window.__eyeSel=id=>{ eyeSel='dso:'+id; drawEye(); showTab('eye') };\n"+s[k:]
    open(p,'w',encoding='utf-8').write(s)
    srv.append(subprocess.Popen([sys.executable,'-m','http.server',str(port)],cwd=d,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
time.sleep(2)
try: subprocess.run([sys.executable,os.path.join(ICI,'cmp_vues_avant_apres.py')],check=False)
finally:
    for s in srv: s.terminate()
