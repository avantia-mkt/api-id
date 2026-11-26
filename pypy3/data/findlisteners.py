import json
from mlistener import AbstractListener
import Elastic
import AEAT
import falcon
from dq import datacleansing
from ftfy import fix_encoding
from ftfy import fix_text
import re


class FindListener(AbstractListener):
    """ Listens to requests to '/find' path """
    def __init__(self, logger_name='find'):
        super().__init__(logger_name)
        self.processes = []
        self.processes.append(Elastic.ElasticProcesss('queries.yml'))
        self.processes.append(AEAT.AEATProcess())
        self.tipo='find'

    def on_get(self, req, resp):
        """ GET method """
        resp.status = falcon.HTTP_200
        response = {}
        idtrans = req.context['idtrans']
        req.context['operationid'] = 'getFind'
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
            #self.process(datajson, response, idtrans,req.context["client_name"],self.tipo)
            self.process(datajson, response, idtrans,req.context["client_name"])

        else:
            raise falcon.HTTPBadRequest()

        resp.body = json.dumps(response)

    def process(self, data, response, idtrans,clientename):
        for p in self.processes:
# evitar aeat si es cliente de portugal
            if str(p).find('AEAT.AEATProcess') == -1:
                for res in p.execute(data, idtrans,clientename,self.tipo):
                    response['results'].append(res)
            elif clientename.find('_PT')==-1 and clientename.find('_GI')==-1:
                for res in p.execute(data, idtrans,clientename,self.tipo):
                    response['results'].append(res)
