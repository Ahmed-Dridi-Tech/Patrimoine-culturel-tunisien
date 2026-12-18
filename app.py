"""API REST (Flask) exposant le graphe RDF du patrimoine tunisien en JSON.

Lancer :  python app.py      puis ouvrir http://127.0.0.1:5000/
Tous les endpoints acceptent ?inference=true|false (defaut : true) pour comparer avec / sans inference.
"""
import re
from collections import OrderedDict
from flask import Flask, jsonify, request
from rdflib import URIRef, RDF, RDFS, Literal
from inference import load_raw, load_inferred, count, COMPARISONS, EX, PREFIXES

app = Flask(__name__)
app.json.sort_keys = False
app.json.ensure_ascii = False

RAW = load_raw()
FULL = load_inferred()

ID_RE = re.compile(r"^[A-Za-z0-9_]{1,60}$")
SITE_TYPES = {"archaeological": EX.ArchaeologicalSite, "medina": EX.Medina,
              "monument": EX.Monument, "unesco": EX.UNESCOSite}


# ------------------------------------------------------------------ utilitaires
class ApiError(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message


@app.errorhandler(ApiError)
def handle_api_error(e):
    return jsonify(error=e.message, status=e.status), e.status


@app.errorhandler(404)
def not_found(_):
    return jsonify(error="Route introuvable", status=404), 404


@app.errorhandler(405)
def bad_method(_):
    return jsonify(error="Methode non autorisee (GET uniquement)", status=405), 405


@app.errorhandler(Exception)
def unexpected(e):
    app.logger.exception(e)
    return jsonify(error="Erreur interne", status=500), 500


def graph():
    v = request.args.get("inference", "true").lower()
    if v not in ("true", "false"):
        raise ApiError(400, "Parametre 'inference' invalide (true|false)")
    return (FULL if v == "true" else RAW), v == "true"


def uri_param(value, kind):
    """Valide un identifiant (ex: 'Tunis') et verifie qu'il existe dans le graphe."""
    if not ID_RE.match(value):
        raise ApiError(400, f"Identifiant invalide : '{value}'")
    uri = EX[value]
    if (uri, None, None) not in FULL:
        raise ApiError(404, f"{kind} inconnu(e) : '{value}'")
    return uri


def lid(uri):
    return str(uri).split("#")[-1]


def run(g, query, **bindings):
    return list(g.query(PREFIXES + query, initBindings=bindings))


def envelope(data, inf, **extra):
    return jsonify(OrderedDict(inference=inf, count=len(data), **extra, results=data))


# ------------------------------------------------------------------ endpoints
@app.get("/")
def index():
    return jsonify(
        name="API Patrimoine tunisien (Web semantique)",
        note="Ajouter ?inference=false pour interroger le graphe brut",
        endpoints=[
            "GET /api/sites?type=archaeological|medina|monument|unesco&governorate=Tunis&civilization=Roman",
            "GET /api/places/<id>            (ex: /api/places/Carthage)",
            "GET /api/governorates           (nombre de sites par gouvernorat)",
            "GET /api/civilizations/<id>/sites   (ex: /api/civilizations/Roman/sites)",
            "GET /api/unesco?from=1979&to=1988",
            "GET /api/museums?civilization=Roman",
            "GET /api/festivals",
            "GET /api/inference/compare      (resultats sans vs avec inference)",
        ])


@app.get("/api/sites")
def sites():
    g, inf = graph()
    t = request.args.get("type")
    cls = EX.HeritageSite
    if t:
        if t not in SITE_TYPES:
            raise ApiError(400, f"type invalide, valeurs : {', '.join(SITE_TYPES)}")
        cls = SITE_TYPES[t]
    b = {"cls": cls}
    flt = ""
    if request.args.get("governorate"):
        b["gov"] = uri_param(request.args["governorate"], "Gouvernorat")
        flt += " ?s ex:partOf*/ex:locatedIn ?gov ."
    if request.args.get("civilization"):
        b["civ"] = uri_param(request.args["civilization"], "Civilisation")
        flt += " ?s ex:influencedBy ?civ ."
    rows = run(g, f"""SELECT DISTINCT ?s ?nom ?gn ?y WHERE {{
        ?s a ?cls ; rdfs:label ?nom . {flt}
        OPTIONAL {{ ?s ex:partOf*/ex:locatedIn ?g . ?g rdfs:label ?gn }}
        OPTIONAL {{ ?s ex:inscribedUNESCO ?y }} }} ORDER BY ?nom""", **b)
    data = [OrderedDict(id=lid(r.s), name=str(r.nom),
                        governorate=str(r.gn) if r.gn else None,
                        unesco_year=int(r.y) if r.y else None) for r in rows]
    return envelope(data, inf)


@app.get("/api/places/<pid>")
def place(pid):
    g, inf = graph()
    s = uri_param(pid, "Lieu")
    d = OrderedDict(id=pid, types=[], properties=OrderedDict())
    for p, o in g.predicate_objects(s):
        if p == RDF.type:
            d["types"].append(lid(o))
        else:
            val = str(o) if isinstance(o, Literal) else lid(o)
            d["properties"].setdefault(lid(p), []).append(val)
    if not d["types"] and not inf:
        d["note"] = "Aucun rdf:type explicite : essayez ?inference=true"
    d["types"].sort()
    return jsonify(d)


@app.get("/api/governorates")
def governorates():
    g, inf = graph()
    rows = run(g, """SELECT ?gn (COUNT(DISTINCT ?s) AS ?n) WHERE {
        ?s a ex:HeritageSite ; ex:partOf*/ex:locatedIn ?g . ?g rdfs:label ?gn }
        GROUP BY ?gn ORDER BY DESC(?n) ?gn""")
    return envelope([OrderedDict(governorate=str(r.gn), sites=int(r.n)) for r in rows], inf)


@app.get("/api/civilizations/<cid>/sites")
def civilization_sites(cid):
    g, inf = graph()
    c = uri_param(cid, "Civilisation")
    rows = run(g, """SELECT ?s ?nom ?built WHERE {
        ?s ex:influencedBy ?c ; rdfs:label ?nom .
        OPTIONAL { ?s ex:builtBy ?built . FILTER(?built = ?c) } } ORDER BY ?nom""", c=c)
    data = [OrderedDict(id=lid(r.s), name=str(r.nom),
                        relation="builtBy" if r.built else "influencedBy") for r in rows]
    return envelope(data, inf, civilization=cid)


@app.get("/api/unesco")
def unesco():
    g, inf = graph()
    try:
        lo = int(request.args.get("from", 0))
        hi = int(request.args.get("to", 9999))
    except ValueError:
        raise ApiError(400, "'from' et 'to' doivent etre des entiers")
    if lo > hi:
        raise ApiError(400, "'from' doit etre <= 'to'")
    rows = run(g, """SELECT ?s ?nom ?y WHERE { ?s rdfs:label ?nom ; ex:inscribedUNESCO ?y .
        FILTER(?y >= ?lo && ?y <= ?hi) } ORDER BY ?y ?nom""",
               lo=Literal(lo), hi=Literal(hi))
    return envelope([OrderedDict(id=lid(r.s), name=str(r.nom), year=int(r.y)) for r in rows],
                    inf, **{"from": lo, "to": hi})


@app.get("/api/museums")
def museums():
    g, inf = graph()
    b, flt = {}, ""
    if request.args.get("civilization"):
        b["civ"] = uri_param(request.args["civilization"], "Civilisation")
        flt = "?m ex:displaysArtifactsFrom ?civ ."
    rows = run(g, f"""SELECT ?m ?nom ?gn (GROUP_CONCAT(DISTINCT ?cn; separator="|") AS ?civs) WHERE {{
        ?m a ex:Museum ; rdfs:label ?nom ; ex:locatedIn ?g . ?g rdfs:label ?gn . {flt}
        OPTIONAL {{ ?m ex:displaysArtifactsFrom ?c . ?c rdfs:label ?cn }}
        }} GROUP BY ?m ?nom ?gn ORDER BY ?nom""", **b)
    data = [OrderedDict(id=lid(r.m), name=str(r.nom), governorate=str(r.gn),
                        civilizations=sorted(str(r.civs).split("|")) if r.civs else [])
            for r in rows]
    return envelope(data, inf)


@app.get("/api/festivals")
def festivals():
    g, inf = graph()
    rows = run(g, """SELECT ?f ?nom ?ln ?gn ?y WHERE {
        ?f a ex:Festival ; rdfs:label ?nom ; ex:hostedIn ?l . ?l rdfs:label ?ln .
        OPTIONAL { ?l ex:partOf*/ex:locatedIn ?g . ?g rdfs:label ?gn }
        OPTIONAL { ?f ex:firstEditionYear ?y } } ORDER BY ?nom""")
    data = [OrderedDict(id=lid(r.f), name=str(r.nom), venue=str(r.ln),
                        governorate=str(r.gn) if r.gn else None,
                        first_edition=int(r.y) if r.y else None) for r in rows]
    return envelope(data, inf)


@app.get("/api/inference/compare")
def compare():
    data = [OrderedDict(question=q, without_inference=count(RAW, sq), with_inference=count(FULL, sq))
            for q, sq in COMPARISONS]
    return jsonify(OrderedDict(raw_triples=len(RAW), inferred_triples=len(FULL), results=data))


if __name__ == "__main__":
    app.run(debug=False, port=5000)
