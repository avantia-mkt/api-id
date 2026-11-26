import jwt
class claves(object):
    def __init__(self):
        self.privateKey ='LorSanIni#181327'
        self.listaClientes =['Trulioo','GDC','DeyDe','Avantia','MailTecK','Avantia_Demo_18122017aa','GDC_1','RIU','GDC_PT','Experian_test','eliminar','GDC_rules','GDC_GI','REALE']
        self.listaClientesPublicKey =[]
    def generaPublicKey(self):
        for l in self.listaClientes:
            encoded = jwt.encode({'cliente': l}, self.privateKey, algorithm='HS256')
            self.listaClientesPublicKey.append({'cliente':l,'publicKey':encoded})
    def decodePublicKey(self,publickey):
        decoded = jwt.decode(publickey, self.privateKey, algorithm='HS256')
        return decoded
c = claves()
c.generaPublicKey()
for l in c.listaClientesPublicKey:
    print(l['publicKey'],c.decodePublicKey(l['publicKey']))


