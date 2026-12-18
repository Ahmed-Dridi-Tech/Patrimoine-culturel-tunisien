<<<<<<< HEAD
# Mini-projet Web Sémantique — Patrimoine culturel tunisien

**Matière :** Web Sémantique (Mme Ahlem Tayachi) — BDBI 3 TA / BDIA 3 TA — binôme

## 1. Objectif du projet (résumé)

Nous exposons un petit graphe de connaissances RDF sur le **patrimoine culturel tunisien**
(sites archéologiques, médinas, monuments, musées, festivals, civilisations, gouvernorats) sous forme
de **web service REST JSON**. Le projet suit la chaîne vue en cours :

1. **Modéliser** les données avec un vocabulaire **RDFS** (classes, propriétés, hiérarchies, domain/range, réutilisation de FOAF et WGS84).
2. **Interroger** le graphe en **SPARQL** (8 requêtes : SELECT, FILTER, GROUP BY, property paths, ASK, CONSTRUCT).
3. **Enrichir** le graphe par **inférence RDFS** (5 règles) : de nouveaux faits apparaissent sans être saisis.
4. **Exposer** les résultats via une **API Flask** (8 endpoints, paramètres, gestion d'erreurs), avec un paramètre `?inference=true|false` pour comparer en direct.

> Les données (dates, coordonnées) sont un jeu d'exemple saisi à la main : à vérifier/compléter avec vos sources.
> Le thème peut être changé : deux groupes ne peuvent pas partager le même sujet, **validez le vôtre avec l'enseignante**.

## 2. Structure

```
rdf/schema.ttl        vocabulaire RDFS (10 classes, 11 propriétés)
rdf/data.ttl          données brutes (volontairement peu typées)
rdf/inferred.ttl      triplets inférés (généré par inference.py)
queries/*.rq          8 requêtes SPARQL commentées
inference.py          moteur d'inférence (SPARQL UPDATE) + rapport avec/sans
app.py                API REST Flask        test_api.py   tests
docs/schema.png|svg   schéma graphique      docs/inference_report.md  comparaison avec/sans
```

## 3. Lancer

```bash
pip install -r requirements.txt
python inference.py     # génère rdf/inferred.ttl et docs/inference_report.md
python test_api.py      # doit afficher : OK - tous les tests passent
python app.py           # http://127.0.0.1:5000/
```

## 4. Modèle RDFS (étape 1)

- **Classes (10)** : Place ⊃ HeritageSite ⊃ {ArchaeologicalSite, Medina, Monument, UNESCOSite} ; Place ⊃ Museum ; Governorate ; Civilization ; Festival ; Ruler ⊂ **foaf:Person**.
- **Propriétés d'objet (8)** : locatedIn, partOf, nearbySite, influencedBy, builtBy, linkedToPerson, foundedBy, displaysArtifactsFrom, hostedIn. **De données** : foundedYear, inscribedUNESCO, firstEditionYear.
- **Hiérarchies** : `rdfs:subClassOf` (ci-dessus) ; `rdfs:subPropertyOf` : `builtBy ⊑ influencedBy`, `foundedBy ⊑ linkedToPerson`.
- **Réutilisation** : FOAF (`foaf:Person`, `foaf:name`), WGS84 (`geo:lat`, `geo:long`), `rdfs:label/comment`.

## 5. Inférence (étape 3) — règles

| Règle | Principe | Exemple dans nos données |
|---|---|---|
| R1 rdfs7 | sous-propriété | `Dougga builtBy Roman` ⇒ `Dougga influencedBy Roman` |
| R2 rdfs2 | domain | `BardoMuseum displaysArtifactsFrom …` ⇒ `BardoMuseum a ex:Museum` |
| R3 rdfs3 | range | `Carthage locatedIn Tunis` ⇒ `Tunis a ex:Governorate` |
| R4 rdfs9/11 | sous-classe (transitive) | `ZitounaMosque a Monument` ⇒ `a HeritageSite`, `a Place` |
| R5 perso | UNESCO | `s inscribedUNESCO y` ⇒ `s a ex:UNESCOSite` |

Résultats **sans / avec** inférence : voir `docs/inference_report.md` (ex. lieux 0 → 21, sites influencés par Rome 2 → 7, gouvernorats 0 → 11).
**À commenter à l'oral** : sans inférence, des requêtes « évidentes » (tous les sites patrimoniaux) renvoient 0 ; l'inférence rend les données interrogeables à plusieurs niveaux de généralité sans tout ressaisir. Limite : RDFS ne sait pas exprimer symétrie, cardinalité, disjonction (→ OWL).

## 6. API (étape 4)

| Endpoint | Rôle | Requête |
|---|---|---|
| `GET /api/sites?type=&governorate=&civilization=` | liste filtrée | Q1/Q6 |
| `GET /api/places/<id>` | fiche d'un lieu | DESCRIBE-like |
| `GET /api/governorates` | nb de sites par gouvernorat | Q3 |
| `GET /api/civilizations/<id>/sites` | sites liés à une civilisation | Q6 |
| `GET /api/unesco?from=&to=` | sites UNESCO par période | Q2 |
| `GET /api/museums?civilization=` | musées | Q5 |
| `GET /api/festivals` | festivals + gouvernorat | Q4 |
| `GET /api/inference/compare` | comparaison sans/avec | rapport |

Erreurs JSON propres : 400 (paramètre invalide), 404 (id inconnu / route), 405, 500. Les identifiants sont validés (regex) avant d'entrer dans une requête.

## 7. Répartition du travail (2 développeurs)

| | **Dev A — Données & sémantique** | **Dev B — Requêtes & service** |
|---|---|---|
| Étape 1 | `schema.ttl`, `data.ttl`, schéma graphique | — (relecture, ajout de données) |
| Étape 2 | relecture | `queries/*.rq` |
| Étape 3 | `inference.py`, rapport avec/sans | commentaires des résultats |
| Étape 4 | — | `app.py`, `test_api.py`, démo |
| Présentation | diapos 1, 2, 4 | diapos 3, 5 + démo live |

**Chacun doit pouvoir expliquer toutes les parties** (soutenance individuelle sur l'ensemble). Planning express : J0 — chacun lit tout le code et change le thème/les données ; J1 — diapos + répétition de la démo.

## 8. Plan des 5 diapositives

1. **Thématique** : patrimoine tunisien, pourquoi RDF, sources des données, déclaration d'usage d'IA générative (obligatoire).
2. **Vocabulaire** : schéma graphique (`docs/schema.png`), hiérarchies, FOAF/WGS84.
3. **Requêtes SPARQL** : 3 requêtes représentatives (Q3 agrégation, Q4 property path, Q5 jointure) + résultats.
4. **Inférence** : 5 règles + tableau sans/avec.
5. **Web service** : endpoints, JSON, gestion d'erreurs, démo live, répartition du travail.

## 9. Déclaration IA générative

Le code et la structure de ce projet ont été produits avec l'aide d'un assistant IA (Claude). À déclarer sur la diapo 1 ; **vous devez pouvoir expliquer chaque fichier**.
=======
# Patrimoine-culturel-tunisien
Documentation and resources about Tunisian cultural heritage
>>>>>>> 7964a780219298aef32dd9d1695356e8ea0af701
