from bs4 import BeautifulSoup
import requests
import mprocess
import falcon
import random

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
        self.listacert = ['ssl/certificado_jmf_hasta18042026.pem','ssl/Certificado_Certificado_AMKS_Representante_hasta101227.pem']
        self.listakey = ['ssl/certificado_jmf_key_hasta18042026.pem','ssl/Clave_Certificado_AMKS_Representante_hasta101227.pem']
        self.cert = 'ssl/certificado_jmf_hasta18042026.pem'
        self.key = 'ssl/certificado_jmf_key_hasta18042026.pem'
        #self.cert = 'ssl/Certificado_Certificado_AMKS_Representante_hasta101227.pem'
        #self.key = 'ssl/Clave_Certificado_AMKS_Representante_hasta101227.pem'
        self.headers = {
            'User-Agent':
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_10_1)\
                                            AppleWebKit/537.36 (KHTML, like Gecko) Chrome/39.0.2171.95 Safari/537.36',
            'Content-Type': 'application/x-www-form-urlencoded',
        }
        self.urlmodulos = 'https://www1.agenciatributaria.gob.es/es13/s/buncbunc007n'
        self.urlcenso = 'https://www1.agenciatributaria.gob.es/wlpl/BUGC-JDIT/Cnec'
    def cambiarCertificado(self):
        i = random.randint(0, len(self.listacert) - 1)
        self.cert = self.listacert[i]
        self.key = self.listakey[i]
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
        # with pfx_to_pem('cerjmf.p12','LorSanIni181327') as cert:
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
        
        sopa = BeautifulSoup(req.content, 'html.parser')
        azul = sopa.find_all('li', {'class': 'ancho_99'})
        if azul:
            for li in azul:
                if li.text.find('NIF:') != -1:
                    resultado['nif'] = li.text[6:].strip()
                    resultado['identificado'] = 'S'
                if li.text.find('Nombre o Razón Social:') != -1:
                    resultado['rzs'] = li.text[24:].replace('  ', ' ').strip()
                if li.text.find('delegación:') != -1:
                    resultado['delegacion'] = li.text[13:].strip()
                if li.text.find('administración:') != -1:
                    resultado['administracion'] = li.text[16:].strip()
                if li.text.find('municipio:') != -1:
                    resultado['municipio'] = li.text[11:].strip()

        noiden = sopa.find('ul', {'id': 'idUlAlertas'})
        if noiden:
            noidentificado = noiden.find('li')
            if noidentificado:
                if noidentificado.text.find('No identificado'):
                    resultado['identificado'] = 'N'
        return resultado


class AEATProcess(mprocess.Process):
    def __init__(self):
        self.ae = AEAT()

    def execute(self, data, idtrans,clientname,tipo):
        resultado = {'indexName': 'aeatCenso', 'score': 0.0, 'fieldWeights': \
                {'nif': 0.0, 'companyname': 0.0, 'surname1': 0.0}}
        resp = []
        self.ae.cambiarCertificado()
        if 'nif' in data:
            if 'companyname' in data:
                r = self.ae.consultarAEATCenso(data)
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
