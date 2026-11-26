import json
from mlistener import AbstractListener
import falcon
import yaml
#JMF 11042019
import checkemail
class ValidateEmailListener(AbstractListener):
    def __init__(self, logger_name='validate-email'):
        super().__init__(logger_name)

    def on_get(self, req, resp):
        """ GET method """
        resp.status = falcon.HTTP_200
        response = {}
        req.context['operationid'] = 'getValidateEmail'

        idtrans = req.context['idtrans']
        response['idtrans'] = idtrans
        #JMF 11042019llamar a la clase de checkemail
        #ae = AEAT.AEAT()
        ch=checkemail.checkemail()
        datos = {'email': ''}
        if req.get_param('email'):
            datos['email'] = req.get_param('email')
        else:
            raise falcon.HTTPBadRequest('Bad Request',
                                        ' email needed')
        response['input'] = datos
        resultado = ch.zerobounces(datos)
        response['result'] = resultado
        resp.body = json.dumps(response)
