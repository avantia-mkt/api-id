import json
from mlistener import AbstractListener
import Elastic
import AEAT
import falcon


class FindListener(AbstractListener):
    """ Listens to requests to '/find' path """

    def __init__(self, logger_name='find'):
        super().__init__(logger_name)
        self.processes = []
        self.processes.append(Elastic.ElasticProcesss('queries.yml'))
        self.processes.append(AEAT.AEATProcess())

    def on_get(self, req, resp):
        """ GET method """
        resp.status = falcon.HTTP_200
        response = {}
        idtrans = req.context['idtrans']
        req.context['operationid'] = 'getFind'
        response['idtrans'] = idtrans
        response['input'] = {}
        response['results'] = []

        if req.get_header('data'):
            data = req.get_header('data')
            datajson = json.loads(data.lower())
            response['input'] = data
            req.context['input_data'] = data
            self.process(datajson, response, idtrans,req.context["client_name"])

        else:
            raise falcon.HTTPBadRequest()

        resp.body = json.dumps(response)

    def process(self, data, response, idtrans,clientename):
        for p in self.processes:
# evitar aeat si es cliente de portugal
            if str(p).find('AEAT.AEATProcess') == -1:
                for res in p.execute(data, idtrans,clientename):
                    response['results'].append(res)
