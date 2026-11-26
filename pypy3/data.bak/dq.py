import re
class datacleansing(object):
    def dep_firstname(self,fn,country):
        firstname=''
        if country=='GI':
            firstname="".join(j[:1] for j in fn.upper().strip().split())
        if firstname =='':
            firstname =fn
        return firstname
    def dep_cpostal(self,cp,country):
        cpostal=''
        if country =='ES':
            for c in cp:
                if c.isdigit():
                    cpostal+=c
            if len(cpostal) in [4]:
                cpostal = '0'+cpostal
            elif len(cpostal) not in [5]:
                cpostal= ''
        else:
            cpostal=cp
        return cpostal
    def dep_city(self,cit):
        city=''
        if cit.isdigit():
            city=''
        else:
            city=cit.strip()
        return city
    def dep_apellidos(self,ape,country):
        apdict={'surname1':'','surname2':''}
        if country in ['ES','GI']:
            spapellidos =ape.split()
            if len(spapellidos)==1:
                apdict['surname1']=spapellidos[0]
            if len(spapellidos)==2:
                if len(spapellidos[0])==2 and len(spapellidos[1])>2:
                    apdict['surname1']=spapellidos[0]
                elif len(spapellidos[0])>2 and len(spapellidos[1])>2:
                    apdict['surname1']=spapellidos[0]
                    apdict['surname2']=spapellidos[1]
            # if len(spapellidos)==3:
            # 	if len(spapellidos[0])==2 and len(spapellidos[1])>2 and len(spapellidos[2])>2:
            # 		apdict['surname1']=spapellidos[0] + ' ' + spapellidos[1]
            # 		apdict['surname2']=spapellidos[2]
            # 	if len(spapellidos[0])>2 and len(spapellidos[1])==2 and len(spapellidos[2])>2:
            # 		apdict['surname1']=spapellidos[0]
            # 		apdict['surname2']=spapellidos[1] + ' ' + spapellidos[2]
            if len(spapellidos)==3:
                if len(spapellidos[0]) in [2,3] and len(spapellidos[1]) in [2,3] and len(spapellidos[2])>3:
                    apdict['surname1']=spapellidos[0] + ' ' + spapellidos[1] + ' ' + spapellidos[2]
                elif len(spapellidos[0]) in [2,3] and len(spapellidos[1]) >3 and len(spapellidos[2])>3:
                    apdict['surname1']=spapellidos[0] + ' ' + spapellidos[1]
                    apdict['surname2']=spapellidos[2]
                elif len(spapellidos[0]) >3 and len(spapellidos[1]) in [2,3] and len(spapellidos[2])>3:
                    apdict['surname1']=spapellidos[0]
                    apdict['surname2']=spapellidos[1] + ' ' + spapellidos[2]
                elif len(spapellidos[0]) >3 and len(spapellidos[1]) >3 and len(spapellidos[2])>3:
                    apdict['surname1']=spapellidos[0]
                    apdict['surname2']=spapellidos[1] + ' ' + spapellidos[2]
                else:
                    apdict['surname1']=spapellidos[0] + ' ' + spapellidos[1] + ' ' + spapellidos[2]

            if len(spapellidos)==4:
                if len(spapellidos[0])==2 and len(spapellidos[1]) in [2,3] and len(spapellidos[2])>2 and len(spapellidos[3])>2:
                    apdict['surname1']=spapellidos[0] + ' ' + spapellidos[1] + ' ' + spapellidos[2]
                    apdict['surname2']=spapellidos[3]
                elif len(spapellidos[0])>2 and len(spapellidos[1]) in [2] and len(spapellidos[2]) in [2,3] and len(spapellidos[3])>2:
                    apdict['surname1']=spapellidos[0]
                    apdict['surname2']=spapellidos[1]  + ' ' + spapellidos[2] + ' ' + spapellidos[3]
                elif len(spapellidos[0])in [2] and len(spapellidos[1]) in [2,3] and len(spapellidos[2])>2 and len(spapellidos[3])>2:
                    apdict['surname1']=spapellidos[0]  + ' ' + spapellidos[1] + ' ' + spapellidos[2]
                    apdict['surname2']=spapellidos[3]
                elif len(spapellidos[0])> 2 and len(spapellidos[1]) in [2] and len(spapellidos[2])>2 and len(spapellidos[3])>2:
                    apdict['surname1']=spapellidos[0]  + ' ' + spapellidos[1] + ' ' + spapellidos[2]
                    apdict['surname2']=spapellidos[3]
                elif len(spapellidos[0])> 2 and len(spapellidos[1])>2 and len(spapellidos[2]) in [2,3] and len(spapellidos[3])>2:
                    apdict['surname1']=spapellidos[0]
                    apdict['surname2']=spapellidos[1]   + ' ' + spapellidos[2] + ' ' + spapellidos[3]
                elif len(spapellidos[0])> 2 and len(spapellidos[1]) in [2,3] and len(spapellidos[2]) >2 and len(spapellidos[3])>2:
                    apdict['surname1']=spapellidos[0] + ' ' + spapellidos[1] + ' ' + spapellidos[2]
                    apdict['surname2']=spapellidos[3]
                elif len(spapellidos[0])> 2 and spapellidos[1]=='-' and len(spapellidos[2]) >2 and len(spapellidos[3])>2:
                    apdict['surname1']=spapellidos[0] + ' ' + spapellidos[1] + ' ' + spapellidos[2]
                    apdict['surname2']=spapellidos[3]
                elif len(spapellidos[0])in [2,3] and len(spapellidos[1]) >2 and len(spapellidos[2]) >2 and len(spapellidos[3])>2:
                    apdict['surname1']=spapellidos[0] + ' ' + spapellidos[1] 
                    apdict['surname2']=spapellidos[2] + ' ' + spapellidos[3]
                elif len(spapellidos[0]) in [2] and len(spapellidos[1]) >2 and len(spapellidos[2]) in [2] and len(spapellidos[3])>2:
                    apdict['surname1']=spapellidos[0] + ' ' + spapellidos[1]
                    apdict['surname2']=spapellidos[2]  + ' ' + spapellidos[3]
                else:
                    apdict['surname1']=spapellidos[0] + ' ' + spapellidos[1]
                    apdict['surname2']=spapellidos[2]  + ' ' + spapellidos[3]
            if len(spapellidos)==5:
                if len(spapellidos[0]) in [2] and len(spapellidos[1])>2 and len(spapellidos[2]) in [2] and len(spapellidos[3]) in [2,3] and len(spapellidos[4])> 2 :
                    apdict['surname1']=spapellidos[0] + ' ' + spapellidos[1]
                    apdict['surname2']=spapellidos[2]  + ' ' + spapellidos[3]  + ' ' + spapellidos[4]
                elif len(spapellidos[0]) in [2] and len(spapellidos[1])>2 and len(spapellidos[2])>2 and len(spapellidos[3]) in [2,3] and len(spapellidos[4])> 2 :
                    apdict['surname1']=spapellidos[0] + ' ' + spapellidos[1]
                    apdict['surname2']=spapellidos[2]  + ' ' + spapellidos[3]  + ' ' + spapellidos[4]
                elif len(spapellidos[0]) >2 and len(spapellidos[1]) in [2] and len(spapellidos[2]) in [2,3] and len(spapellidos[3]) >2 and len(spapellidos[4])> 2 :
                    apdict['surname1']=spapellidos[0] + ' ' + spapellidos[1] + ' ' +spapellidos[2]  + ' ' + spapellidos[3]
                    apdict['surname2']=spapellidos[4]
                elif len(spapellidos[0]) >2 and len(spapellidos[1]) > 2 and len(spapellidos[2])>2 and len(spapellidos[3])in [2] and len(spapellidos[4])> 2 :
                    apdict['surname1']=spapellidos[0] + ' ' + spapellidos[1]
                    apdict['surname2']= spapellidos[2]  + ' ' + spapellidos[3] + ' ' +spapellidos[4]
                elif len(spapellidos[0]) >2 and len(spapellidos[1]) > 2 and len(spapellidos[2]) in [2] and len(spapellidos[3])in [2,3] and len(spapellidos[4])> 2 :
                    apdict['surname1']=spapellidos[0]
                    apdict['surname2']=  spapellidos[1] + ' ' +spapellidos[2]  + ' ' + spapellidos[3] + ' ' +spapellidos[4]
                elif len(spapellidos[0]) >2 and len(spapellidos[1]) in [2] and len(spapellidos[2]) >2 and len(spapellidos[3])>2 and len(spapellidos[4])> 2 :
                    apdict['surname1']=spapellidos[0] + ' ' + spapellidos[1] + ' ' +spapellidos[2]
                    apdict['surname2']=  spapellidos[3] + ' ' +spapellidos[4]
                else:
                    apdict['surname1']=spapellidos[0]
                    apdict['surname2']= spapellidos[1]  + ' ' +  spapellidos[2]  + ' ' + spapellidos[3] + ' ' +spapellidos[4]
            if len(spapellidos)==6:
                if len(spapellidos[0]) in [2] and len(spapellidos[1]) in [2,3] and len(spapellidos[2])>2 and len(spapellidos[3]) in [2] and len(spapellidos[4]) in [2,3] and len(spapellidos[5])>2:
                    apdict['surname1']=spapellidos[0] + ' ' + spapellidos[1] + ' ' + spapellidos[2]
                    apdict['surname2']= spapellidos[3]  + ' ' + spapellidos[4] + ' ' +spapellidos[5]
                elif len(spapellidos[0]) >2 and len(spapellidos[1]) in [2,3] and len(spapellidos[2])>2 and len(spapellidos[3]) >2 and len(spapellidos[4]) in [2,3] and len(spapellidos[5])>2:
                    apdict['surname1']=spapellidos[0] + ' ' + spapellidos[1] + ' ' + spapellidos[2]
                    apdict['surname2']= spapellidos[3]  + ' ' + spapellidos[4] + ' ' +spapellidos[5]
                elif len(spapellidos[0]) >2 and len(spapellidos[1]) >2 and len(spapellidos[2])>2 and len(spapellidos[3]) in [2] and len(spapellidos[4]) in [2,3] and len(spapellidos[5])>2:
                    apdict['surname1']=spapellidos[0] + ' ' + spapellidos[1]
                    apdict['surname2']=spapellidos[2] + ' ' +spapellidos[3]  + ' ' + spapellidos[4] + ' ' +spapellidos[5]
            if len(spapellidos)==7:
                if len(spapellidos[0]) >2 and len(spapellidos[1]) in [2] and len(spapellidos[2]) >2 and len(spapellidos[3]) >2 and len(spapellidos[4]) in [2] and len(spapellidos[5]) in [2,3] and len(spapellidos[6]) >2:
                    apdict['surname1']=spapellidos[0] + ' ' + spapellidos[1] + ' ' + spapellidos[2]
                    apdict['surname2']= spapellidos[3]  + ' ' + spapellidos[4] + ' ' +spapellidos[5] + ' ' +spapellidos[6]
        else:
            apdict['surname1']=ape
                            
        return apdict
    def dep_address(self,dire,country):
        dirdep=''
        cadena = dire.upper()
        if country in ['ES']:

            reemplazar={'AVENIDA ':'','AVINGUDA ':'','PASAJE ':'','PASEO ':'','CALLE/':'','CALLE ':'','TRAVESIA ':'','TRAVESSERA ':'',\
                        'CARRER ':'','PASSEIG ':'','PASSATGE ':'','PLAÇA ':'','PLAZA ':'','PLAZOLETA ':'','PLAZUELA ':'',\
                        'RUA ':'','AVDA.':'','AVDA ':'','AV. ':'','AV ':'','CL\\':'','CL/':'','C\\':'','C/:':'','C/':'',\
                        }
            for k,v in reemplazar.items():
                cadena=cadena.replace(k,v)
            cadena=re.sub('[^A-Za-z0-9ÇçÑñÁÉÍÓÚÀÈÌÒÙ\'\s]+','', cadena)
            cadena=cadena.replace('  ',' ')
            cadena=cadena.strip()
            spcadena=cadena.split()
            for sp in spcadena:
                if sp.isalpha():
                    if len(sp)>=2:
                        dirdep+=sp.strip() +' '
                else:
                    resto=''
                    for s in sp:
                        if s.isalpha():
                            resto+=s
                        elif s=="'":
                            resto+=s
                        else:
                            break
                    if len(resto)>=2:
                        dirdep+= resto + ' '
                    break
            # if dire.find("'")!=-1:
            # 	print(dire,'---',dirdep,'----',cadena)
        elif country in ['GI']:
            listacalles=['Admirals Place',
            'Alameda Parade',
            'Arengos Palace Lane',
            'Bayside Road',
            'Bell Lane',
            'Benzimras Alley',
            'Boyd Street',
            'British Lines Road',
            'Buena Vista Road',
            'Calpe Road',
            'Cannon Lane',
            'Castle Road',
            'Castle Street',
            'City Mill Lane',
            'College Lane',
            'Cooperage Lane',
            'Cornwalls Lane',
            'Corral Road',
            'Cumberland Road',
            'Drinkwater Road',
            'Eastern Beach Road',
            'Emersons Place',
            'Engineer Lane',
            'Engineer Road',
            'Europa Advance Road',
            'Europa Point',
            'Europa Road',
            'Fish Market Road',
            'Flat Bastion Road',
            'Flint Road',
            'Forbes Road',
            'Gardiners Road',
            'Garrod Road',
            'Georges Lane',
            'Governors Lane',
            'Governors Street',
            'Halifax Road',
            'Heaton Road',
            'Highbury Terrace',
            'Horse Barrack Lane',
            'Hugo Road',
            'Irish Place',
            'King Street',
            'Kings Yard Lane',
            'Lancaster Road',
            'Leanse Place',
            'Library Street',
            'Lime Kiln Road',
            'Line Wall Road',
            'Lower Castle Road',
            "Lower Withams Road",
            'Lynchs Lane',
            'Main Street',
            'Marina Bay',
            'Market Lane',
            'Market Place',
            'Med Terrace',
            'Mons Calpe Road',
            'Naval Hospital Road',
            'North Pavilion Road',
            'Parliament Lane',
            'Pitmans Alley',
            'Police Barrack Lane',
            'Prince Edwards Road',
            'Queens Road',
            'Queens Street',
            'Reclamation Road',
            'Red Sands Road',
            'Rodgers Road',
            'Rosia Lane',
            'Rosia Road',
            'Sandpits Road',
            'Secretarys Lane',
            'Shackleton Road',
            'Signal Station Road',
            'Sir Herbert Miles Road',
            'Sortie Road',
            'South Barrack Road',
            'South Pavilion Road',
            'Spilsbury Road',
            'St Annes Road',
            'St Bernards Road',
            'St Josephs Road',
            'Sterling Road',
            'Tarik Road',
            'Toc H',
            'Linewall Road',
            'Transport Lane',
            'Triggie Road',
            'Tuckeys Lane',
            'Turnbulls Lane',
            'Upper Castle Road',
            'Upper Withams Road',
            'Victoria Stadium',
            'Victualling Office Lane',
            "Willis Road",
            'Windmill Hill Road',
            'Withams Road',
            'Varyl Begg Estate',
            'Europort Road',
            'Europort Avenue',
            'North Mole Road',
            'Devils Tongue Road',
            'Devils Tower Road',
            'Irish Town',
            'Hospital Steps',
            'Montagu Gardens Queensway',
            'Montagu Gardens',
            'Queensway',
            'Glacis Road',
            'Harbour Views Road',
            'Gowlands Ramp',
            'Laguna Estate',
            'Glacis Estate',
            'Library Ramp',
            'Tank Ramp',
            'Montagu Place',
            'Governors Parade',
            'Crutchetts Ramp',
            'Rosia Parade',
            'Town Range',
            'Naval Hospital Hill',
            'Scud Hill',
            'Serfatys Passage',
            'Ellerton Ramp',
            'Castle Steps',
            'Eliotts Battery',
            'Chichester Ramp',
            'Road to the Lines',
            'Green Lane',
            'Bishop Caruana Road',
            'South Barrack Ramp',
            'Ocean Village Avenue',
            'Carreras Passage',
            'New Passage',
            'Catalan Bay Road',
            'Catalan Bay',
            'Winston Churchill Avenue',
            'Williss Road',
            'Casemates Square',
            'Armstrong Steps',
            'Armstrongs Steps',
            'Hospital Ramp',
            'Lime Kiln Steps',
            'Rosia Dale',
            'Rosia Steps',
            'Cornwalls Parade',
            'Richardsons Passage',
            'Mount Road',
            'Tarik Passage',
            'Lopezs Ramp',
            'Gavinos Passage',
            'Smith Dorrien Avenue',
            'Castle Ramp',
            'Cumberland Steps',
            'Rosia Ramp',
            'Cumberland Steps',
            'Cathedral Square',
            'Frazers Ramp',
            'Hargraves Court',
            'Morellos Ramp',
            'Demayas Ramp',
            'Bishop Rapallos Ramp',
            'Acland Avenue',
            'Library Gardens',
            'Ansaldos Passage',
            'Europa Pass',
            'King George V Ramp',
            'Bacas Passage',
            'Gavinos Court',
            'Paradise Ramp',
            'Four Corners',
            'Devils Gap Road',
            'Chicardos Passage',
            'New Street',
            'Sunnyside Steps',
            'Abecasis Passage',
            'Giros Passage',
            'Daninos Ramp',
            'Benoliels Passage',
            'Shakerys Passage',
            'Williss Passage',
            'Engineers Lane',
            'Bakers Passage',
            'Hospital Hill',
            'Wilsons Ramp',
            'Tudurys Steps',
            'Boschettis Steps',
            'Church Lane',
            'Kiln Steps',
            'Parodys Passage',
            'Palace Gully',
            'Hargraves Parade',
            'Bados Steps',
            'Ashbourne Ramp',
            'Convent Place',
            'Rosia Cottage',
            'John Mackintosh Square',
            'Charles V Ramp',
            'Devils Tower Camp',
            'McPhails Passage',
            'Pavilion Road',
            'Schomberg',
            'Prince Edward Road',
            'Hargraves Ramp',
            'Parliament',
            'South Sheds Place',
            'Johnstones Passage',
            'Bados Passage',
            'Red Sands Lane',
            'Tangier View Lane',
            'Convent Ramp',
            'Barham Tower',
            'Bomb House Lane',
            'St Christophers Alley',
            'Rodgers Steps',
            'Hillside',
            'Europort',
            'Water Gardens Waterport Wharf',
            'South Barrack Parade',
            'Victualing Office Lane',
            'Lake Ramp',
            'Catalan Gardens',
            'Cornwalls']
            # for street in listacalles:
            #     if cadena.find(street.upper())!=-1:
            #         dirdep=street
            #         break
            if dirdep=='':
                dirdep=cadena
            
        return dirdep.strip()
    def validanif(self, ndni):
        dni=ndni.upper()
        resultado=''
        dni=re.sub('[^A-Za-z0-9]+','', dni)
        tabla = "TRWAGMYFPDXBNJZSQVHLCKE"
        dig_ext = "XYZ"
        reemp_dig_ext = {'X': '0', 'Y': '1', 'Z': '2'}
        numeros = "1234567890"
        if len(dni) == 9:
            dig_control = dni[8]
            dni = dni[:8]
            if dni[0] in dig_ext:
                dninumeros = dni.replace(dni[0], reemp_dig_ext[dni[0]])
            else:
                dninumeros=dni
            if len(dninumeros) == len([n for n in dninumeros if n in numeros]) and tabla[int(dninumeros) % 23] == dig_control:
                resultado=dni+''+dig_control
            #return len(dni) == len([n for n in dni if n in numeros]) and tabla[int(dni) % 23] == dig_control
        elif len(dni)==8 and dni.isnumeric():
            dig_control= tabla[int(dni) % 23]
            resultado = dni+''+dig_control
        elif len(dni)==7 and dni.isnumeric():
            dni='0'+dni
            dig_control= tabla[int(dni) % 23]
            resultado = dni+''+dig_control
        else:
            print('421 -dq.py que pasa',ndni)
        return resultado

# d=datacleansing()
# print(d.validanif('23315987J'))
