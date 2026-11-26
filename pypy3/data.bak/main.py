import json
import falcon
import AEAT
from falcon_cors import CORS
import infoempresa
from mauth import CustomJWTAuthBackend
import mauth
import findlisteners
import infolisteners
import initmiddleware
import mlogging
#JMF 110419
import validatelisteners
import geolisteners
# fin JMF 110419
#
# Main Method
#

loggingmiddleware = mlogging.LoggingMiddleware()

cors = CORS(
    allow_all_origins=True, allow_all_headers=True, allow_all_methods=True)
#JMF 110419 añado cliente RIU
clientes = ['Trulioo', 'GDC', 'DeyDe', 'Avantia', 'MailTecK', 'Avantia_Demo_18122017aa','GDC_1','RIU','GDC_PT','Experian_test','eliminar','GDC_rules','GDC_GI','REALE']
user_loader = lambda payload: payload['cliente'] if payload['cliente'] in clientes else None

auth_backend = CustomJWTAuthBackend(
    user_loader, verify_claims=[], required_claims=[])

auth_middleware = mauth.CustomFalconAuthMiddleware(
    auth_backend, exempt_routes=[], exempt_methods=[])

init_middleware = initmiddleware.InitMiddleware()

app = falcon.API(middleware=[
    loggingmiddleware, cors.middleware, auth_middleware, init_middleware
])

find = findlisteners.FindListener(logger_name='find')
info = infolisteners.InfoListener(logger_name='info')
infocnae = infolisteners.InfoElasticListener(1,logger_name='info-cnae')
infobusiness = infolisteners.InfoElasticListener(2,logger_name='info-business') #072020
#infocnaeall = infolisteners.InfoElasticListener(2, logger_name='info-cnae-all') #072020
infomodulos = infolisteners.InfoModulosListener(logger_name='info-modulos')
#JMF 110419
checkemail=validatelisteners.ValidateEmailListener(logger_name='validate-email')
geocoder=geolisteners.GeoListener(logger_name='geocoder')
#fin JMF 110419
app.add_route('/find', find)
app.add_route('/info', info)
app.add_route('/info/cnae', infocnae)
#app.add_route('/info/cnae/all', infocnaeall) 072020
app.add_route('/info/business', infobusiness) #072020
app.add_route('/info/modulos', infomodulos)
#JMF 11042019
app.add_route('/validate/email',checkemail)
app.add_route('/geo/geocoder',geocoder)
#fin JMF
