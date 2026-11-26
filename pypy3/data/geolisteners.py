import json
from mlistener import AbstractListener
import falcon
import yaml
#JMF 11042019
import geocoder
class GeoListener(AbstractListener):
    def __init__(self, logger_name='geocoder'):
        super().__init__(logger_name)

    def on_get(self, req, resp):
        """ GET method """
        resp.status = falcon.HTTP_200
        response = {}
        req.context['operationid'] = 'getGeocodeAddress'

        idtrans = req.context['idtrans']
        response['idtrans'] = idtrans
        #JMF 11042019llamar a la clase de checkemail
        #ae = AEAT.AEAT()
        gc=geocoder.geo()
        datos = {'address': '','getrc':0}
        if req.get_param('address') and req.get_param('getrc'):
            datos['address'] = req.get_param('address')
            datos['getrc'] = req.get_param('getrc')
        else:
            raise falcon.HTTPBadRequest('Bad Request',
                                        ' address needed')
        response['input'] = datos
        resultado = gc.geocode(datos)
        response['result'] = resultado
        resp.body = json.dumps(response)
