import time
import hashlib
import falcon

class InitMiddleware(object):
    def process_resource(self, req, resp, resource, *args, **kwargs):
        if req.context['client_key']:
            idtrans = '%s%s' % (time.time(), req.context['client_key'])
            transhash = hashlib.sha1(idtrans.encode("UTF-8")).hexdigest()
            req.context['idtrans']= transhash