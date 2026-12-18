"""Tests rapides : python test_api.py"""
from app import app
c = app.test_client()

def get(url, status=200):
    r = c.get(url); assert r.status_code == status, (url, r.status_code, r.get_json()); return r.get_json()

assert get("/api/sites")["count"] == 16
assert get("/api/sites?inference=false")["count"] == 0          # pas de types sans inference
assert get("/api/sites?type=unesco")["count"] == 7
assert get("/api/sites?governorate=Tunis&type=medina")["count"] == 1
assert get("/api/sites?civilization=Roman")["count"] == 7
assert get("/api/sites?civilization=Roman&inference=false")["count"] == 0
assert get("/api/places/Carthage")["types"]
assert get("/api/governorates")["results"][0]["governorate"] == "Tunis"
assert get("/api/civilizations/Phoenician/sites")["count"] >= 3
assert get("/api/unesco?from=1979&to=1988")["count"] == 6
assert get("/api/museums?civilization=Roman")["count"] == 4
assert get("/api/festivals")["count"] == 3
assert len(get("/api/inference/compare")["results"]) == 9
for bad, st in [("/api/sites?type=xxx", 400), ("/api/sites?governorate=Atlantis", 404),
                ("/api/sites?governorate=../etc", 400), ("/api/unesco?from=abc", 400),
                ("/api/unesco?from=2000&to=1900", 400), ("/api/places/Nope", 404),
                ("/api/sites?inference=maybe", 400), ("/nothing", 404)]:
    get(bad, st)
assert c.post("/api/sites").status_code == 405
print("OK - tous les tests passent")
