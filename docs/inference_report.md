# Rapport d'inference : avec vs sans

- Triplets bruts (schema + donnees) : **245**
- Triplets apres inference : **335**
- Triplets infere (nouveaux) : **90** (voir `rdf/inferred.ttl`)

## Triplets produits par chaque regle appliquee seule sur le graphe brut

| Regle | Nouveaux triplets |
|---|---|
| R1_subPropertyOf | 21 |
| R2_domain | 35 |
| R3_range | 22 |
| R4_subClassOf | 39 |
| R5_UNESCO_custom | 7 |

## Memes requetes, sans / avec inference

| Question | Sans | Avec |
|---|---|---|
| Combien de lieux (ex:Place) ? | 0 | 21 |
| Combien de sites patrimoniaux (ex:HeritageSite) ? | 0 | 16 |
| Combien de musees (ex:Museum) ? | 3 | 5 |
| Combien de gouvernorats (ex:Governorate) ? | 0 | 11 |
| Combien de festivals (ex:Festival) ? | 0 | 3 |
| Combien de civilisations (ex:Civilization) ? | 0 | 5 |
| Combien de lieux influences par la civilisation romaine (ex:influencedBy ex:Roman) ? | 2 | 7 |
| Combien de sites UNESCO (ex:UNESCOSite) ? | 0 | 7 |
| Combien de personnes (foaf:Person) ? | 0 | 4 |
