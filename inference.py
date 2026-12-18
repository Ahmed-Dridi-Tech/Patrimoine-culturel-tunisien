"""Moteur d'inference RDFS (implemente a la main avec SPARQL UPDATE, sans bibliotheque de raisonnement).

Regles appliquees (jusqu'au point fixe) :
  R1  rdfs7  / sous-propriete   : (s p o) + (p subPropertyOf q)  =>  (s q o)
  R2  rdfs2  / domain           : (s p o) + (p domain C)         =>  (s a C)
  R3  rdfs3  / range            : (s p o) + (p range C)          =>  (o a C)      [o non litteral]
  R4  rdfs9+11 / sous-classe    : (x a C) + (C subClassOf+ D)    =>  (x a D)
  R5  regle personnalisee       : (s ex:inscribedUNESCO y)       =>  (s a ex:UNESCOSite)

Usage :  python inference.py        -> ecrit rdf/inferred.ttl + docs/inference_report.md
"""
from pathlib import Path
from rdflib import Graph, Namespace, RDF

BASE = Path(__file__).parent
EX = Namespace("http://example.org/patrimoine#")

PREFIXES = """
PREFIX ex:   <http://example.org/patrimoine#>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
"""

RULES = {
    "R1_subPropertyOf": """INSERT { ?s ?q ?o } WHERE {
        ?s ?p ?o . ?p rdfs:subPropertyOf+ ?q . FILTER(?p != ?q) }""",
    "R2_domain": """INSERT { ?s a ?c } WHERE {
        ?s ?p ?o . ?p rdfs:domain ?c }""",
    "R3_range": """INSERT { ?o a ?c } WHERE {
        ?s ?p ?o . ?p rdfs:range ?c . FILTER(!isLiteral(?o)) }""",
    "R4_subClassOf": """INSERT { ?x a ?d } WHERE {
        ?x a ?c . ?c rdfs:subClassOf+ ?d }""",
    "R5_UNESCO_custom": """INSERT { ?s a ex:UNESCOSite } WHERE {
        ?s ex:inscribedUNESCO ?y }""",
}


def load_raw() -> Graph:
    """Graphe brut = schema + donnees, sans inference."""
    g = Graph()
    g.bind("ex", EX)
    g.parse(BASE / "rdf" / "schema.ttl")
    g.parse(BASE / "rdf" / "data.ttl")
    return g


def infer(g: Graph):
    """Applique les regles jusqu'au point fixe. Retourne (graphe_infere, nb_triplets_par_regle)."""
    out = Graph()
    out.bind("ex", EX)
    for t in g:
        out.add(t)
    per_rule = {name: 0 for name in RULES}
    changed = True
    while changed:
        changed = False
        for name, rule in RULES.items():
            before = len(out)
            out.update(PREFIXES + rule)
            gained = len(out) - before
            if gained:
                per_rule[name] += gained
                changed = True
    return out, per_rule


def standalone_effect(raw: Graph) -> dict:
    """Nombre de triplets que CHAQUE regle produit seule, une passe, sur le graphe brut
    (independant de l'ordre d'application, donc plus parlant pour expliquer chaque regle)."""
    res = {}
    for name, rule in RULES.items():
        g = Graph()
        for t in raw:
            g.add(t)
        before = len(g)
        g.update(PREFIXES + rule)
        res[name] = len(g) - before
    return res


def inferred_only(raw: Graph, full: Graph) -> Graph:
    d = Graph()
    d.bind("ex", EX)
    for t in full - raw:
        d.add(t)
    return d


def load_inferred() -> Graph:
    """Graphe complet (brut + infere), utilise par l'API avec ?inference=true."""
    full, _ = infer(load_raw())
    return full


# ---------------------------------------------------------------- rapport
COMPARISONS = [
    ("Combien de lieux (ex:Place) ?",
     "SELECT (COUNT(DISTINCT ?x) AS ?n) WHERE { ?x a ex:Place }"),
    ("Combien de sites patrimoniaux (ex:HeritageSite) ?",
     "SELECT (COUNT(DISTINCT ?x) AS ?n) WHERE { ?x a ex:HeritageSite }"),
    ("Combien de musees (ex:Museum) ?",
     "SELECT (COUNT(DISTINCT ?x) AS ?n) WHERE { ?x a ex:Museum }"),
    ("Combien de gouvernorats (ex:Governorate) ?",
     "SELECT (COUNT(DISTINCT ?x) AS ?n) WHERE { ?x a ex:Governorate }"),
    ("Combien de festivals (ex:Festival) ?",
     "SELECT (COUNT(DISTINCT ?x) AS ?n) WHERE { ?x a ex:Festival }"),
    ("Combien de civilisations (ex:Civilization) ?",
     "SELECT (COUNT(DISTINCT ?x) AS ?n) WHERE { ?x a ex:Civilization }"),
    ("Combien de lieux influences par la civilisation romaine (ex:influencedBy ex:Roman) ?",
     "SELECT (COUNT(DISTINCT ?x) AS ?n) WHERE { ?x ex:influencedBy ex:Roman }"),
    ("Combien de sites UNESCO (ex:UNESCOSite) ?",
     "SELECT (COUNT(DISTINCT ?x) AS ?n) WHERE { ?x a ex:UNESCOSite }"),
    ("Combien de personnes (foaf:Person) ?",
     "SELECT (COUNT(DISTINCT ?x) AS ?n) WHERE { ?x a <http://xmlns.com/foaf/0.1/Person> }"),
]


def count(g, q):
    return int(next(iter(g.query(PREFIXES + q)))[0])


def main():
    raw = load_raw()
    full, _ = infer(raw)
    per_rule = standalone_effect(raw)
    delta = inferred_only(raw, full)
    delta.serialize(BASE / "rdf" / "inferred.ttl", format="turtle")

    lines = ["# Rapport d'inference : avec vs sans\n",
             f"- Triplets bruts (schema + donnees) : **{len(raw)}**",
             f"- Triplets apres inference : **{len(full)}**",
             f"- Triplets infere (nouveaux) : **{len(delta)}** (voir `rdf/inferred.ttl`)\n",
             "## Triplets produits par chaque regle appliquee seule sur le graphe brut\n",
             "| Regle | Nouveaux triplets |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in per_rule.items()]
    lines += ["\n## Memes requetes, sans / avec inference\n",
              "| Question | Sans | Avec |", "|---|---|---|"]
    for label, q in COMPARISONS:
        lines.append(f"| {label} | {count(raw, q)} | {count(full, q)} |")
    Path(BASE / "docs").mkdir(exist_ok=True)
    (BASE / "docs" / "inference_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
