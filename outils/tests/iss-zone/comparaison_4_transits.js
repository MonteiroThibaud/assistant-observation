// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Thibaud Monteiro
// 1.0.2 : compare, pour chaque lieu, les 4 transits du tableau du lieu (2 Lune + 2 Soleil, scan de 400 jours comme issSitesEnsure, astre ≥ SEUIL)
// avec la recherche sur zone centrée sur ce lieu (iszGen, RAYON km, JOURS jours, comme issZoneRun). Vérifie aussi, sur JOURS jours, tous les transits du lieu ↔ zone.
// Usage : TLE=fichier.txt DEBUT=2026-12-07T08:00:00Z ALT=400 SEUIL=5 MODELE=../../../src/modele-page.html node comparaison_4_transits.js JOURS RAYON_KM
const fs=require('fs'), M=require('./harness.js'); const A=Astronomy;
const sat=M.issParse(fs.readFileSync(process.env.TLE,'utf8')), days=+process.argv[2]||90, R=+process.argv[3]||10;
const ALT=process.env.ALT!=null?+process.env.ALT:400, SEUIL=process.env.SEUIL!=null?+process.env.SEUIL:5, t0=process.env.DEBUT?Date.parse(process.env.DEBUT):Date.now(), t1=t0+days*864e5;
const SITES=[['Roanne',46.0345,4.072],['Lyon',45.764,4.8357],['Clermont-Ferrand',45.7772,3.087],['Dijon',47.322,5.0415],['Grenoble',45.1885,5.7245],
  ['Paris',48.8566,2.3522],['Marseille',43.2965,5.3698],['Bordeaux',44.8378,-0.5792],['Strasbourg',48.5734,7.7521],['Brest',48.3904,-4.4861]];
const iso=t=>new Date(t).toISOString().replace('T',' ').slice(0,19)+' UTC', nom={Moon:'Lune',Sun:'Soleil'};
let n4=0,ok4=0,hors4=0,manq4=0,tot=0,okS=0,manqS=0,totZ=0,okZ=0,manqZ=0; const lignes=[];
for(const [lieu,lat,lon] of SITES){
  const obs=new A.Observer(lat,lon,ALT), all=[];
  for(let t=t0,fin=t0+400*864e5;t<fin;t+=3*864e5){
    M.issScan(A,sat,obs,t,Math.min(t+3*864e5,fin),1.2).forEach(v=>{ if(!all.some(y=>y.body===v.body&&Math.abs(y.t-v.t)<5000)) all.push(v) });
    const ok=b=>all.filter(e=>e.body===b&&e.transit&&e.bodyAlt>=SEUIL&&e.t>t0).length>=2; if(ok('Moon')&&ok('Sun')) break;   // les 2 premiers par astre sont trouvés
  }
  const site=all.filter(e=>e.transit&&e.bodyAlt>=SEUIL&&e.t>t0).sort((a,b)=>a.t-b.t);
  const quatre=['Moon','Sun'].flatMap(b=>site.filter(e=>e.body===b).slice(0,2)).sort((a,b)=>a.t-b.t);
  const zone=[]; for(const b of ['Moon','Sun']){ const g=M.iszGen(A,sat,{lat,lon,alt:ALT,minEl:SEUIL},R,t0,t1,b,zone); while(!g.next().done); }
  zone.sort((a,b)=>a.t-b.t);
  for(const x of quatre){ n4++; const z=zone.find(e=>e.body===x.body&&Math.abs(e.t-x.t)<20000);
    let etat; if(x.t>=t1){ hors4++; etat='au-delà de '+days+' j (hors zone)' } else if(z&&z.sees){ ok4++; etat='retrouvé, écart '+((z.t-x.t)/1000).toFixed(1)+' s, couloir sur le centre' } else if(z){ ok4++; etat='retrouvé, écart '+((z.t-x.t)/1000).toFixed(1)+' s, mais couloir NE couvre PAS le centre' } else { manq4++; etat='MANQUANT dans la zone' }
    lignes.push([lieu,nom[x.body],iso(x.t),x.bodyAlt.toFixed(1)+'°',etat]); }
  const s90=site.filter(e=>e.t<t1);
  s90.forEach(x=>{ tot++; if(zone.some(e=>e.body===x.body&&Math.abs(e.t-x.t)<20000)) okS++; else { manqS++; console.log(lieu,'| transit du lieu absent de la zone :',nom[x.body],iso(x.t),x.bodyAlt.toFixed(2)+'°') } });
  zone.filter(e=>e.sees).forEach(e=>{ totZ++; if(s90.some(x=>x.body===e.body&&Math.abs(e.t-x.t)<20000)) okZ++; else { manqZ++; console.log(lieu,'| zone « couvre le centre » sans transit au lieu :',nom[e.body],iso(e.t),'d',e.d.toFixed(2),'km, demi-largeur',e.w.toFixed(2),'km') } });
  console.log(lieu,':',quatre.length,'transits dans le tableau ;',s90.length,'transits au lieu sur',days,'j ;',zone.length,'passages dans la zone dont',zone.filter(e=>e.sees).length,'couvrant le centre');
}
console.log('\nTABLEAU (4 transits par lieu)'); lignes.forEach(l=>console.log(l.join(' | ')));
console.log('\nBILAN tableau → zone :',ok4,'retrouvés sur',n4-hors4,'dans l’horizon |',hors4,'au-delà de',days,'j | MANQUANTS :',manq4);
console.log('BILAN lieu → zone ('+days+' j) :',okS,'sur',tot,'| manquants :',manqS);
console.log('BILAN zone → lieu ('+days+' j) :',okZ,'sur',totZ,'| sans transit au lieu :',manqZ);
console.log('Paramètres : TLE époque',iso(sat.epoch),'| début',iso(t0),'| rayon',R,'km | altitude',ALT,'m | seuil',SEUIL+'°');
