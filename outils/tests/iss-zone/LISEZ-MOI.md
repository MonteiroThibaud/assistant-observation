# Tests du calcul des transits de l'ISS sur une zone

Ils chargent le calcul direct (`issScan`) et le calcul inverse (`iszGen`) depuis `src/modele-page.html`, avec satellite.js 5.0.0 et Astronomy Engine 2.1.19 (les versions de la page).

Variable facultative `ALT` : altitude du lieu en mètres (0 par défaut ; 400 m dans l'application), prise en compte à la fois par le calcul inverse et par le calcul direct (`ALT=400 node calcul_inverse.js 365 25`, puis les autres tests avec la même valeur).

```
npm install satellite.js@5.0.0 astronomy-engine@2.1.19
MODELE=../../../src/modele-page.html node calcul_inverse.js 365 25      # événements ; écrit /tmp/isz_events.json
MODELE=... node completude_grille.js 365 25 5                            # compare à un calcul direct sur une grille de sites (pas de 5 km)
MODELE=... node aller_retour_et_largeur.js                               # transit central au point du couloir, durée, largeur à 0,8 et 1,25 fois la demi-largeur
MODELE=... node un_passage.js                                            # un cas : calcul direct au centre et au point du couloir
MODELE=... node liste_pour_navigateur.js 90 100                          # liste (astre, instant) à comparer à l'affichage de la page
MODELE=... ALT=400 node coherence_lieu_zone.js 365 15                    # tableau par lieu et zone centrée sur ce lieu : chaque transit retrouvé ?
```
Résultats du 6 novembre 2026 (TLE de démonstration, centre de Roanne) : 37 passages avec l'astre à 5° ou plus sur 365 jours dans 25 km : tous retrouvés par la grille de 81 sites, aucun en trop ; 37 transits centraux confirmés au point du couloir (écart d'heure 0,00 s, de durée au plus 0,01 s) ; à 0,8 fois la demi-largeur : transit dans 74 cas sur 74 ; à 1,25 fois : aucun transit dans 74 cas sur 74.

Avec une altitude de 400 m (et de 1 000 m pour l'aller-retour et la largeur) : mêmes résultats : 37 transits retrouvés par la grille et aucun manquant à 400 m ; transits centraux confirmés 37 sur 37 (38 sur 38 à 1 000 m) ; largeur du couloir confirmée (74 sur 74 et 74 sur 74 à 400 m ; 76 sur 76 et 76 sur 76 à 1 000 m).

Résultats du 6 décembre 2026 (`coherence_lieu_zone.js`, TLE de démonstration, 5 villes dont le centre de Roanne, 365 jours, zone de 15 km, altitude 400 m) : 38 transits au lieu ; 30 retrouvés par la zone, 8 absents, tous avec l'astre sous 5° (de 0,55° à 4,69°) : effet voulu du seuil `ISZ_MINEL` (5°), que le tableau par lieu n'applique pas ; dans l'autre sens, 30 passages de la zone couvrant le centre, tous confirmés au lieu. Avec le seuil abaissé à 0,5° (copie d'essai) : 33 sur 38 ; les 5 absents ont l'astre entre 0,55° et 1,43° : très près de l'horizon, la recherche sur zone en manque encore (pas de recherche ou approximations du couloir).

## comparaison_4_transits.js (1.0.2, 7 décembre 2026)
Tableau du lieu (4 transits : 2 Lune + 2 Soleil, scan de 400 jours) comparé à la zone centrée sur ce lieu (10 km, 90 jours), 10 villes (Roanne, Lyon, Clermont-Ferrand, Dijon, Grenoble, Paris, Marseille, Bordeaux, Strasbourg, Brest), TLE du 6 décembre 2026 20:59 UTC, début 7 décembre 2026 08:00 UTC, 400 m.
- Seuil 5° : 14 transits du tableau dans l'horizon, 14 retrouvés (écart ≤ 4 s, couloir sur le centre) ; 25 au-delà de 90 jours. Sur 90 jours : 16/16 lieu → zone, 16/16 zone → lieu.
- Seuil 1,5° : 1 manquant (Roanne, Lune, 31 janvier 2027 10:43:57 UTC, Lune à 1,66°). Cause : visée rasante, le point du couloir avance à plus de 60 km/s (borne VMAX de 25 km/s dépassée) puis sort de la Terre ; le pas grossier saute le passage.
- Décision (8 décembre 2026) : avertissement de l'application relevé à 2°.
