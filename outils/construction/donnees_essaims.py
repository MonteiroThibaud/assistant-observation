# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Thibaud Monteiro
# Essaims de météores (étoiles filantes) : donnees/ciel/essaims-meteores.json fabriqué à partir du fichier du module « Meteor Showers » de Stellarium
# (donnees/ciel/sources-externes/stellarium-MeteorShowers.json, licence GNU GPL version 2 ou ultérieure, repris sous GPL v3).
# Seules les valeurs génériques (« generic ») sont reprises : les dates de début, de pic et de fin sont des LONGITUDES SOLAIRES (degrés), l'application en tire les dates
# de chaque année avec Astronomy Engine. Les entrées propres à des années passées (1741 à 2024) ne sont pas reprises.
# Couleur fixe par essaim (7 couleurs) : deux essaims visibles qui se chevauchent, ou se suivent à moins de 3° de longitude solaire (environ 3 jours), ont des couleurs différentes.
# Usage : python3 donnees_essaims.py DONNEES_DIR      (fabrique le fichier) ; charge(DONNEES_DIR) : tables de la page (construction)
import sys, json, os, hashlib
def charge(D):
    """Tables compactes pour la page : ESSAIMS = [code, nom, début, pic, fin (longitudes solaires), THZ (ou null), THZ variable min, max (ou null), AD, Déc, dérive AD, dérive Déc (degrés par jour), vitesse, corps parent, couleur (ou null), diurne (0/1), n° IAU, indice de population] ; PALETTE_ESSAIMS."""
    E=json.load(open(os.path.join(D,'ciel','essaims-meteores.json'),encoding='utf-8'))
    t=[[e['code'],e['nom'],e['activite']['debut_lsol'],e['activite']['pic_lsol'],e['activite']['fin_lsol'],e['thz'],(e['thz_variable'] or [None,None])[0],(e['thz_variable'] or [None,None])[1],
        e['radiant']['ad_deg'],e['radiant']['dec_deg'],e['radiant'].get('derive_ad_deg_jour'),e['radiant'].get('derive_dec_deg_jour'),e['vitesse_km_s'],e['corps_parent'],e['couleur'],int(e['diurne']),e['iau'],e['indice_population']] for e in E['essaims']]
    return {'ESSAIMS':t,'PALETTE_ESSAIMS':E['palette']}
def fabrique(D):
  SRC=os.path.join(D,'ciel','sources-externes','stellarium-MeteorShowers.json')
  brut=open(SRC,'rb').read(); st=json.loads(brut)['showers']
  # Noms français : « verifie » = forme française en usage (revues et éphémérides) ; les autres sont formés sur le même modèle et restent à confirmer
  NOMS={'QUA':('Quadrantides',1),'LYR':('Lyrides',1),'ETA':('η-Aquarides',1),'SDA':('δ-Aquarides du Sud',1),'CAP':('α-Capricornides',1),'PER':('Perséides',1),
   'DRA':('Draconides',1),'ORI':('Orionides',1),'STA':('Taurides du Sud',1),'NTA':('Taurides du Nord',1),'LEO':('Léonides',1),'GEM':('Géminides',1),'URS':('Ursides',1),
   'AUR':('Aurigides',1),'AND':('Andromédides',1),'JBO':('Bootides de juin',1),'KCG':('κ-Cygnides',1),
   'NOO':('Orionides de novembre',0),'ACE':('α-Centaurides',0),'AMO':('α-Monocérotides',0),'COM':('Comae Bérénicides',0),'DAU':('δ-Aurigides d’octobre',0),
   'DLM':('Leonis Minorides de décembre',0),'EGE':('ε-Géminides',0),'ELY':('η-Lyrides',0),'GNO':('γ-Normides',0),'HYD':('σ-Hydrides',0),'LMI':('Leonis Minorides',0),
   'MON':('Monocérotides de décembre',0),'NIA':('ι-Aquarides du Nord',0),'PAU':('Piscis Austrinides',0),'PHO':('Phénicides',0),'PPU':('π-Puppides',0),'PUP':('Puppides-Vélides',0),
   'SPE':('ε-Perséides de septembre',0),'TAH':('τ-Herculides',0),'ERI':('η-Éridanides',0),'GUM':('γ-Ursae Minorides',0),'JPE':('Pégasides de juillet',0),
   'GDR':('γ-Draconides de juillet',0),'OCT':('Camelopardalides d’octobre',0),'ARI':('Arietides (de jour)',0),'DSX':('Sextantides (de jour)',0)}
  NON_ESSAIM={'ANT'}            # source « antihélion » : pas un essaim
  DIURNES={'ARI','DSX'}         # visibles seulement au radar
  PALETTE=['#d6d39a','#7aa7dc','#e9a07f','#c9a6ea','#dcb68e','#a9d98a','#b88596']
  LAT=46.0
  ess=[]
  for code,s in st.items():
      if code in NON_ESSAIM: continue
      g=[a for a in s['activity'] if a['year']=='generic'][0]
      var=g.get('variable','').strip()
      e={'id':'essaim:'+code,'code':code,'iau':int(s['IAUNo']) if s.get('IAUNo') else None,'nom':NOMS[code][0],'nom_verifie':bool(NOMS[code][1]),'nom_stellarium':s['designation'],
         'diurne':code in DIURNES,'activite':{'debut_lsol':g['start'],'pic_lsol':g['peak'],'fin_lsol':g['finish']},
         'thz':None if g.get('zhr')==-1 else g.get('zhr'),'thz_variable':[int(x) for x in var.split('-')] if var else None,
         'radiant':{'ad_deg':s['radiantAlpha'],'dec_deg':s['radiantDelta'],'derive_ad_deg_jour':s.get('driftAlpha'),'derive_dec_deg_jour':s.get('driftDelta')},
         'vitesse_km_s':s.get('speed'),'indice_population':s.get('pidx'),'corps_parent':s.get('parentObj') or None,
         'profil':{'type':g.get('disttype'),'b1':g.get('b1'),'b2':g.get('b2')}}
      ess.append(e)
  def visible(e): return not e['diurne'] and 90-LAT+e['radiant']['dec_deg']>=10
  def arc(e):
      a=e['activite']; d=a['debut_lsol']; f=a['fin_lsol']
      return d, (f if f>=d else f+360)
  def chevauche(x,y,m=3):
      (a1,b1),(a2,b2)=arc(x),arc(y)
      return any(a1-m<=b2+k and a2+k-m<=b1 for k in (-360,0,360))
  vis=[e for e in ess if visible(e)]
  col={}
  for e in sorted(vis,key=lambda e:-sum(chevauche(e,o) for o in vis if o is not e)):
      pris={col[o['code']] for o in vis if o is not e and o['code'] in col and chevauche(e,o)}
      col[e['code']]=next(i for i in range(len(PALETTE)) if i not in pris)
  g=col['GEM']; col={k:(6 if v==g else g if v==6 else v) for k,v in col.items()}
  for e in ess: e['couleur']=col.get(e['code'])
  ess.sort(key=lambda e:e['activite']['pic_lsol'])
  out={'schema':'essaims-meteores.schema.json',
       'description':"Essaims de météores (étoiles filantes). Dates en longitude solaire (degrés) : l'application calcule les dates de chaque année. Visibilité : radiant à plus de 10° au-dessus de l'horizon au cours de la nuit, à la latitude du lieu. Couleur : indice dans « palette », fixe toute l'année (calculée pour 46° N).",
       'source':{'id':'stellarium-meteor-showers','titre':'Stellarium, module Meteor Showers (fichier MeteorShowers.json)','url':'https://github.com/Stellarium/stellarium/blob/master/plugins/MeteorShowers/resources/MeteorShowers.json',
                 'licence':'GPL-2.0-or-later','reprise':'GNU GPL version 3 (licence de l\'application)','recupere_le':'2026-11-28','sha256_fichier_source':hashlib.sha256(brut).hexdigest()},
       'palette':PALETTE,'essaims':ess}
  json.dump(out,open(os.path.join(D,'ciel','essaims-meteores.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
  print(len(ess),'essaims ;',len(vis),'visibles à 46° N ; couleurs :',max(col.values())+1,'; noms vérifiés :',sum(e['nom_verifie'] for e in ess))

if __name__=='__main__': fabrique(sys.argv[1])
