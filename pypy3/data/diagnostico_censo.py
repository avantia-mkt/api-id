"""
Diagnóstico del censo de la AEAT: prueba cada NIF con distintos nombres
en la consulta web (consultarAEATCenso) y en la SOAP (VNifV2).

Uso: rellena PERSONA y EMPRESA con datos reales y ejecuta
    python diagnostico_censo.py
"""
import time

import requests
from bs4 import BeautifulSoup

import AEAT as modulo_aeat
from AEAT import AEAT

# --- Datos a probar ---------------------------------------------------------------
PERSONA = {
    'nif': '53014686P',
    'variantes': {
        'solo NIF': '',
        '1 apellido': 'PIDAL',
        '2 apellidos': 'PIDAL GARCIA',
        'apellidos y nombre': 'PIDAL GARCIA IGNACIO BORJA',
    },
}
EMPRESA = {
    'nif': 'B12345678',                      # pon un CIF real
    'variantes': {
        'solo NIF': '',
        'razón social': 'NOMBRE EMPRESA SL',  # y su razón social
    },
}
PAUSA = 2   # segundos entre consultas, para no saturar el servicio de la AEAT

# --- Captura de la última respuesta web para mostrar el mensaje de la AEAT --------
_post_original = requests.post
ultima = {}


def _post_capturando(*args, **kwargs):
    ultima['respuesta'] = _post_original(*args, **kwargs)
    return ultima['respuesta']


modulo_aeat.requests.post = _post_capturando


def mensaje_web():
    r = ultima.get('respuesta')
    if r is None:
        return 'sin respuesta'
    sopa = BeautifulSoup(r.content, 'html.parser', from_encoding='iso-8859-15')
    alertas = sopa.find('ul', {'id': 'idUlAlertas'})
    if alertas and alertas.get_text(strip=True):
        return 'Alerta: ' + alertas.get_text(' ', strip=True)
    avisos = sopa.select('div.AEAT_bloque_avisos li')
    if avisos:
        return 'Aviso: ' + ' '.join(avisos[0].get_text().split())[:120]
    return f'HTTP {r.status_code}, sin alertas ni avisos'


# --- Pruebas ----------------------------------------------------------------------
ae = AEAT()
ae.cambiarCertificado()
print('Certificado:', ae.cert)

for titulo, caso in [('PERSONA', PERSONA), ('EMPRESA', EMPRESA)]:
    nif = caso['nif']
    print('\n' + '=' * 78)
    print(f'{titulo}  NIF {nif}')
    print('=' * 78)
    for nombre_variante, nombre in caso['variantes'].items():
        print(f'\n--- {nombre_variante}: "{nombre}"')

        # Web: con companyname vacío, consultarAEATCenso envía surname1 tal cual como nombre.
        ultima.clear()
        try:
            res = ae.consultarAEATCenso({'nif': nif, 'companyname': '', 'surname1': nombre})
            print(f'  WEB  -> {res}')
            print(f'          {mensaje_web()}')
        except Exception as e:
            print(f'  WEB  -> ERROR: {e!r}')
        time.sleep(PAUSA)

        # SOAP: se muestra el resultado literal de la AEAT (incluye 'No identificado-similar', etc.)
        try:
            r = ae.clienteSOAP().verificar_uno(nif, nombre)
            print(f'  SOAP -> resultado="{r.resultado}"  nif="{r.nif.strip()}"  nombre="{r.nombre.strip()}"')
        except Exception as e:
            print(f'  SOAP -> ERROR: {e!r}')
        time.sleep(PAUSA)