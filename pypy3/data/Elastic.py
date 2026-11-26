from elasticsearch import Elasticsearch
import json
import mprocess
import logging
import yaml
import copy


def total_hits(res):
    # ES 6 devuelve hits.total como número; ES 7+ como {"value": N, "relation": "eq"}.
    total = res["hits"]["total"]
    return total["value"] if isinstance(total, dict) else total


class ElasticProcesss(mprocess.Process):
    def __init__(self, queriesfile):
        self.es = Elasticsearch("elasticsearch:9200")
        self.queriesfile = queriesfile
        #self.consultas = self.buildQueries()

    def buildQueries(self,clientname):
        # PyYAML 6 obliga a indicar el Loader; safe_load basta para estos ficheros de configuración.
        with open(self.queriesfile, "r", encoding="utf-8") as stream:
            y = yaml.safe_load(stream)
        consultas = []
        for q in y:
            if clientname in q['clientes']:
                query = {}
                query["index"] = q["index"]
                query["result"] = {}
                query["result"]["index"] = q["index"]
                query["result"]["score"] = 0
                query["result"]["results"] = {}

                consulta = {}
                consulta["min_score"] = q["min_score"]
                consulta["size"] = q["size"]
                consulta["query"] = {}
                consulta["query"]["bool"] = {}

                should = []
                for f in q["fields"]:

                    s = {}
                    s["query"] = ""
                    s["minimum_should_match"] = f["min_match"]
                    s["boost"] = f["boost"]
                    if "_name" in f:
                        s["_name"] = f["_name"]
                    else:
                        s["_name"] = f["name"]
                    if "fuzzy" in f and f["fuzzy"] == True:
                        s["fuzziness"] = "AUTO"
                    query["result"]["results"][s["_name"]] = s["boost"]

                    saux = {}
                    saux["match"] = {}
                    saux["match"][f["name"]] = s
                    should.append(saux)

                consulta["query"]["bool"]["should"] = should
                query["qr"] = consulta
                consultas.append(query)
        return consultas

    def execute(self, data, idtrans,clientname,tipooperativa):
        self.consultas = self.buildQueries(clientname)
        resultados = []
        consultas = copy.deepcopy(self.consultas)
        for query in consultas:
            resultado = copy.deepcopy(query["result"])
            qr = query["qr"]
            for f in qr["query"]["bool"]["should"]:
                item = list(f["match"].values())[0]
                if item["_name"] in data:
                    item["query"] = data[item["_name"]]
            res = self.es.search(index=query["index"], body=qr)
            resultadoCampos = resultado["results"]
            if total_hits(res) == 0:
                for k, v in resultadoCampos.items():
                    resultadoCampos[k] = 0
                if clientname.find('_GI')!=-1:
                        resultadoCampos['address']=resultadoCampos.pop('fulladdress')
                if tipooperativa =='find':
                    rhit = {
                        "indexName": resultado["index"],
                        "score": 0,
                        "fieldWeights": resultadoCampos,
                    }
                else:
                    rhit = {
                        "indexName": resultado["index"],
                        "score": 0,
                        "fieldWeights": resultadoCampos,
                        "hit":"",
                    }
                resultados.append(rhit)
            else:
                for hit in res["hits"]["hits"]:
                    reg = {}
                    reg["index"] = hit.get("_type", "_doc")  # _type no existe en ES 8
                    reg["score"] = hit["_score"]
                    reg["matches"] = hit["matched_queries"]
                    reg["hit"] = hit["_source"]
                    rulesgdc={'firstname':0,'surname1':0,'surname2':0,'resto':0}
                    for k, v in resultadoCampos.items():
                        if k in hit["matched_queries"]:
                            resultadoCampos[k] = v
                            if k =='companyname' or k =='firstname':
                                rulesgdc['firstname']=1
                            if k =='surname1':
                                rulesgdc['surname1']= 1
                            if k == 'surname2':
                                rulesgdc['surname2'] =1
                            if k not in ['companyname','surname1','surname2','firstname']:
                                rulesgdc['resto']=rulesgdc['resto'] +1
                                
                        else:
                            resultadoCampos[k] = 0
                    if clientname.find('_GI')!=-1:
                        resultadoCampos['address']=resultadoCampos.pop('fulladdress')
                    if clientname !='GDC_rules':
                    #reglas generales
                        if (rulesgdc['firstname']!=0 or rulesgdc['surname1']!=0 or rulesgdc['surname2']!=0) and rulesgdc['resto']!=0:
                            if tipooperativa=='find':
                                rhit = {
                                    "indexName": resultado["index"],
                                    "score": hit["_score"],
                                    "fieldWeights": resultadoCampos,
                                }
                            else:
                                rhit = {
                                    "indexName": resultado["index"],
                                    "score": hit["_score"],
                                    "fieldWeights": resultadoCampos,
                                    "hit": reg,
                                }
                                
                        else:
                            for k, v in resultadoCampos.items():
                                resultadoCampos[k] = 0
                            if tipooperativa=='find':
                                rhit = {
                                    "indexName": resultado["index"],
                                    "score": 0,
                                    "fieldWeights": resultadoCampos,
                                }
                            else:
                                rhit = {
                                    "indexName": resultado["index"],
                                    "score": 0,
                                    "fieldWeights": resultadoCampos,
                                    "hit": "",
                                }
                    else:
                        #reglas especificas para españa y cliente gdc con reglas
                        if (rulesgdc['firstname']!=0 and rulesgdc['surname1']!=0 and rulesgdc['resto']!=0) \
                            or (rulesgdc['surname1']!=0 and rulesgdc['surname2']!=0 and rulesgdc['resto']!=0) \
                            or (rulesgdc['surname2']!=0 and rulesgdc['firstname']!=0 and rulesgdc['resto']!=0):
                            if tipooperativa=='find':
                                rhit = {
                                    "indexName": resultado["index"],
                                    "score": hit["_score"],
                                    "fieldWeights": resultadoCampos,
                                }
                            else:
                                rhit = {
                                    "indexName": resultado["index"],
                                    "score": hit["_score"],
                                    "fieldWeights": resultadoCampos,
                                    "hit":reg,
                                }
                                
                        else:
                            for k, v in resultadoCampos.items():
                                resultadoCampos[k] = 0
                            if tipooperativa=='find':
                                rhit = {
                                    "indexName": resultado["index"],
                                    "score": 0,
                                    "fieldWeights": resultadoCampos,
                                }
                            else:
                                rhit = {
                                    "indexName": resultado["index"],
                                    "score": 0,
                                    "fieldWeights": resultadoCampos,
                                    "hit":"",
                                }

                resultados.append(rhit)
        return resultados
    
    #Intentar eliminar executeprueba

    def executePrueba(self, data, idtrans,clientname):
        self.consultas = self.buildQueries(clientname)
        resultados = []
        consultas = copy.deepcopy(self.consultas)
        for query in consultas:
            resultado = copy.deepcopy(query["result"])
            qr = query["qr"]
            for f in qr["query"]["bool"]["should"]:
                item = list(f["match"].values())[0]
                if item["_name"] in data:
                    item["query"] = data[item["_name"]]
            res = self.es.search(index=query["index"], body=qr)
            resultadoCampos = resultado["results"]
            if total_hits(res) == 0:
                for k, v in resultadoCampos.items():
                    resultadoCampos[k] = 0
                rhit = {
                    "indexName": resultado["index"],
                    "score": 0,
                    "fieldWeights": resultadoCampos,
                }
                resultados.append(rhit)
            else:
                for hit in res["hits"]["hits"]:
                    reg = {}
                    reg["index"] = hit.get("_type", "_doc")  # _type no existe en ES 8
                    reg["score"] = hit["_score"]
                    reg["matches"] = hit["matched_queries"]
                    reg["hit"] = hit["_source"]
                    almenosdenominacion = 0
                    for k, v in resultadoCampos.items():
                        if k in hit["matched_queries"]:
                            resultadoCampos[k] = v
                            if k == "taxid":
                                almenosdenominacion += 1
                        else:
                            resultadoCampos[k] = 0
                    if almenosdenominacion > 0:
                        rhit = {
                            "indexName": resultado["index"],
                            "score": hit["_score"],
                            "fieldWeights": resultadoCampos,
                            "hit": reg,
                        }
                    else:
                        for k, v in resultadoCampos.items():
                            resultadoCampos[k] = 0
                        rhit = {
                            "indexName": resultado["index"],
                            "score": 0,
                            "fieldWeights": resultadoCampos,
                            "hit": reg,
                        }
                resultados.append(rhit)

        return resultados
