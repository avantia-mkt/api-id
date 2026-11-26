import re
import json
from bs4 import BeautifulSoup
import requests



class infoempresa(object):
    def __init__(self):
        self.urlquery = 'https://www.infoempresa.com/es-es/es/buscar?gateway_id=ESP_0000&q='
        self.headers = {
            'User-Agent':
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_10_1)\
                                AppleWebKit/537.36 (KHTML, like Gecko) Chrome/39.0.2171.95 Safari/537.36',
            'Accept-Language':
            'es'
        }

    def load_url(self, cif, timeout):
        req = requests.get(
            self.urlquery + cif, headers=self.headers, timeout=timeout)
        sopa = BeautifulSoup(req.content, 'html.parser')
        return [req.url, sopa, cif]

    def load_url2(self, link, timeout):
        req = requests.get(link, headers=self.headers, timeout=timeout)
        sopa = BeautifulSoup(req.content, 'html.parser')
        return [req.url, sopa]

    def parseo(self, url, sopa, cif, op):
        #datos={'legalName':'','name':'','url':'','taxID':'','isicV4':'','foundingDate':'','description':'','latitude':'',\
        #        'longitude':'','telephone':'','addressRegion':'','addressLocality':'','postalCode':'',\
        #        'streetAddress':'','cnae':''}
        datos = {}
        seccion = sopa.find('section', {'id': re.compile('^search-companies')})
        if seccion:
            if seccion.find('ul'):
                aes = seccion.find('ul').find_all('a')
                cif = cif.lower()
                scif = cif.split()
                link = ''
                for a in aes:
                    cuenta = 0
                    rzs = a['title'].lower()
                    srzs = rzs.split()
                    for s in srzs:
                        if cif.find(s) != -1:
                            cuenta += 1
                    print(a['title'], a['href'], cuenta, cif)
                    if cuenta == len(scif):
                        link = 'https://www.infoempresa.com/' + a['href']
                if link != -1:
                    resultado = self.load_url2(link, 10)
                    datos = self.parseo(resultado[0], resultado[1], rzs, op)
                    return datos
                else:
                    return {'Mensaje': 'Multiples resultados'}

            else:
                return {}
        else:
            scs = sopa.find('script', {'type': 'application/ld+json'})
            if op == 1:
                if scs != -1:
                    cadena = scs.text
                    list = json.loads(cadena)
                    try:
                        geo = list['geo']
                        datos['latitude'] = geo['latitude']
                        datos['longitude'] = geo['longitude']
                    except:
                        datos['latitude'] = ''
                        datos['longitude'] = ''
                    try:
                        dire = list['address']
                        datos['telephone'] = dire['telephone']
                        datos['addressRegion'] = dire['addressRegion']
                        datos['addressLocality'] = dire['addressLocality']
                        datos['postalCode'] = dire['postalCode']
                        datos['streetAddress'] = dire['streetAddress']
                    except:
                        datos['telephone'] = ''
                    try:
                        datos['legalName'] = list['legalName']
                    except:
                        datos['legalName'] =''
                    try:
                        datos['name'] = list['name']
                    except:
                        datos['name'] =''
                    try:
                        datos['url'] = list['url']
                    except:
                        datos['url'] =''
                    try:
                        datos['nif'] = list['taxID']
                    except:
                        datos['nif'] =''
                    try:
                        datos['isicV4'] = list['isicV4']
                    except:
                        datos['isicV4'] = ''
                    try:
                        datos['foundingDate'] = list['foundingDate']
                    except:
                        datos['foundingDate'] = ''
                    try:
                        datos['description'] = list['description']
                    except:
                        datos['description'] = ''

                general = sopa.find(
                    'dl', {'class': re.compile('(datos-generales-visible)')})
                if general:
                    try:
                        dds = general.find_all('dd')
                        cnae = dds[6].text
                        cnaevalues = cnae.split('-')
                        datos['cnae'] = cnaevalues[0].strip()
                        datos['activity'] = cnaevalues[1].strip()
                    except:
                        datos['cnae'] = ''
                        datos['activity'] = ''
            elif op == 2:
                if scs != -1:
                    cadena = scs.text
                    list = json.loads(cadena)
                    datos['name'] = list['name']
                    datos['nif'] = list['taxID']

                general = sopa.find(
                    'dl', {'class': re.compile('(datos-generales-visible)')})
                if general:
                    try:
                        dds = general.find_all('dd')
                        dts = general.find_all('dt')
                        i = 1;
                        for dt in dts:
                            if dt.text=="CNAE":
                                cnae=dds[i].text
                            else:
                                i+=1
                                
                        #cnae = dds[6].text
                        cnaevalues = cnae.split('-')
                        datos['cnae'] = cnaevalues[0].strip()
                        datos['activity'] = cnaevalues[1].strip()
                    except:
                        datos['cnae'] = ''
                        datos['activity'] = ''
            return datos
