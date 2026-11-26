#!/usr/bin/env python3
"""
Cliente de prueba de la API GDC. Solo usa la librería estándar de Python, así que
funciona tanto en tu equipo como dentro del contenedor.

Uso:
    python3 prueba_api.py                          # beta (puerto 8002) con el cliente 'eliminar'
    python3 prueba_api.py --url http://localhost:8000      # producción
    python3 prueba_api.py --aeat --nif 12345678Z --apellido GARCIA   # incluye consultas reales a la AEAT
    python3 prueba_api.py --email alguien@dominio.com      # incluye ZeroBounce (consume créditos)

Por defecto NO consulta la AEAT ni ZeroBounce, para no gastar créditos ni
cargar el servicio de la AEAT; actívalos con --aeat y --email.
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

TOKEN_ELIMINAR = ("eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9."
                  "eyJjbGllbnRlIjoiZWxpbWluYXIifQ."
                  "5Z2Y2z1VhRRgDqd6s_QXW919aowPS42wlba3lrDxqww")


def llamar(base, ruta, params, data=None, timeout=130):
    url = f"{base}{ruta}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url)
    if data is not None:
        # /find e /info reciben los datos como JSON en la cabecera 'data'
        req.add_header("data", json.dumps(data, ensure_ascii=False).encode("utf-8").decode("latin-1"))
    inicio = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            codigo, cuerpo = r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        codigo, cuerpo = e.code, e.read().decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        codigo, cuerpo = None, repr(e)
    return codigo, cuerpo, time.time() - inicio


def main():
    ap = argparse.ArgumentParser(description="Prueba los endpoints de la API GDC")
    ap.add_argument("--url", default="http://localhost:8002", help="URL base (beta: 8002, producción: 8000)")
    ap.add_argument("--token", default=TOKEN_ELIMINAR, help="Token JWT del cliente (por defecto: 'eliminar')")
    ap.add_argument("--nombre", default="JUAN")
    ap.add_argument("--apellido", default="GARCIA")
    ap.add_argument("--cp", default="28001")
    ap.add_argument("--ciudad", default="MADRID")
    ap.add_argument("--nif", default="", help="NIF de una persona (solo se usa con --aeat)")
    ap.add_argument("--cif", default="B12345678", help="CIF de empresa para /info/cnae y /info/business")
    ap.add_argument("--empresa", default="", help="Razón social para /info/cnae")
    ap.add_argument("--direccion", default="Calle Mayor 1, Madrid", help="Dirección para /geo/geocoder")
    ap.add_argument("--aeat", action="store_true", help="Incluir consultas reales a la AEAT")
    ap.add_argument("--email", default="", help="Email a validar con ZeroBounce (consume créditos)")
    ap.add_argument("-v", "--verbose", action="store_true", help="Mostrar la respuesta completa")
    a = ap.parse_args()

    base = a.url.rstrip("/")
    key = {"key": a.token}
    persona = {"firstname": a.nombre, "surname1": a.apellido, "zipcode": a.cp, "city": a.ciudad}
    if a.aeat and a.nif:
        persona["nif"] = a.nif   # con NIF, /find e /info consultan también la AEAT

    pruebas = [
        ("Sin token (espera 401)", "/find", {}, persona, 401),
        ("Token sin datos (espera 400)", "/find", key, None, 400),
        ("/find", "/find", key, persona, 200),
        ("/info", "/info", key, persona, 200),
        ("/info/cnae", "/info/cnae", {**key, "nif": a.cif, **({"business": a.empresa} if a.empresa else {})}, None, 200),
        ("/info/business", "/info/business", {**key, "nif": a.cif}, None, 200),
        ("/geo/geocoder", "/geo/geocoder", {**key, "address": a.direccion, "getrc": "0"}, None, 200),
    ]
    if a.aeat:
        if not a.nif:
            sys.exit("--aeat necesita --nif (y conviene --apellido)")
        pruebas.append(("/info/modulos (AEAT)", "/info/modulos",
                        {**key, "nif": a.nif, "surname1": a.apellido}, None, 200))
    if a.email:
        pruebas.append(("/validate/email (ZeroBounce)", "/validate/email", {**key, "email": a.email}, None, 200))

    print(f"API: {base}\n")
    fallos = 0
    for titulo, ruta, params, data, esperado in pruebas:
        codigo, cuerpo, seg = llamar(base, ruta, params, data)
        ok = codigo == esperado
        fallos += not ok
        print(f"{'OK  ' if ok else 'FALLO'} {titulo:<32} HTTP {codigo}  {seg:5.1f}s")
        if a.verbose or not ok:
            try:
                cuerpo = json.dumps(json.loads(cuerpo), ensure_ascii=False, indent=2)
            except ValueError:
                pass
            print("      " + cuerpo[:2000].replace("\n", "\n      "))
        elif ok and esperado == 200:
            try:
                r = json.loads(cuerpo)
                if "results" in r:   # /find e /info: índices con resultado
                    hits = [f"{x['indexName']}={x['score']}" for x in r["results"]]
                    print("      " + ", ".join(hits))
            except (ValueError, KeyError, TypeError):
                pass

    print(f"\n{len(pruebas) - fallos}/{len(pruebas)} correctas")
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
