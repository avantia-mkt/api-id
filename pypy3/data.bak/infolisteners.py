import json
from mlistener import AbstractListener
import Elastic
import AEAT
import falcon
#import infoempresa
from ftfy import fix_encoding
from ftfy import fix_text
import re
from dq import datacleansing


class InfoListener(AbstractListener):
    """ Listens to requests to '/info' path """

    def __init__(self, logger_name='info'):
        super().__init__(logger_name)
        self.processes = []
        self.processes.append(Elastic.ElasticProcesss('queries.yml'))
        self.processes.append(AEAT.AEATProcess())
        self.tipo='info'

    def on_get(self, req, resp):
        """ GET method """
        resp.status = falcon.HTTP_200
        response = {}
        req.context['operationid'] = 'getInfo'
        idtrans = req.context['idtrans']
        response['idtrans'] = idtrans
        response['input'] = {}
        response['results'] = []
        country='ES'
        if req.context["client_name"].find('_GI')!=-1:
            country='GI'
        elif req.context["client_name"].find('_PT')!=-1:
            country='PT'
        else:
            country='ES'
        #print('39 info',country)
        if req.get_header('data'):
            data = req.get_header('data')
            data = data.replace(' "','"')
            datajson = json.loads(data.lower())
            dc=datacleansing()
            if 'firstname' in datajson:
                datajson['firstname'] = dc.dep_firstname(datajson['firstname'],country)
            if 'zipcode' in datajson:
                datajson['zipcode']=dc.dep_cpostal(datajson['zipcode'],country)
            if 'address' in datajson:
                if country=='GI':
                    datajson['fulladdress']=dc.dep_address(datajson['address'],country)
                else:
                    datajson['address']=dc.dep_address(datajson['address'],country)
            if 'nif' in datajson:
                #nifdat=(datajson['nif'])
                #datajson['nif']=dc.validanif(nifdat)
                datajson['nif']=dc.validanif(datajson['nif'])
            elif 'taxid' in datajson:
                datajson['nif']=dc.validanif(datajson['taxid'])
            if 'city' in datajson:
                datajson['city']=dc.dep_city(datajson['city'])
            # trabajamos los surnames
            if 'surname1' in datajson and 'surname2' in datajson:
                if datajson['surname1'] !='' and datajson['surname2']!='':
                    if datajson['surname1'].strip().upper() == datajson['surname2'].strip().upper():
                        datajson['surname2']=''
                elif datajson['surname1'] !='':
                    apellidos=dc.dep_apellidos(datajson['surname1'],country)
                    if apellidos['surname1']!=None:
                        datajson['surname1']=apellidos['surname1']
                        datajson['surname2']=apellidos['surname2']
            elif 'surname1' in datajson and 'surname2' not in datajson:
                apellidos=dc.dep_apellidos(datajson['surname1'],country)
                if apellidos['surname1']!=None:
                    datajson['surname1']=apellidos['surname1']
                    datajson['surname2']=apellidos['surname2']
            elif  'surname1' not in datajson and 'surname2' in datajson:
                apellidos=dc.dep_apellidos(datajson['surname2'],country)
                if apellidos['surname1']!=None:
                    datajson['surname1']=apellidos['surname1']
                    datajson['surname2']=apellidos['surname2']
            response['input'] = data
            req.context['input_data'] = data
            #print(datajson,'---------------------------------')
            self.process(datajson, response, idtrans,req.context["client_name"])
        else:
            raise falcon.HTTPBadRequest()
        resp.body = json.dumps(response)

    def process(self, data, response, idtrans,clientename):
        for p in self.processes:
            if str(p).find('AEAT.AEATProcess') == -1:
                for res in p.execute(data, idtrans,clientename,self.tipo):
                    response['results'].append(res)
            elif clientename.find('_PT')==-1 and clientename.find('_GI')==-1:
                for res in p.execute(data, idtrans,clientename,self.tipo):
                    response['results'].append(res)
            #for res in p.executePrueba(data, idtrans,clientname):
            #	response['results'].append(res)


class InfoModulosListener(AbstractListener):
    def __init__(self, logger_name='info.modulos'):
        super().__init__(logger_name)

    def on_get(self, req, resp):
        """ GET method """
        resp.status = falcon.HTTP_200
        response = {}
        req.context['operationid'] = 'getInfoModulos'

        idtrans = req.context['idtrans']
        response['idtrans'] = idtrans
        ae = AEAT.AEAT()
        datos = {'nif': '', 'surname1': ''}
        if req.get_param('nif') and req.get_param('surname1'):
            dc=datacleansing()
            datos['nif'] = dc.validanif(fix_text(req.get_param('nif')))
            print('113 infolistener.py ',datos['nif'],req.get_param('nif'))
            datos['surname1'] = fix_text(req.get_param('surname1'))
        else:
            raise falcon.HTTPBadRequest('Bad Request',
                                        'Nif and surname1 needed')
        response['input'] = datos
        resultado = ae.consultarAEATModulos(datos)
        response['result'] = resultado
        resp.body = json.dumps(response)


""" class InfoCnaeListener(AbstractListener):
    def __init__(self, op=2, logger_name='infoempresa'):
        super().__init__(logger_name)
        self.op = op

    def on_get(self, req, resp):
        # GET method
        resp.status = falcon.HTTP_200
        response = {}
        if self.op == 2:
            req.context['operationid'] = 'getInfoCnae'
        else:
            req.context['operationid'] = 'getInfoCnaeAll'

        idtrans = req.context['idtrans']
        response['idtrans'] = idtrans

        inp = {}
        res = {}
        fieldweights = {'nif': 0, 'business': 0}

        if req.get_param('nif'):
            inp['nif'] = req.get_param('nif')
            scrap = infoempresa.infoempresa()
            resultado = scrap.load_url(req.get_param('nif'), 10)
            datos = scrap.parseo(resultado[0], resultado[1], resultado[2],
                                 self.op)
            if datos:
                fieldweights['nif'] = 1
            res['fieldweights'] = fieldweights
            res['hit'] = datos
            response['input'] = inp
            response['result'] = res
        elif not req.get_param('nif') and req.get_param('business'):
            inp['business'] = req.get_param('business')
            scrap = infoempresa.infoempresa()
            resultado = scrap.load_url(req.get_param('business'), 10)
            datos = scrap.parseo(resultado[0], resultado[1], resultado[2],
                                 self.op)
            if datos:
                fieldweights['business'] = 1
            res['fieldweights'] = fieldweights
            res['hit'] = datos
            response['input'] = inp
            response['result'] = res
        else:
            resp.status = falcon.HTTP_400
            response['error'] = 'Wrong Input'

        resp.body = json.dumps(response) """


class InfoElasticListener(AbstractListener):
    # este es para datos de empresa
    """ Listens to requests to '/find' path """
    def __init__(self, op=1, logger_name='infoempresa'):
    #def __init__(self,logger_name='infoempresa'):
        super().__init__(logger_name)
        self.elastic = Elastic.ElasticProcesss('infocnae.yml')
        self.op = op
    def on_get(self, req, resp):
        """ GET method """
        resp.status = falcon.HTTP_200
        response = {}
        if self.op == 1:
            req.context['operationid'] = 'getInfoCnae'
        else:
            req.context['operationid'] = 'getInfoBusiness'
        idtrans = req.context['idtrans']
        response['idtrans'] = idtrans
        response['input'] = {}
        data = {}
        datajson = {}
        if req.get_param('nif'):
            data['nif'] = req.get_param('nif')
            datajson['taxid'] = req.get_param('nif')
            if req.get_param('business'):
                data['business'] = req.get_param('business')
                datajson['name'] = req.get_param('business')
        else:
            raise falcon.HTTPBadRequest()
        
        response['input'] = data
        result = self.elastic.executePrueba(datajson, idtrans,req.context["client_name"])
        #print('207',result)
        response['result'] = {}
        response['result']['fieldweights'] = {}
        response['result']['hit'] = {}
        if 'hit' in result[0] and result[0]['fieldWeights']['taxid']!=0:
            fieldweights={'nif':result[0]['fieldWeights']['taxid'],'business':result[0]['fieldWeights']['name']}
            # if 'nif' in data:
            #     fieldweights = {"nif": 1, "business": 0}
            # elif 'business' in data:
            #     fieldweights = {"nif": 0, "business": 1}
            # print('215 info',fieldweights)
            res = result[0]['hit']['hit']
            #print(res)

            if self.op == 1:
                response['result']['hit']['name'] = res['name']
                response['result']['hit']['nif'] = res['taxid']
                #if res['cnaefull'] is not None:
                if res['codcnae'] is not None:
                    response['result']['hit']['cnae'] = res['codcnae']
                    response['result']['hit']['activity'] = res['litcnae']
                else:
                    response['result']['hit']['cnae'] = ''
                    response['result']['hit']['activity'] = ''
            elif self.op ==2:
                response['result']['hit']['latitude'] = res['latitude']
                response['result']['hit']['longitude'] = res['longitude']
                response['result']['hit']['telephone'] = res['telephone']
                response['result']['hit']['addressRegion'] = res[
                    'addressregion']
                response['result']['hit']['addressLocality'] = res[
                    'addresslocality']
                response['result']['hit']['postalCode'] = res['postalcode']
                response['result']['hit']['streetAddress'] = res[
                    'streetaddress']
                response['result']['hit']['legalName'] = res['legalname']
                response['result']['hit']['name'] = res['name']
                response['result']['hit']['url'] = res['url']
                response['result']['hit']['nif'] = res['taxid']
                response['result']['hit']['isicV4'] = res['isicv4']
                response['result']['hit']['foundingDate'] = res[
                    'foundingdate']
                #response['result']['hit']['description'] = res['description']
                #if res['cnaefull'] is not None:
                if res['codcnae'] is not None:
                    response['result']['hit']['cnae'] = res['codcnae']
                    response['result']['hit']['activity'] = res['litcnae']
                else:
                    response['result']['hit']['cnae'] = ''
                    response['result']['hit']['activity'] = ''
        else:
            fieldweights = {"nif": 0, "business": 0}
            response['result']['hit'] = {}
        response['result']['fieldweights'] = fieldweights
        resp.body = json.dumps(response)
