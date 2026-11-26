#!/usr/bin/env python3
"""
Cliente para el servicio web VNifV2 de la AEAT
("Web Service de Calidad de datos identificativos (consulta múltiple)", manual v1.8/1.9).

Requisitos:
    pip install requests cryptography

Uso:
    python vnif_client.py --cert certificado.pfx --password XXXX 12345678Z "ESPAÑOL ESPAÑOL JUAN"
    python vnif_client.py --cert cert.pem --key key.pem B12345678          # persona jurídica: nombre opcional
    python vnif_client.py --sello --cert sello.pfx --password XXXX ...      # certificado de sello -> www10

Como librería:
    with VNifClient("certificado.pfx", pfx_password="XXXX") as c:
        for r in c.verificar([("12345678Z", "GARCIA LOPEZ JUAN"), ("B12345678", "")]):
            print(r.nif_consultado, r.resultado, r.identificado)
"""
import argparse
import getpass
import os
import re
import tempfile
import warnings
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from xml.sax.saxutils import escape

import requests
from cryptography import x509
from cryptography.hazmat.primitives.serialization import (
    Encoding, NoEncryption, PrivateFormat, load_der_private_key, load_pem_private_key, pkcs12,
)

# Manual §4 y §8.4: www1 para certificados de persona física / representante, www10 para sello.
ENDPOINT = "https://www1.agenciatributaria.gob.es/wlpl/BURT-JDIT/ws/VNifV2SOAP"
ENDPOINT_SELLO = "https://www10.agenciatributaria.gob.es/wlpl/BURT-JDIT/ws/VNifV2SOAP"

# Namespace de petición: el servidor real espera http:// (como el ejemplo §9.1), aunque los XSD
# y la rev. 1.9 del manual digan https://. Comprobado contra producción: con https responde
# "Codigo[103].No se ha encontrado la etiqueta de inicio".
NS_ENT = ("http://www2.agenciatributaria.gob.es/static_files/common/internet/dep/"
          "aplicaciones/es/aeat/burt/jdit/ws/VNifV2Ent.xsd")
NS_SOAP = "http://schemas.xmlsoap.org/soap/envelope/"

# XSD: maxOccurs="20000" (rev. 1.7 "Aumento a 20.000 consultas"). El texto de §5 todavía dice
# 10000; si la AEAT responde "No procesado" a partir del 10001, baja este valor.
MAX_POR_PETICION = 20_000

# Resultados documentados (§6.3)
IDENTIFICADO = "Identificado"
NO_IDENTIFICADO_SIMILAR = "No identificado-similar"   # solo personas físicas
NO_IDENTIFICADO = "No identificado"
IDENTIFICADO_BAJA = "Identificado-Baja"               # solo entidades
IDENTIFICADO_REVOCADO = "Identificado-Revocado"       # solo entidades
NO_PROCESADO = "No procesado"                         # superado el máximo por petición

_INVALID_XML_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


@dataclass
class ResultadoNif:
    nif_consultado: str      # lo que se envió
    nombre_consultado: str
    nif: str                 # lo que devuelve la AEAT (ajustado a 9 posiciones; puede ser el NIF actual
    nombre: str              # de una entidad que cambió de forma jurídica, §6.2)
    resultado: str

    def _es(self, valor):
        return self.resultado.strip().lower() == valor.lower()

    @property
    def identificado(self) -> bool:
        """True para Identificado, Identificado-Baja e Identificado-Revocado."""
        return self.resultado.strip().lower().startswith("identificado")

    @property
    def similar(self) -> bool:
        return self._es(NO_IDENTIFICADO_SIMILAR)

    @property
    def de_baja(self) -> bool:
        return self._es(IDENTIFICADO_BAJA) or self._es(IDENTIFICADO_REVOCADO)

    @property
    def no_procesado(self) -> bool:
        return self._es(NO_PROCESADO)


class VNifError(Exception):
    pass


def _local(tag):
    return tag.rsplit("}", 1)[-1]


class VNifClient:
    def __init__(self, cert, key=None, pfx_password=None, endpoint=None, sello=False, timeout=120):
        self.endpoint = endpoint or (ENDPOINT_SELLO if sello else ENDPOINT)
        self.timeout = timeout
        self._tmpfiles = []
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "text/xml; charset=utf-8", "SOAPAction": '""'})

        if cert.lower().endswith((".pfx", ".p12")):
            self.session.cert = self._pfx_a_pem(cert, pfx_password)
        else:
            self.session.cert = self._crt_key_a_pem(cert, key, pfx_password)

    # --- certificado ---------------------------------------------------------
    def _crt_key_a_pem(self, cert_path, key_path, password):
        """Acepta .crt/.cer/.pem en PEM o DER y una clave aparte (o dentro del mismo PEM),
        cifrada o no. Lo normaliza todo a PEM sin cifrar en ficheros temporales."""
        with open(cert_path, "rb") as f:
            cert_data = f.read()
        if b"-----BEGIN CERTIFICATE-----" in cert_data:
            certs = x509.load_pem_x509_certificates(cert_data)
        else:
            try:
                certs = [x509.load_der_x509_certificate(cert_data)]
            except ValueError:
                raise VNifError(f"{cert_path} no parece un certificado X.509 (ni PEM ni DER)")

        if key_path:
            with open(key_path, "rb") as f:
                key_data = f.read()
        elif b"PRIVATE KEY-----" in cert_data:
            key_data = cert_data
        else:
            raise VNifError(
                f"{cert_path} solo contiene el certificado, sin clave privada. Indica la clave con "
                "--key fichero.key, o usa el .pfx/.p12 exportado con clave privada.")

        pw = password.encode() if password else None
        try:
            if b"PRIVATE KEY-----" in key_data:
                priv = load_pem_private_key(key_data, pw)
            else:
                priv = load_der_private_key(key_data, pw)
        except TypeError as e:  # cifrada sin contraseña, o contraseña sobrante
            raise VNifError(f"Problema con la contraseña de la clave privada: {e}")
        except ValueError as e:
            raise VNifError(f"No se pudo leer la clave privada (¿contraseña incorrecta?): {e}")

        cert_pem = b"".join(c.public_bytes(Encoding.PEM) for c in certs)
        key_pem = priv.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption())
        return self._tmp(cert_pem), self._tmp(key_pem)

    def _pfx_a_pem(self, path, password):
        with open(path, "rb") as f:
            with warnings.catch_warnings():
                # Los .p12 exportados por algunos navegadores/FNMT vienen en BER; se leen bien igualmente.
                warnings.filterwarnings("ignore", message="PKCS#12 bundle could not be parsed as DER")
                key, cert, extra = pkcs12.load_key_and_certificates(
                    f.read(), password.encode() if password else None)
        cert_pem = cert.public_bytes(Encoding.PEM) + b"".join(
            c.public_bytes(Encoding.PEM) for c in (extra or []))
        key_pem = key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption())
        return self._tmp(cert_pem), self._tmp(key_pem)

    def _tmp(self, data):
        fd, path = tempfile.mkstemp(suffix=".pem")
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.chmod(path, 0o600)
        self._tmpfiles.append(path)
        return path

    def close(self):
        self.session.close()
        for p in self._tmpfiles:
            try:
                os.remove(p)
            except OSError:
                pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    # --- SOAP ----------------------------------------------------------------
    @staticmethod
    def _limpia(texto):
        return escape(_INVALID_XML_CHARS.sub("", (texto or "").strip().upper()))

    @classmethod
    def _envelope(cls, contribuyentes):
        # Nombre es obligatorio en el XSD; para personas jurídicas puede ir vacío (§5.2).
        items = "".join(
            f"<vnif:Contribuyente><vnif:Nif>{cls._limpia(nif)}</vnif:Nif>"
            f"<vnif:Nombre>{cls._limpia(nombre)}</vnif:Nombre></vnif:Contribuyente>"
            for nif, nombre in contribuyentes
        )
        return (
            '<?xml version="1.0" encoding="UTF-8"?>'
            f'<soapenv:Envelope xmlns:soapenv="{NS_SOAP}" xmlns:vnif="{NS_ENT}">'
            f"<soapenv:Header/><soapenv:Body><vnif:VNifV2Ent>{items}</vnif:VNifV2Ent>"
            "</soapenv:Body></soapenv:Envelope>"
        ).encode("utf-8")

    @staticmethod
    def _parse(xml_bytes):
        """Devuelve [(nif, nombre, resultado)]. Se compara por nombre local porque los ejemplos
        de respuesta del manual mezclan http:// y https:// en el namespace de VNifV2Sal."""
        root = ET.fromstring(xml_bytes)
        for el in root.iter():
            if _local(el.tag) == "Fault":
                code = next((c.text for c in el if _local(c.tag) == "faultcode"), "")
                msg = next((c.text for c in el if _local(c.tag) == "faultstring"), "")
                raise VNifError(f"SOAP Fault {code}: {msg}".strip())
        out = []
        for el in root.iter():
            if _local(el.tag) == "Contribuyente":
                campos = {_local(c.tag): (c.text or "") for c in el}
                out.append((campos.get("Nif", ""), campos.get("Nombre", ""), campos.get("Resultado", "")))
        return out

    def _llamar(self, lote):
        r = self.session.post(self.endpoint, data=self._envelope(lote), timeout=self.timeout)
        # Los Fault llegan con HTTP 500: se parsea antes de mirar el código de estado.
        try:
            filas = self._parse(r.content)
        except ET.ParseError:
            r.raise_for_status()
            raise VNifError(f"Respuesta no XML (HTTP {r.status_code}): {r.text[:500]}")
        if len(filas) != len(lote):
            raise VNifError(f"Se enviaron {len(lote)} contribuyentes y se recibieron {len(filas)}")
        # Se empareja por posición: el NIF devuelto puede no coincidir con el enviado (§6.1, §6.2).
        return [ResultadoNif(n_in, nom_in, n, nom, res)
                for (n_in, nom_in), (n, nom, res) in zip(lote, filas)]

    def verificar(self, contribuyentes, tam_lote=MAX_POR_PETICION):
        """contribuyentes: iterable de (nif, nombre). Nombre puede ser '' para personas jurídicas."""
        contribuyentes = [(n, nom or "") for n, nom in contribuyentes]
        resultados = []
        for i in range(0, len(contribuyentes), tam_lote):
            resultados.extend(self._llamar(contribuyentes[i:i + tam_lote]))
        return resultados

    def verificar_uno(self, nif, nombre=""):
        return self.verificar([(nif, nombre)])[0]


def main():
    ap = argparse.ArgumentParser(description="Verificación de NIF contra la AEAT (VNifV2)")
    ap.add_argument("--cert", required=True, help="Certificado .pfx/.p12, o .crt/.cer/.pem (PEM o DER)")
    ap.add_argument("--key", help="Clave privada (.key/.pem) si va en fichero aparte del certificado")
    ap.add_argument("--password", help="Contraseña del .pfx/.p12 o de la clave (si se omite: $VNIF_CERT_PASSWORD o se pregunta)")
    ap.add_argument("--sello", action="store_true", help="Certificado de sello (usa www10)")
    ap.add_argument("--endpoint", help="Sobrescribe la URL del servicio")
    ap.add_argument("nif")
    ap.add_argument("nombre", nargs="?", default="",
                    help="Apellidos y nombre (obligatorio en personas físicas) o razón social")
    a = ap.parse_args()

    # Contraseña: --password, variable de entorno VNIF_CERT_PASSWORD, o se pide por teclado
    # (mejor no ponerla en la línea de comandos: queda en el historial de la shell).
    if a.password is None:
        a.password = os.environ.get("VNIF_CERT_PASSWORD")
    if a.password is None and a.cert.lower().endswith((".pfx", ".p12")):
        a.password = getpass.getpass("Contraseña del certificado: ")

    try:
        c = VNifClient(a.cert, a.key, a.password, endpoint=a.endpoint, sello=a.sello)
    except VNifError as e:
        raise SystemExit(f"Error: {e}")
    with c:
        r = c.verificar_uno(a.nif, a.nombre)
        print(f"NIF consultado: {r.nif_consultado}\nNIF devuelto:   {r.nif}\n"
              f"Nombre:         {r.nombre}\nResultado:      {r.resultado}")
        raise SystemExit(0 if r.identificado else 1)


if __name__ == "__main__":
    main()
