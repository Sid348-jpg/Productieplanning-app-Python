"""Maakt verzonnen importbestanden voor de plaatjes van Gegevensbeheer (in uit/imports)."""
import os, openpyxl, datetime as dt
MAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uit', 'imports')
os.makedirs(MAP, exist_ok=True)
os.chdir(MAP)
def vast(naam, koppen, rijen, extra=()):
    br = [max([len(k)] + [len(str(r[i])) for r in rijen]) + 2 for i, k in enumerate(koppen)]
    regel = lambda r: "".join(str(v).ljust(b) for v, b in zip(r, br)).rstrip()
    open(naam, "w", encoding="utf-8").write("\n".join(regel(r) for r in [koppen] + rijen) + "\n")
art = [("F.1001.10","Voorbeeld as 40 mm"),("F.1002.10","Voorbeeld tandwiel z=32"),("F.1003.10","Voorbeeld wormwiel"),("F.1004.10","Voorbeeld huis")]
vast("OI_INPRO.txt", ["ProductieNummer","Artikelnummer","Omschrijving","Bestelhoeveelheid","Gereed","Leverdatum","Datum invoer","Status"],
     [["90001/001",*art[0],120,0,"05-12-2026","01-11-2026","7"],["90002/001",*art[1],200,80,"10-12-2026","03-11-2026","7"],
      ["90021/001",*art[2],150,0,"15-01-2027","04-12-2026","6"],["90022/001",*art[3],60,60,"01-12-2026","02-11-2026","X"]])
vast("WB_WEEKBEZ.txt", ["Status","Projectnummer","Klantnaam","Productienummer","Artikelnummer","Omschrijving","Theoretische StartDatum","LevDat","Startdatum volgend","Uren","Seriegrootte","Bewerkingsplaats","Cyclustijd","Doorlooptijd","Insteltijd","Weeknummer"],
     [["7","1","Voorbeeld",f"9000{i}/001",*art[i-1],"07-12-2026","18-12-2026","14-12-2026",u,100,p,"4","5","60","2026-50"] for i,(p,u) in enumerate([("DR0042","8"),("DR004","16"),("DR0043","20,5"),("FR003","22")],1)])
vast("AO_TIJDR.txt", ["Mannummer","Naam","Klokreden","Bewerkingsplaats","AO_PLANPLACE","Jaar-Wk","Datum","Starttijd","Gewerkte tijd","Uursoort","Calculatienummer","Projectnummer"],
     [["1","Jan Voorbeeld","-",p,"-",w,d,"07:00",u,"N","-","1"] for p,w,d,u in [("DR004","2026-50","07-12-2026","7,5"),("FR003","2026-50","07-12-2026","8"),("VT002","2026-51","14-12-2026","6,25")]])
kop = ["Artikel nummer","Artikel Omschrijving","Voorraad","Reserveringen","Min.Voorr","Kostprijs","Verkoopprijs"]
vast("LM_MAT.txt", kop, [[*art[0],40,60,40,"€ 11,5000","€ 20,0000"],[*art[1],18,40,50,"€ 14,2500","€ 25,0000"],[*art[2],120,30,60,"€ 18,0000","€ 31,0000"],[*art[3],25,10,25,"€ 0,0000","€ 0,0000"]])
vast("LM_MAT_VERVALLEN.txt", kop, [["F.0901.10","Voorbeeld oude as",0,0,0,"€ 9,7500","€ 0,0000"],["F.0902.10","Voorbeeld oud huis",0,0,0,"€ 31,0000","€ 0,0000"]])
vast("DO_ORDER.txt", ["Productienummer","Artikelnummer","Omschrijving","Status","InProductieDatum","Productie gereed","Leverdatum","Seriegrootte","BestelHoeveelheid","Geproduceerd"],
     [["80901/001",*art[0],"X","02-11-2026","20-11-2026","27-11-2026",100,100,100],["80902/001",*art[1],"D","09-11-2026","30-11-2026","04-12-2026",80,80,78],["90001/001",*art[0],"7","01-11-2026","10-12-2026","15-12-2026",120,120,0]])
k = ["Status","Artikelnummer","Omschrijving","Geproduceerd","Productie gereed","Klantnaam","Projectnummer","Productienummer","Leverdatum","Seriegrootte"]
r = [["7","P.GW10.VB1","GW10 voorbeeldmotor","0","14-12-2026","Klant Voorbeeld BV","P-1","91001/001","18-12-2026","6"],
     ["7","P.THG25.VB1","THG25 voorbeeldheugel","8","15-12-2026","Klant Voorbeeld BV","P-2","92002/001","18-12-2026","20"],
     ["X","P.GW40.VB1","GW40 voorbeeldreductor","4","01-12-2026","Klant Voorbeeld BV","P-3","91003/001","04-12-2026","4"]]
open("CalcWerkVB.csv","w",encoding="utf-8").write("\n".join(";".join(x) for x in [k]+r)+"\n")
wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Blad1"
for _ in range(6): ws.append([])
ws.append(["artikelnummer","omschrijving","aantal geproduceerd","afkeur totaal","datum","Instellen machine","Ger. breuk","percentage afkeur","machine","ingevoerd door","probleem"])
ws.append(["F.1001.10","Voorbeeld as",100,2,dt.datetime(2026,3,2),2,None,0.02,"65-1","Jan Voorbeeld",""])
ws.append(["f.1002.10","Voorbeeld tandwiel",80,3,dt.datetime(2026,4,6),None,1,0.04,"Star-1","Piet Voorbeeld",""])
ws.append(["F.1003.10","Voorbeeld wormwiel",50,1,dt.datetime(2026,5,4),1,None,0.02,"CTX","Jan Voorbeeld",""])
wb.save("AfkeurLijst_Sprints_voorbeeld.xlsx")
open("prijslijst_voorbeeld.csv","w",encoding="utf-8").write("Artikelnummer;Omschrijving;Prijs;EAN\nVB-100;Voorbeeld wisselplaat;12,50;\nVB-200;Voorbeeld boor 8 mm;24,00;\nVB-300;Voorbeeld tap M8;18,75;\n")
