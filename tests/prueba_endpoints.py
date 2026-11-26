"""Pruebas de humo de todos los endpoints, con Elasticsearch, AEAT, ZeroBounce y Cartociudad simulados.
Uso, desde la carpeta del código:  cd pypy3/data && python ../../tests/prueba_endpoints.py
(ES_TOTAL=int simula Elasticsearch 6)"""
import io, json, sys, contextlib, os
from unittest import mock
sys.path.insert(0, os.getcwd())

ES_TOTAL_FORMAT = os.environ.get("ES_TOTAL", "dict")   # 'dict' (ES 7+) o 'int' (ES 6)

def fake_search(index=None, body=None, **kw):
    if index.startswith("decesos") or index.startswith("boe"):   # sin resultados
        total = {"value": 0, "relation": "eq"} if ES_TOTAL_FORMAT == "dict" else 0
        return {"hits": {"total": total, "hits": []}}
    names = [list(s["match"].values())[0]["_name"] for s in body["query"]["bool"]["should"]]
    total = {"value": 1, "relation": "eq"} if ES_TOTAL_FORMAT == "dict" else 1
    src = {"name": "ACME SL", "taxid": "B12345678", "codcnae": "6201", "litcnae": "Programación",
           "latitude": 40.4, "longitude": -3.7, "telephone": "910000000", "addressregion": "Madrid",
           "addresslocality": "Madrid", "postalcode": "28001", "streetaddress": "Mayor 1",
           "legalname": "ACME SL", "url": "", "isicv4": "6201", "foundingdate": "2001", "description": ""}
    return {"hits": {"total": total, "hits": [{"_index": index, "_id": "1", "_score": 9.5,
            "matched_queries": names[:3], "_source": src}]}}   # sin _type, como ES 8

with contextlib.redirect_stdout(io.StringIO()):
    with mock.patch("elasticsearch.Elasticsearch.search", side_effect=fake_search):
        import main
import keycustomers, jwt
from falcon import testing

tok = jwt.encode({"cliente": "GDC"}, "LorSanIni#181327", algorithm="HS256")
tok = tok.decode() if isinstance(tok, bytes) else tok
c = testing.TestClient(main.app)
fails = 0
def check(name, r, expect=200):
    global fails
    ok = r.status_code == expect
    fails += not ok
    print(("OK  " if ok else "FAIL"), name, r.status_code, (r.text[:160] if not ok else ""))

with mock.patch("elasticsearch.Elasticsearch.search", side_effect=fake_search), \
     mock.patch("AEAT.AEAT.cambiarCertificado", create=True), \
     mock.patch("AEAT.AEAT.consultarAEATCenso", return_value={"nif": "B12345678", "rzs": "ACME SL", "identificado": "S"}), \
     mock.patch("AEAT.AEAT.consultarAEATModulos", return_value={"nif": "", "name": "", "modulos": "N"}), \
     mock.patch("checkemail.checkemail.zerobounces", return_value={"test": 3}), \
     mock.patch("geocoder.geo.geocode", return_value={"id": 1}), \
     contextlib.redirect_stdout(io.StringIO()):
    data = json.dumps({"firstname": "Ana", "surname1": "Escobar Cano", "nif": "39736309z",
                       "companyname": "Acme", "zipcode": "8001", "city": "Barcelona", "address": "C/ Mayor 1"})
    r1 = c.simulate_get("/find", params={"key": tok}, headers={"data": data})
    r2 = c.simulate_get("/info", params={"key": tok}, headers={"data": data})
    r3 = c.simulate_get("/info/cnae", params={"key": tok, "nif": "B12345678", "business": "acme"})
    r4 = c.simulate_get("/info/business", params={"key": tok, "nif": "B12345678"})
    r5 = c.simulate_get("/info/modulos", params={"key": tok, "nif": "39736309Z", "surname1": "Escobar"})
    r6 = c.simulate_get("/validate/email", params={"key": tok, "email": "a@b.com"})
    r7 = c.simulate_get("/geo/geocoder", params={"key": tok, "address": "Mayor 1 Madrid", "getrc": "0"})
    r8 = c.simulate_get("/find", params={"key": "malo"}, headers={"data": data})
    r9 = c.simulate_get("/find", params={"key": tok})
for n, r, e in [("/find", r1, 200), ("/info", r2, 200), ("/info/cnae", r3, 200), ("/info/business", r4, 200),
                ("/info/modulos", r5, 200), ("/validate/email", r6, 200), ("/geo/geocoder", r7, 200),
                ("token inválido -> 401", r8, 401), ("sin cabecera data -> 400", r9, 400)]:
    check(n, r, e)
if r1.status_code == 200:
    print("   /find  ->", json.dumps(r1.json["results"], ensure_ascii=False)[:300])
if r3.status_code == 200:
    print("   /info/cnae ->", json.dumps(r3.json["result"], ensure_ascii=False))
sys.exit(1 if fails else 0)
