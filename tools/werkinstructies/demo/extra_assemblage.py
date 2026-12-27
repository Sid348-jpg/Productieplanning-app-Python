"""Verzonnen assemblageplanning voor de werkinstructie (vaste datums rond 8-12-2026)."""
import datetime as dt

from utils import assemblage

KV, KAS, MF, TT = ("Klant Voorbeeld BV", "Kassenbouw Voorbeeld BV", "Machinefabriek Voorbeeld",
                   "Tuinbouwtechniek Voorbeeld BV")

# status, artikel, omschrijving, klant, project, order, productie gereed, leverdatum, serie, gemaakt, TWS, PM
REGELS = [
    # Motorreductoren (GW)
    ("7", "P.GW40.VB1", "GW40 voorbeeldreductor", KV, "P-1001", "91001/001", "01-12-2026", "04-12-2026", 4, 1, "", ""),
    ("7", "P.GW10.VB1", "GW10 voorbeeldmotor", KAS, "P-1002", "91002/001", "08-12-2026", "10-12-2026", 6, 0, "TWS 2", "1 kΩ"),
    ("7", "P.GW40.VB1", "GW40 voorbeeldreductor", MF, "P-1003", "91003/001", "09-12-2026", "11-12-2026", 8, 0, "", "5 kΩ"),
    ("7", "P.GXP20.VB1", "GXP20 voorbeeldreductor", TT, "P-1004", "91004/001", "15-12-2026", "17-12-2026", 3, 0, "", ""),
    ("7", "P.GW10.VB1", "GW10 voorbeeldmotor", KV, "P-1005", "91005/001", "16-12-2026", "18-12-2026", 10, 0, "TWS 1", "1 kΩ"),
    ("7", "P.GW80.VB1", "GW80 voorbeeldreductor", KAS, "P-1006", "91006/001", "22-12-2026", "23-12-2026", 2, 0, "", "10 kΩ"),
    ("7", "P.GW40.VB1", "GW40 voorbeeldreductor", KV, "P-1007", "91007/001", "05-01-2027", "07-01-2027", 5, 0, "", ""),
    ("7", "P.GW80.VB1", "GW80 voorbeeldreductor", MF, "P-1008", "91008/001", "19-01-2027", "21-01-2027", 4, 0, "", ""),
    # Speciale lak
    ("7", "P.LAK.RAL7016", "Speciale lak antraciet", KV, "P-1005", "91009/001", "15-12-2026", "17-12-2026", 10, 0, "", ""),
    ("7", "P.LAK.RAL6005", "Speciale lak groen", TT, "P-1010", "91010/001", "12-01-2027", "14-01-2027", 3, 0, "", ""),
    # THG
    ("7", "P.THG40.R1", "THG40 voorbeeldheugel", KAS, "P-2001", "92001/001", "02-12-2026", "04-12-2026", 12, 0, "", ""),
    ("7", "P.THG25.VB1", "THG25 voorbeeldheugel", KV, "P-2002", "92002/001", "09-12-2026", "11-12-2026", 20, 8, "", ""),
    ("7", "P.THG55.VB1", "THG55 voorbeeldheugel", TT, "P-2003", "92003/001", "10-12-2026", "11-12-2026", 6, 0, "", ""),
    ("7", "P.THG40.R1", "THG40 voorbeeldheugel", KV, "P-2004", "92004/001", "16-12-2026", "18-12-2026", 16, 0, "", ""),
    ("7", "P.THG76.VB1", "THG76 voorbeeldheugel", MF, "P-2005", "92005/001", "05-01-2027", "07-01-2027", 4, 0, "", ""),
    ("7", "P.THG25.VB1", "THG25 voorbeeldheugel", KAS, "P-2006", "92006/001", "20-01-2027", "22-01-2027", 30, 0, "", ""),
    # Gereed gemeld
    ("X", "P.GW10.VB1", "GW10 voorbeeldmotor", KV, "P-0901", "90901/001", "17-11-2026", "19-11-2026", 5, 5, "TWS 1", "1 kΩ"),
    ("X", "P.GW40.VB1", "GW40 voorbeeldreductor", MF, "P-0902", "90902/001", "24-11-2026", "26-11-2026", 8, 8, "", ""),
    ("E", "P.GW80.VB1", "GW80 voorbeeldreductor", KAS, "P-0903", "90903/001", "01-12-2026", "03-12-2026", 2, 2, "", "10 kΩ"),
    ("7", "P.GW40.VB1", "GW40 voorbeeldreductor", KV, "P-0904", "90904/001", "07-12-2026", "09-12-2026", 6, 6, "", ""),
]

VINKJES = {
    "91001/001": "klaar", "91002/001": "afbouwen", "91003/001": "spuiten", "91004/001": "bouwen",
    "91005/001": "bouwen", "92001/001": "klaar", "92002/001": "bouwen",
}


def tabellen():
    kop = assemblage.KOLOMMEN + ["Tandwielset (TWS)"] + assemblage.PM_KOLOMMEN
    csv = [";".join(kop)]
    for status, art, oms, klant, project, nr, gereed, lever, serie, gemaakt, tws, pm in REGELS:
        csv.append(";".join([status, art, oms, str(gemaakt), gereed, klant, project, nr, lever, str(serie), tws]
                            + ["true" if k == pm else "" for k in assemblage.PM_KOLOMMEN]))
    tekst = "\n".join(csv)
    nu = dt.datetime.now(dt.timezone.utc).isoformat()
    artikel = {r[5]: r[1] for r in REGELS}
    return {
        "gegevens": [
            {"naam": assemblage.NAAM, "data": assemblage.lees_calculatie_csv(tekst), "bijgewerkt": nu},
            {"naam": assemblage.NAAM_AFGEHANDELD, "data": assemblage.lees_afgehandeld(tekst), "bijgewerkt": nu},
        ],
        "assemblage_status": [{"productienummer": nr, "artikelnummer": artikel[nr], "status": s}
                              for nr, s in VINKJES.items()],
        "order_volgers": [{"email": "beheerder@voorbeeld.nl", "bron": "assemblage", "productienummer": "91002/001",
                           "artikelnummer": "P.GW10.VB1"}],
        "volg_kanalen": [{"email": "beheerder@voorbeeld.nl", "kanaal": "degier-volg-voorbeeld"}],
    }
