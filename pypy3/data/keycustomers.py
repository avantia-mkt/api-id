import jwt
class claves(object):
    def __init__(self):
        self.privateKey ='LorSanIni#181327'
        self.listaClientes =['Trulioo','GDC','DeyDe','Avantia','MailTecK','Avantia_Demo_18122017aa','GDC_1','RIU','GDC_PT','Experian_test','eliminar','GDC_rules','GDC_GI','REALE']
        self.listaClientesPublicKey =[]
    def generaPublicKey(self):
        for l in self.listaClientes:
            encoded = jwt.encode({'cliente': l}, self.privateKey, algorithm='HS256')
            if isinstance(encoded, bytes):  # PyJWT 1.x devuelve bytes, 2.x devuelve str
                encoded = encoded.decode('utf-8')
            self.listaClientesPublicKey.append({'cliente':l,'publicKey':encoded})
    def decodePublicKey(self,publickey):
        decoded = jwt.decode(publickey, self.privateKey, algorithms=['HS256'])
        return decoded


# Solo al ejecutar `python keycustomers.py`: antes se imprimían todos los tokens
# cada vez que arrancaba la API, porque mlistener.py importa este módulo.
if __name__ == '__main__':
    c = claves()
    c.generaPublicKey()
    for l in c.listaClientesPublicKey:
        print(l['publicKey'],c.decodePublicKey(l['publicKey']))


