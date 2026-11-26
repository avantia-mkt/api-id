import requests
import json
import re
from bs4 import BeautifulSoup
import xmltodict
import urllib.parse
class geo(object):
	def __init__(self, *args, **kwargs):
		self.url='https://www.cartociudad.es/geocoder/api/geocoder/findJsonp?'
		#self.urlcatbylatlng='http://ovc.catastro.meh.es/ovcservweb/OVCSWLocalizacionRC/OVCCoordenadas.asmx/Consulta_RCCOOR_Distancia?'
		self.urlcatbylatlng='http://ovc.catastro.meh.es/ovcservweb/OVCSWLocalizacionRC/OVCCoordenadas.asmx/Consulta_RCCOOR?'
		self.urlbyrcscrap='https://www1.sedecatastro.gob.es/CYCBienInmueble/OVCListaBienes.aspx?'
	def parseodir(self,direccion):
		portal=''
		dep=  ''.join(e for e in direccion if e==' ' or e.isalnum())
		sdep= dep.split()
		for s in sdep:
			if s.isdigit():
				portal = s
				break
		return ([dep,portal])

	def geocode(self,datos):
		resultado ={'id':None,
		'province':None,
		'muni':None,
		'address':None,
		'postalCode':None,
		'poblacion':None,
		'geom':None,
		'tip_via':None,
		'lat':None,
		'lng':None,
		'portalNumber':None,
		'stateMsg':None,
		'state':None,
		'countryCode':None,
		'refCatastral':None,
		'clasecatastral':None,
		'usoprincipalcatastral': None,
		'tipocatastral':None,
		'supmediaconstruidacatastral': None,
		'supparcelacatastral': None,
		'antigcatastral': None,
		'instdeportivas': None,
		'instparking': None,
		'plantas': None,
		'countresidencial':None,
		'countcomercial': None,
		'countindustrial': None,
		'countoficinas': None,
		}
		try:
			address=datos['address']
			conref=datos['getrc']
			parseo =self.parseodir(address)
			params = {'q': parseo[0]}
			portaloriginal=parseo[1]
			response = requests.get(self.url, params=urllib.parse.urlencode(params))
			sopa= BeautifulSoup(response.content,'html.parser')
			strrespuesta =str(sopa)
			strrespuesta= strrespuesta[9:-1]
			ret =json.loads(strrespuesta)
			for k,v in ret.items():
				if k in resultado:
					resultado[k]= v
			if resultado['portalNumber']!=portaloriginal:
				resultado['portalNumber']=portaloriginal
			if 'id' in ret and conref in ['1','2']:
				try:
					params2= {'SRS':'EPSG:4326','Coordenada_X':ret['lng'],'Coordenada_Y':ret['lat']}
					respcatastro= requests.get(self.urlcatbylatlng, params=urllib.parse.urlencode(params2))
					o = xmltodict.parse(respcatastro.content)
					jo = json.dumps(o)
					a= json.loads(jo)
					rc1 =a['consulta_coordenadas']['coordenadas']['coord']['pc']['pc1']
					rc2= a['consulta_coordenadas']['coordenadas']['coord']['pc']['pc2']
					resultado['refCatastral']= rc1+rc2
					params3={'RC1':rc1,'RC2':rc2}
					if conref in ['2']:
						try:
							resplistarc18= requests.get(self.urlbyrcscrap,params=urllib.parse.urlencode(params3))
							if resplistarc18.history:
								resultado['tipocatastral']='Mono'
								sopa=BeautifulSoup(resplistarc18.content,'html.parser')
								dives=sopa.find_all('div','form-group')
								for di in dives:
									if di.text.find('Referencia catastral')!=-1:
										rf18=di.text.replace('Referencia catastral','')
										rf18=rf18.split()[0]
										resultado['refCatastral']= rf18
									if di.text.find('Clase')!=-1:
										clase=di.text.replace('Clase','')
										clase=clase.split()[0]
										resultado['clasecatastral']= clase
									if di.text.find('Uso principal')!=-1:
										uso=di.text.replace('Uso principal','')
										uso=uso.split()[0]
										resultado['usoprincipalcatastral']= uso
									if di.text.find('Superficie construida')!=-1:
										sup=di.text.replace('Superficie construida','')
										sup=sup.split()[0]
										sup=sup.replace('ayuda','')
										resultado['supmediaconstruidacatastral']= sup
									if di.text.find('Año construcción')!=-1:
										an=di.text.replace('Año construcción','')
										an=an.split()[0]
										resultado['antigcatastral']= an
									if di.text.find('Superficie gráfica')!=-1:
										supg=di.text.replace('Superficie gráfica','')
										supg=supg.split()[0]
										supg=supg.replace('ayuda','')
										resultado['supparcelacatastral']= supg
								partes= sopa.find('table',{'id':'ctl00_Contenido_tblLocales'})
								trs = partes.find_all('tr')
								pl='0'
								for tr in trs:
									if tr.text.find('DEPORTIVO')!=-1:
										resultado['instdeportivas']='S'
									if tr.text.find('APARCAMIENTO')!=-1:
										resultado['instparking']='S'
									sstr=BeautifulSoup(str(tr),'html.parser')
									spanes=sstr.find_all('span')
									pl=spanes[2].text
								resultado['plantas']=pl
								#falta esto
								# resultado['countresidencial']= residencial
								# 	resultado['countcomercial']=comercial
								# 	resultado['countindustrial']=industrial
								# 	resultado['countoficinas']=oficinas
								# 	resultado['antigcatastral']=antig
							else:
								sopa=BeautifulSoup(resplistarc18.content,'html.parser')
								dives =sopa.find_all('div','panel-heading')
								resultado['tipocatastral']='Multi'
								suppar=sopa.find('span',{'title':'Superficie gráfica'})
								resultado['supparcelacatastral'] = BeautifulSoup(str(suppar),'html.parser').text
								resultado['supparcelacatastral']=resultado['supparcelacatastral'].replace(' m2','')
								resultado['supparcelacatastral']=resultado['supparcelacatastral'].replace('.','')
								if dives:
									residencial=plazas=comercial=oficinas=industrial=plantas=0
									supmedia=0.0
									antig=''
									for d in dives:
										dire= d.find('span',{'title':'Localización'})
										sdire = BeautifulSoup(str(dire),'html.parser').text
										plt=sdire[sdire.find('Pl:')+3:sdire.find('Pt:')].strip()
										try:
											pltn=int(plt)
											if pltn >plantas:
												plantas=pltn
										except:
											pass
										uso= d.find('span',{'title':'Uso'})
										suso = BeautifulSoup(str(uso),'html.parser').text
										if suso.find('Residencial')!=-1:
											residencial+=1
										if suso.find('Estacionamiento')!=-1 or suso.find('Aparcamiento')!=-1:
											plazas+=1
										if suso.find('Comercial')!=-1:
											comercial+=1
										if suso.find('Oficinas')!=-1:
											oficinas+=1
										if suso.find('Industrial')!=-1:
											industrial+=1
										sup= d.find('span',{'title':'Superficie construida'})
										ssup = BeautifulSoup(str(sup),'html.parser').text.replace(' m2','')
										ssup=ssup.replace('.','')
										try:
											ssupn=int(ssup)
											if suso=='Residencial':
												supmedia+=ssupn
										except:
											pass
										coef= d.find('span',{'title':'Coeficiente de participación'})
										scoef = BeautifulSoup(str(coef),'html.parser').text
										antig= d.find('span',{'title':'Año construcción'})
										santig = BeautifulSoup(str(antig),'html.parser').text
										antig=santig
										a= d.find('a')
										sa = BeautifulSoup(str(a),'html.parser').text
									resultado['countresidencial']= residencial
									resultado['countcomercial']=comercial
									resultado['countindustrial']=industrial
									resultado['countoficinas']=oficinas
									resultado['antigcatastral']=antig
									if plazas>0:
										resultado['instparking']='S'
									if residencial>comercial or residencial>industrial:
										resultado['usoprincipalcatastral']='Residencial'
										resultado['clasecatastral']='Urbano'
									resultado['plantas']=plantas
									resultado['supmediaconstruidacatastral']=supmedia/resultado['countresidencial']
						except:
							#print('casca')
							pass
					#espor para distancias
					# for l in a['consulta_coordenadas_distancias']['coordenadas_distancias']['coordd']['lpcd']['pcd']:
					# 	refcat= l['pc']['pc1']+l['pc']['pc2']
					# 	print(refcat,l['dis'])
				except:
					pass

				return resultado
			else:
				return resultado
		except Exception as E:
			print(E.args)
			return resultado

