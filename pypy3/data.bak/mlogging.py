import logging
from elasticsearch import Elasticsearch
from importlib import reload
import os
import falcon
import time
import hashlib
from io import StringIO
import requests
from datetime import datetime


def setup_logger(logger_name, log_file, level=logging.INFO):
    l = logging.getLogger(logger_name)
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

    dir = os.path.dirname(log_file)
    if not os.path.exists(dir):
        os.makedirs(dir)

    # fileHandler = logging.handlers.TimedRotatingFileHandler(
    #    log_file, when="midnight", interval=1
    # )
    # fileHandler.setFormatter(formatter)
    # fileHandler.suffix = "%d-%m-%Y.log"
    # log_stream = StringIO
    streamHandler = logging.StreamHandler()
    streamHandler.setFormatter(formatter)

    l.setLevel(level)
    # l.addHandler(fileHandler)
    l.addHandler(streamHandler)


class LoggingMiddleware(object):
    def __init__(self, *args, **kwargs):
        self.es = Elasticsearch("elasticsearch:9200")
    def process_request(self, req, resp):
        req.context["idtrans"] = None
        req.context["client_name"] = None
        req.context["client_key"] = None
        req.context["input_data"] = None
        req.context["operationid"] = None

    def process_response(self, req, resp, resource, req_succeeded):
        status_code = resp.status
        idtrans = req.context["idtrans"]
        client_ip = req.access_route
        client_name = req.context["client_name"]
        client_key = req.context["client_key"]
        operationid = req.context["operationid"]
        response = resp.body
        relative_uri = req.relative_uri

        output = "status_code: {0}, idtrans: {1}, client_ip: {2}, client_name: {3}, client_key: {4}, operationid: {5}, relative_uri: {6}, response: {7}".format(
            status_code,
            idtrans,
            client_ip,
            client_name,
            client_key,
            operationid,
            relative_uri,
            response,
        )
        reload(logging)
        log_stream = StringIO()
        logging.basicConfig(
            stream=log_stream,
            format="%(asctime)s | %(levelname)s | %(message)s",
            level=logging.INFO,
        )
        logging.Formatter.converter = time.gmtime
        logging.log(logging.INFO, output)
        log_output = str(log_stream.getvalue())
        #print(log_output)
        #res = self.es.search(index=query["index"], body=qr)
        #try:
        #    req = get("http://elasticsearch73:9200", log_output, 1)
        #except:
        #    print('no lo logro ingresar')
        log_stream.close()
        logging.shutdown()
        #JMF
        # fecha=str(datetime.now())
        # fecha=fecha.replace(' ','T')
        # registro=''
        # dictlog={'@timestamp':fecha,'idtrans_peticion':None,'status_code':None,'client_ip':None,'client_name':None,'operationid':None}
        # dictlog['status_code'] = resp.status
        # dictlog['idtrans_peticion'] = req.context["idtrans"]
        # dictlog['client_ip'] = req.access_route
        # dictlog['client_name'] = req.context["client_name"]
        # dictlog['operationid'] = req.context["operationid"]
        # #dictlog['response'] = resp.body
        # for k,v in dictlog.items():
        #     registro+='"%s":"%s",' %(k,v)
        # resultado=str(resp.body)
        # resultado=resultado.replace('"',"")
        # resultado='"' +resultado + '"'
        # resultado=resultado.replace('\\','')
        # #resultado=str(resp.body).replace('"',"")
        # #print(resultado)
        # registro='{'+registro+'"response":'+resultado+'}'
        # req=insert(registro,1)
        # F JMF
    #if req is None:
        reload(logging)
        logging.basicConfig(
            filename="logs.log",
            format="%(asctime)s | %(levelname)s | %(message)s",
            level=logging.INFO,
        )
        logging.Formatter.converter = time.gmtime
        logging.log(logging.INFO, output)
#JMF
def process_response_back(self, req, resp, resource, req_succeeded):
        fecha=str(datetime.now())
        fecha=fecha.replace(' ','T')
        registro=''
        dictlog={'@timestamp':fecha,'idtrans_peticion':None,'status_code':None,'client_ip':None,'client_name':None,'operationid':None}
        dictlog['status_code'] = resp.status
        dictlog['idtrans_peticion'] = req.context["idtrans"]
        dictlog['client_ip'] = req.access_route
        dictlog['client_name'] = req.context["client_name"]
        dictlog['operationid'] = req.context["operationid"]
        #dictlog['response'] = resp.body
        for k,v in dictlog.items():
            registro+='"%s":"%s",' %(k,v)
        resultado=str(resp.body)
        resultado=resultado.replace('"',"")
        resultado='"' +resultado + '"'
        resultado=resultado.replace('\\','')
        #resultado=str(resp.body).replace('"',"")
        #print(resultado)
        registro='{'+registro+'"response":'+resultado+'}'
        #regitro='{'+ registro + '"response":"' +resultado +'"}'
        #print('---',registro)
        req=insert(registro,1)

def get(url, data, retries):
    try:
        headers = {'Content-Type': 'application/json',}
        retries = retries - 1
        return requests.get(
            url, data=data, headers=headers #headers={"Content-Type": "plain/text"}
        )
    except Exception:
        # sleep for a bit in case that helps
        time.sleep(1)
        # try again
        if retries > 0:
            return get(url, data, retries)
        else:
            return None
#JMF
def insert(data,retries):
    try:
        #print(data)
        headers = {'Content-Type': 'application/json',}
        print('estos son los datos',data)
        req=requests.post('http://elasticsearch:9200/log_transacciones/_doc/', headers=headers, data=data)
        #print(req.status_code,req.url)
    except Exception as E:
        print(E.args)
        time.sleep(1)
        if retries >0:
            return insert(data,retries)
        else:
            print('no lo logro')
            return None
