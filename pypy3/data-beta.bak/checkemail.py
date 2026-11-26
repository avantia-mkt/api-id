import requests
import json
import mprocess
import re
import sys
import unicodedata
import dns.resolver, dns.exception
import idna # implements IDNA 2008; Python's codec is only IDNA 2003
import unicodedata
import idna
class validateemail(object):
	def __init__(self, *args, **kwargs):
		self.ATEXT = r'a-zA-Z0-9_!#\$%&\'\*\+\-/=\?\^`\{\|\}~'
		self.DOT_ATOM_TEXT = '[' + self.ATEXT + ']+(?:\\.[' + self.ATEXT + ']+)*'
		self.ATEXT_UTF8 = self.ATEXT + u"\u0080-\U0010FFFF"
		self.DOT_ATOM_TEXT_UTF8 = '[' + self.ATEXT_UTF8 + ']+(?:\\.[' + self.ATEXT_UTF8 + ']+)*'
		self.ATEXT_HOSTNAME = r'(?:(?:[a-zA-Z0-9][a-zA-Z0-9\-]*)?[a-zA-Z0-9])'
		self.DEFAULT_TIMEOUT = 5
		if sys.version_info >= (3,):
			self.unicode_class = str
		else:
			self.unicode_class = unicode
			self.ATEXT = self.ATEXT.decode("ascii")
			self.DOT_ATOM_TEXT = self.DOT_ATOM_TEXT.decode("ascii")
			self.ATEXT_HOSTNAME = self.ATEXT_HOSTNAME.decode("ascii")
	def validate_email(self,email,allow_smtputf8=True,allow_empty_local=False,check_deliverability=True,timeout=5):
		resultado ={'local': None, 'smtputf8': False, 'domain': None, 'domain_i18n': None, 'mx': None, 'mx-fallback': False, 'email': None, 'email_ascii': None,'valido':0}
		if not isinstance(email,(str,self.unicode_class)):
			try:
				email=email.decode('ascii')
			except ValueError:
				
				return resultado
		parts = email.split('@')
		if len(parts)!=2:
			return resultado
		ret = { }
		try:
			ret.update(self.validate_email_local_part(parts[0], allow_smtputf8=allow_smtputf8, allow_empty_local=allow_empty_local))
			ret.update(self.validate_email_domain_part(parts[1]))
		except:
			return resultado
		if check_deliverability:
			try:
				ret.update(self.validate_email_deliverability(ret["domain"], ret["domain_i18n"], timeout))
			except:
				return resultado
		try:
			ret["email"] = ret["local"] + "@" + ret["domain_i18n"]
			if not ret["smtputf8"]:
				ret["email_ascii"] = ret["local"] + "@" + ret["domain"]
		except:
			return resultado
		if ret['email_ascii']!=None:
			if ret['mx']!=None:
				ret.update({'valido':1})
			else:
				ret.update({'valido':0})
		else:
			ret.update({'valido':0})
		return ret
	def validate_email_local_part(self,local, allow_smtputf8=True, allow_empty_local=False):
		resultado ={'local':None,'smtputf8':None}
		if len(local) == 0:
			if not allow_empty_local:
				
				return resultado
			else:
				return {"local": local,"smtputf8": False}
		if len(local) > 64:
			return resultado
		m= re.match(self.DOT_ATOM_TEXT + "$", local)
		if m:
			return {"local": local,"smtputf8": False}
		else:
			m = re.match(self.DOT_ATOM_TEXT_UTF8 + "$", local)			
			if not m:
				return resultado
			if not allow_smtputf8:
				return resultado
			local = unicodedata.normalize("NFC", local)
			return {'local':local,'smtputf8':True}
	def validate_email_domain_part(self,domain):
		resultado={'domain': None,'domain_i18n': None}
		if len(domain) == 0:
			return resultado
		try:
			domain = idna.uts46_remap(domain, std3_rules=False, transitional=False)
		except:
			return resultado
		if domain.endswith("."):
			return resultado
		if domain.startswith("."):
			return resultado
		if ".." in domain:
			return resultado
		try:
			domain = idna.encode(domain, uts46=False).decode("ascii")
		except:
			return resultado
		try:
			domain_i18n = idna.decode(domain.encode('ascii'))
		except:
			return resultado
		if len(domain) > 255:
			return resultado
		self.DOT_ATOM_TEXT = self.ATEXT_HOSTNAME + r'(?:\.' + self.ATEXT_HOSTNAME + r')*'
		m= re.match(self.DOT_ATOM_TEXT + "$", domain)
		if not m:
			return resultado
		if '.' not in domain:
			return resultado
		if not re.search(r"[A-Za-z]$", domain):
			return resultado
		return {'domain':domain,'domain_i18n':domain_i18n}
	def validate_email_deliverability(self,domain, domain_i18n, timeout=5):
		resultado = {'mx':None,'mx-fallback':None}
		try:
			resolver = dns.resolver.get_default_resolver()
			if timeout:
				resolver.lifetime= timeout
			try:
				response = dns.resolver.query(domain,'MX')
				mtas = sorted([(r.preference, str(r.exchange).rstrip('.')) for r in response])
				mx_fallback = False
			except(dns.resolver.NoNameservers, dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
				try:
					response = dns.resolver.query(domain, "A")
					mtas = [(0, str(r)) for r in response]
					mx_fallback = "A"
				except(dns.resolver.NoNameservers, dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
					try:
						response = dns.resolver.query(domain, "AAAA")
						mtas = [(0, str(r)) for r in response]
						mx_fallback = "AAAA"
					except(dns.resolver.NoNameservers, dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
						return resultado
		except:# dns.exception.Timeout:
			return resultado
		return {'mx':mtas,'mx-fallback':mx_fallback}
class checkemail(object):
	def __init__(self, *args, **kwargs):
		self.url_zerobounces='https://api.zerobounce.net/v2/validate'
		self.api_key_zerobounces = "d8a69e8b4e44478f92c5d206aa99c901"
		self.ip_address_zerobounces = '' #ip_address can be blank
	def zerobounces(self,datos):
		result={'test':None}
		email=datos['email'].lower()
		#revisar mascara
		vali= validateemail()
		dsin = vali.validate_email(email)
		if dsin['valido']== 1:
			params = {'email': email, 'api_key': self.api_key_zerobounces, 'ip_address':self.ip_address_zerobounces}
			response = requests.get(self.url_zerobounces, params=params)
			#print (json.loads(response.content))
			##strrespuesta =str(response.content)
			##strrespuesta= strrespuesta[2:-1]
			##print(strrespuesta)
			##resultado =json.loads(strrespuesta)
			#resultado =json.loads(response.json())
			resultado=json.loads(response.text)
			res=resultado['status']
			if res =='valid':
				result['test']= 3
			elif res =='invalid':
				result['test']= 1
			elif res =='catch-all':
				result['test']= 2
			elif res == 'unknown':
				result['test'] = 1
			elif res == 'spamtrap':
				result['test'] = 1
			elif res =='do_not_mail':
				result['test'] = 1
			elif res == 'abuse':
				result['test']= 1
		else:
			 result['test']=0
		return result
#JMF me parece que el process no siver para nada
class checkemailprocess(mprocess.Process):
	def __init__(self):
		self.ce = checkemail()

	def execute(self, data, idtrans,clientname):
		resultado = {'indexName': 'aeatCenso', 'score': 0.0, 'fieldWeights': \
				{'nif': 0.0, 'companyname': 0.0, 'surname1': 0.}}
		resp = []
		if 'email' in data:
			r= self.ce.zerobounces(data)
			if 'status' in r:
				resultado = {'test': r['status']}        
		resp.append(resultado)
		return resp
#test=checkemail()
#r=test.zerobounces({'email':'role_based_catch_all@example.com'})
#print(r)
