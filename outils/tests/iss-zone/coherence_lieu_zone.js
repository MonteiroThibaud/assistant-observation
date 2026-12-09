// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Thibaud Monteiro
// Cohérence entre le tableau par lieu (issScan au lieu) et la recherche sur zone centrée sur ce lieu (iszGen) : mêmes éléments orbitaux, même période.
// Chaque transit du lieu doit être trouvé par la zone (même astre, à moins de 20 s) ; chaque passage de la zone dont le couloir couvre le centre doit être un transit du lieu.
// 1.0.2 : SEUIL = hauteur minimale de l'astre (degrés, 5 par défaut), appliquée aux deux calculs comme le réglage de Paramètres.
// Usage : MODELE=../../../src/modele-page.html ALT=400 SEUIL=5 node coherence_lieu_zone.js JOURS RAYON_KM
const M=require('./harness.js'); const A=Astronomy;
const tle='ISS (ZARYA)\n1 25544U 98067A   26309.50000000 -.00002182  00000-0 -11606-4 0  2928\n2 25544  51.6416 247.4627 0006703 130.5360 325.0288 15.72125391563537';
const sat=M.issParse(tle), days=+process.argv[2]||365, R=+process.argv[3]||15, ALT=+process.env.ALT||0, SEUIL=process.env.SEUIL!=null?+process.env.SEUIL:5, t0=sat.epoch, t1=t0+days*864e5;
const SITES=[['Roanne',46.0345,4.072],['Lyon',45.764,4.8357],['Clermont-Ferrand',45.7772,3.087],['Dijon',47.322,5.0415],['Grenoble',45.1885,5.7245]];
let tot=0,okS=0,basS=0,manqS=0,totZ=0,okZ=0,manqZ=0;
for(const [nom,lat,lon] of SITES){
  const obs=new A.Observer(lat,lon,ALT), evs=[];
  for(let t=t0;t<t1;t+=3*864e5) M.issScan(A,sat,obs,t,Math.min(t+3*864e5,t1),1.2).forEach(x=>{ if(!evs.some(y=>y.body===x.body&&Math.abs(y.t-x.t)<5000)) evs.push(x) });
  const site=evs.filter(x=>x.transit&&x.bodyAlt>=SEUIL), zone=[];
  for(const b of ['Moon','Sun']){ const g=M.iszGen(A,sat,{lat,lon,alt:ALT,minEl:SEUIL},R,t0,t1,b,zone); while(!g.next().done); }
  site.forEach(x=>{ tot++; const z=zone.find(e=>e.body===x.body&&Math.abs(e.t-x.t)<20000);
    if(z) okS++; else if(x.bodyAlt<1.5) { basS++; console.log(nom,'| absent de la zone, astre sous 1,5° :',x.body,new Date(x.t).toISOString().slice(0,19),'hauteur',x.bodyAlt.toFixed(2)+'°') }
    else { manqS++; console.log(nom,'| MANQUANT dans la zone :',x.body,new Date(x.t).toISOString().slice(0,19),'hauteur',x.bodyAlt.toFixed(2)+'°') } });
  zone.filter(e=>e.sees).forEach(e=>{ totZ++; const s=site.find(x=>x.body===e.body&&Math.abs(e.t-x.t)<20000);
    if(s) okZ++; else { manqZ++; console.log(nom,'| zone dit « couvre le centre » mais pas de transit au lieu :',e.body,new Date(e.t).toISOString().slice(0,19),'d',e.d.toFixed(2),'km demi-largeur',e.w.toFixed(2),'hauteur',e.el.toFixed(2)+'°') } });
  console.log(nom,':',site.length,'transits au lieu ;',zone.length,'passages dans la zone dont',zone.filter(e=>e.sees).length,'couvrant le centre');
}
console.log('BILAN lieu → zone :',okS,'retrouvés sur',tot,'| absents avec l’astre sous 1,5° (risque annoncé) :',basS,'| MANQUANTS à 1,5° ou plus :',manqS,'| seuil',SEUIL+'°');
console.log('BILAN zone → lieu :',okZ,'confirmés sur',totZ,'| sans transit au lieu :',manqZ);
