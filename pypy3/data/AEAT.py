from bs4 import BeautifulSoup
import requests
import mprocess
import falcon
import random
import atexit
import os
import threading
import datetime
import unicodedata
from cryptography import x509
from vnif_client import VNifClient, VNifError

class AEAT(object):
    def __init__(self):
        self.postmodulos = {'ENIF': '', 'EAPELLIDO1': ''}
        self.postcenso = {
            'datosImportados': '',
            'radio1': 'on',
            'nif': '',
            'apellido': '',
            'Enviar1': 'Consultar'
        }
        # Pares certificado/clave disponibles. Solo se usan los vigentes: los caducados se descartan
        # solos al leer su fecha real de caducidad. Al renovar un certificado, añádelo a las dos listas.
        # (El de jmf caducó el 18/04/2026 y ya no está.)
        self.listacert = ['ssl/Certificado_Certificado_AMKS_Representante_hasta101227.pem']
        self.listakey = ['ssl/Clave_Certificado_AMKS_Representante_hasta101227.pem']
        # Certificado inicial. Cada consulta comprueba antes que siga vigente (usarCertificadoVigente).
        self.cert = self.listacert[0]
        self.key = self.listakey[0]
        self.headers = {
            'User-Agent':
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_10_1)\
                                            AppleWebKit/537.36 (KHTML, like Gecko) Chrome/39.0.2171.95 Safari/537.36',
            'Content-Type': 'application/x-www-form-urlencoded',
        }
        self.urlmodulos = 'https://www1.agenciatributaria.gob.es/es13/s/buncbunc007n'
        self.urlcenso = 'https://www1.agenciatributaria.gob.es/wlpl/BUGC-JDIT/Cnec'
        self.vnif_local = threading.local()  # clientes SOAP (VNifV2), uno por hilo y certificado
        self.caducidades = {}  # ruta del certificado -> fecha de caducidad (se lee una sola vez)
    def caducidad(self, ruta_cert):
        # Fecha de caducidad real del certificado (no la del nombre del fichero), o None si no se puede leer.
        if ruta_cert not in self.caducidades:
            try:
                with open(ruta_cert, 'rb') as f:
                    c = x509.load_pem_x509_certificate(f.read())
                caduca = getattr(c, 'not_valid_after_utc', None)  # cryptography >= 42
                if caduca is None:
                    caduca = c.not_valid_after.replace(tzinfo=datetime.timezone.utc)
            except (OSError, ValueError) as e:
                print('No se puede leer el certificado', ruta_cert, repr(e))
                caduca = None
            self.caducidades[ruta_cert] = caduca
        return self.caducidades[ruta_cert]

    def elegirCertificado(self):
        # Par (cert, key) de listacert/listakey elegido al azar entre los vigentes.
        # Descarta los caducados o ilegibles; se comprueba en cada elección, así que un proceso
        # de larga duración deja de usar un certificado en cuanto caduca.
        ahora = datetime.datetime.now(datetime.timezone.utc)
        vigentes = [(c, k) for c, k in zip(self.listacert, self.listakey)
                    if self.caducidad(c) and self.caducidad(c) > ahora]
        if not vigentes:
            print('No hay ningún certificado vigente para consultar la AEAT')
            raise falcon.falcon.HTTPFailedDependency(description='Public resource unavailable, try again later.')
        return random.choice(vigentes)

    def cambiarCertificado(self):
        self.cert, self.key = self.elegirCertificado()

    def usarCertificadoVigente(self):
        # Se llama al principio de cada consulta. Si el certificado actual ha caducado (o no se puede
        # leer), cambia a otro vigente; si no queda ninguno, elegirCertificado responde HTTP 424.
        # Así también /info/modulos, que no pasa por cambiarCertificado(), usa siempre uno válido.
        caduca = self.caducidad(self.cert)
        if not caduca or caduca <= datetime.datetime.now(datetime.timezone.utc):
            self.cambiarCertificado()
    def validoDNI(self, dni):
        tabla = "TRWAGMYFPDXBNJZSQVHLCKE"
        dig_ext = "XYZ"
        reemp_dig_ext = {'X': '0', 'Y': '1', 'Z': '2'}
        numeros = "1234567890"
        if len(dni) == 9:
            dig_control = dni[8]
            dni = dni[:8]
            if dni[0] in dig_ext:
                dni = dni.replace(dni[0], reemp_dig_ext[dni[0]])
            return len(dni) == len([n for n in dni if n in numeros]) \
                   and tabla[int(dni) % 23] == dig_control

        return False

    def consultarAEATModulos(self, datos):
        #resultado = {}
        res = {'nif':'','name':'','modulos':'N'}
        #fieldweights = {'nif': 0, 'surname1': 0}
        con,sin = 'áéíóúÁÉÍÓÚàèìòùÀÈÌÒÙäëïöüÄËÏÖÜ','aeiouAEIOUaeiouAEIOUaeiouAEIOU'
        trans = str.maketrans(con,sin)
        #print(datos['surname1'],requests.utils.quote(datos['surname1'].encode('latin-1')),requests.utils.quote(datos['surname1']),datos['surname1'].upper().translate(trans),requests.utils.quote(datos['surname1'].upper().translate(trans)))
        #print(requests.utils.quote(datos['surname1'].upper().translate(trans).encode('latin-1')))
        self.usarCertificadoVigente()
        self.postmodulos['ENIF'] = datos['nif'].upper()
        #self.postmodulos['EAPELLIDO1'] = requests.utils.quote(datos['surname1'].upper().translate(trans).encode('latin-1'))
        self.postmodulos['EAPELLIDO1'] = datos['surname1'].upper().translate(trans).encode('latin-1')
        #self.postmodulos['EAPELLIDO1'] ='ESPAÑA'
        # url = 'https://www1.agenciatributaria.gob.es/wlpl/BUGC-JDIT/Cnec?'\
        #    'datosImportados=&radio1=on&nif=' + str(nif) + '&apellido=&Enviar1=Consultar'
        try:
            req = requests.post(self.urlmodulos, cert=(self.cert, self.key), data=self.postmodulos, \
                            headers=self.headers, verify=True,timeout=40)
        except requests.Timeout:
            raise falcon.falcon.HTTPFailedDependency(description='Public resource unavailable, try again later.')
        # req = requests.get(url, timeout=12, cert=cert, verify=True)
        sopa = BeautifulSoup(req.content, 'html.parser',from_encoding='iso-8859-1')
        tb = sopa.find('table', {'border': '2'})
        if tb:
            tdsclaro = sopa.find_all('td', 'claro')
            if tdsclaro:
                res['nif'] = tdsclaro[0].text.strip()
                res['name'] = tdsclaro[1].text
                #fieldweights['nif'] = 0.5
                #fieldweights['surname1'] = 0.5
                h4 = sopa.find('h4')
                if h4:
                    if h4.text.find(
                            'no le resulta aplicable la retención establecida'
                    ) != -1 or h4.text.find(
                            'Por tratarse de una persona jurídica que no puede determinar su rendimiento neto por estimación objetiva'
                    ) != -1:
                        res['modulos'] = 'N'
                    else:
                        res['modulos'] = 'S'
        else:
            print('No hay contrib o el cif es erroneo')
        #resultado['fieldweights'] = fieldweights
        #resultado['hit'] = res
        return res

    def consultarAEATCenso(
            self, datos
    ):  # Modalidad 1 a uno. personas requiere dos apellidos, empresas solo el cif
        #resultado = {'nif': None, \
        #             'rzs': '', 'Delegacion': '', 'Administracion': '', 'Municipio': '', 'identificado': 'N'}
        resultado= {}
        self.usarCertificadoVigente()
        self.postcenso['nif'] = datos['nif']
        if datos['companyname']:
            self.postcenso['apellido'] = ''
        else:
            self.postcenso['apellido'] = datos['surname1']
        # self.postcenso['nif'] = datos[0].upper()
        # self.postcenso['apellido'] = datos[1].upper().replace(' ','%20')
        try:
            req = requests.post(
            self.urlcenso,
            cert=(self.cert, self.key),
            data=self.postcenso,
            headers=self.headers,
            verify=True,timeout=40)
        except requests.Timeout:
            raise falcon.falcon.HTTPFailedDependency(description='Public resource unavailable, try again later.')
        
        # La página viene en ISO-8859-15: sin indicarlo, 'Razón' o 'Delegación' no se reconocen.
        sopa = BeautifulSoup(req.content, 'html.parser', from_encoding='iso-8859-15')
        # Cada dato viene como 'Etiqueta: valor'. Se separa por los dos puntos en lugar de usar
        # posiciones fijas (li.text[6:]...), que ya no coinciden con el formato actual de la página.
        campos = {'nif': 'nif', 'razon social': 'rzs', 'delegacion': 'delegacion',
                  'administracion': 'administracion', 'municipio': 'municipio'}
        for li in sopa.find_all('li', {'class': 'ancho_99'}):
            texto = ' '.join(li.get_text().split())
            if ':' not in texto:
                continue
            etiqueta, valor = texto.split(':', 1)
            etiqueta = self.normalizar(etiqueta)
            if len(etiqueta) > 40:   # textos de instrucciones de la página, no datos
                continue
            for clave, campo in campos.items():
                if (etiqueta == clave if clave == 'nif' else clave in etiqueta):
                    resultado[campo] = valor.strip()
                    if campo == 'nif':
                        resultado['identificado'] = 'S'

        # Formato actual de la página: el nombre ya no viene en un campo propio, sino en el bloque de
        # avisos: 'La persona consultada ha sido identificada en el censo de la AEAT: NOMBRE'.
        # (Delegación, administración y municipio ya no aparecen en la página.)
        if 'nif' in resultado and not resultado.get('rzs'):
            for aviso in sopa.select('div.AEAT_bloque_avisos li'):
                texto = ' '.join(aviso.get_text().split())
                if 'ha sido identificad' in self.normalizar(texto) and ':' in texto:
                    resultado['rzs'] = texto.split(':', 1)[1].strip()
                    break

        noiden = sopa.find('ul', {'id': 'idUlAlertas'})
        if noiden:
            noidentificado = noiden.find('li')
            # La AEAT escribe 'No Identificado.' (con mayúscula); se compara sin distinguir mayúsculas.
            if noidentificado and 'no identificado' in noidentificado.text.lower():
                resultado['identificado'] = 'N'
        return resultado

    @staticmethod
    def normalizar(texto):
        # Minúsculas y sin tildes, para comparar etiquetas de la página.
        texto = unicodedata.normalize('NFKD', texto)
        return ''.join(c for c in texto if not unicodedata.combining(c)).strip().lower()

    def consultarAEATCensoSOAP(self, datos):
        # Misma consulta que consultarAEATCenso, pero por el servicio SOAP VNifV2.
        # Devuelve el mismo formato: 'nif' y 'rzs' solo si está identificado.
        # Empresas solo con el NIF; personas físicas con apellidos y nombre (VNifV2 los exige).
        resultado = {}
        if datos.get('companyname'):
            nombre = ''
        else:
            partes = [datos.get('surname1'), datos.get('surname2'), datos.get('name')]
            nombre = ' '.join(p.strip() for p in partes if p and p.strip())
        self.usarCertificadoVigente()
        try:
            r = self.clienteSOAP().verificar_uno(datos['nif'], nombre)
        except (requests.RequestException, VNifError):
            raise falcon.falcon.HTTPFailedDependency(description='Public resource unavailable, try again later.')
        if r.identificado:
            resultado['nif'] = r.nif.strip()
            resultado['rzs'] = r.nombre.strip()
            resultado['identificado'] = 'S'
        else:
            resultado['identificado'] = 'N'
        return resultado

    def clienteSOAP(self):
        # Un VNifClient por hilo y certificado (self.cert / self.key), reutilizado entre consultas.
        clientes = getattr(self.vnif_local, 'clientes', None)
        if clientes is None:
            clientes = self.vnif_local.clientes = {}
        if self.cert not in clientes:
            cliente = VNifClient(self.cert, self.key, pfx_password=os.environ.get('VNIF_CERT_PASSWORD'), timeout=40)
            atexit.register(cliente.close)  # borra los PEM temporales al terminar
            clientes[self.cert] = cliente
        return clientes[self.cert]


class AEATProcess(mprocess.Process):
    def __init__(self):
        self.ae = AEAT()

    def consultarCenso(self, data):
        # Primero consultarAEATCenso. Si falla, no identifica el NIF (no devuelve 'nif') o no trae
        # la razón social ('rzs', que execute necesita), segundo intento con consultarAEATCensoSOAP.
        r = None
        try:
            r = self.ae.consultarAEATCenso(data)
            if 'nif' in r and r.get('rzs'):
                return r
            print('Censo: no identificado por la web, se consulta por SOAP')
        except Exception as e:
            print('Censo: fallo en la consulta web, se consulta por SOAP:', repr(e))
        try:
            return self.ae.consultarAEATCensoSOAP(data)
        except Exception as e:
            print('Censo: fallo en la consulta SOAP:', repr(e))
            if r is not None:
                return r   # la web sí respondió (no identificado): se devuelve esa respuesta
            raise

    def execute(self, data, idtrans,clientname,tipo):
        resultado = {'indexName': 'aeatCenso', 'score': 0.0, 'fieldWeights': \
                {'nif': 0.0, 'companyname': 0.0, 'surname1': 0.0}}
        resp = []
        self.ae.cambiarCertificado()
        if 'nif' in data:
            if 'companyname' in data:
                r = self.consultarCenso(data)
                if 'nif' in r:
                    if tipo=='find':
                        resultado = {'indexName': 'aeatCenso', 'score': 1.0, 'fieldWeights': \
                            {'nif': 0.6, 'companyname': 0.4, 'surname1': 0.0}}
                    else:
                        resultado = {'indexName': 'aeatCenso', 'score': 1.0, 'fieldWeights': \
                            {'nif': 0.6, 'companyname': 0.4, 'surname1': 0.0},'hit':{'name':r['rzs']}}
            if 'surname1' in data:
                r = self.ae.consultarAEATModulos(data)
                if 'nif' in r:
                    if r['nif']!='':
                        if tipo=='find':
                            resultado = {'indexName': 'aeatCenso', 'score': 1.0, 'fieldWeights': \
                                {'nif': 0.6, 'companyname': 0.0, 'surname1': 0.4}}
                        else:
                            resultado = {'indexName': 'aeatCenso', 'score': 1.0, 'fieldWeights': \
                                {'nif': 0.6, 'companyname': 0.0, 'surname1': 0.4},'hit':{'name':r['name']}}
            if 'hit' not in resultado and tipo =="info":
                resultado['hit']=''
        elif tipo =='info':
            resultado['hit']=''
        resp.append(resultado)
        return resp
