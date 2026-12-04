# Verzonnen voorbeeldgegevens voor de finance-pagina's (tests en lokaal bekijken).
# Dit zijn GEEN echte bedragen, prijzen of uren van De Gier.
from utils.overhead import standaard_overhead


def _voorbeeld_overhead():
    """Standaardposten met verzonnen bedragen."""
    overhead = standaard_overhead()
    bedragen = {
        "Huur of afschrijving gebouw (kantoor, kantine, magazijn)": 40000,
        "Verwarming en verlichting": 12000,
        "ERP (Bemet) en licenties": 18000,
        "Hardware en netwerk": 8000,
        "Bedrijfsaansprakelijkheid": 6000,
        "Accountant": 15000,
        "Certificering (ISO) en keuringen": 5000,
        "Leaseauto's en bedrijfswagens": 24000,
        "Heftrucks en hijsmiddelen": 7000,
        "Stellingen en magazijninrichting": 3000,
        "Inkomende vrachtkosten": 9000,
        "Opleiding en training": 6000,
    }
    for post in overhead["kosten"]:
        post["bedrag_per_jaar"] = bedragen.get(post["post"])
    afdeling_bedragen = {"Directie en management": 120000, "Verkoop": 60000}
    for afdeling in overhead["afdelingen"]:
        afdeling["bedrag_per_jaar"] = afdeling_bedragen.get(afdeling["afdeling"])
    # Verzonnen indirecte medewerkers (geen echte namen of salarissen)
    overhead["medewerkers"] = [
        {"naam": "Kantoor 1", "afdeling": "Kantoor en administratie", "salaris_4_weken": 2900,
         "vakantiegeld_procent": 8, "werkgeverslasten_procent": 30},
        {"naam": "Inkoop 1", "afdeling": "Inkoop", "salaris_4_weken": 3400,
         "vakantiegeld_procent": 8, "werkgeverslasten_procent": 30},
        {"naam": "Werkvoorbereiding 1", "afdeling": "Werkvoorbereiding en engineering",
         "salaris_4_weken": 3800, "vakantiegeld_procent": 8, "werkgeverslasten_procent": 30},
        {"naam": "Magazijn 1", "afdeling": "Magazijn en logistiek", "salaris_4_weken": 2700,
         "ploegentoeslag_procent": 0, "vakantiegeld_procent": 8,
         "werkgeverslasten_procent": 30},
    ]
    overhead["materiaal_per_jaar"] = 1500000
    return overhead


TARIEVEN = {
    "algemeen": {
        "rente_procent": 5,
        "prijs_m2_per_jaar": 80,
        "stroomprijs_kwh": 0.25,
        "werkweken_per_jaar": 46,
        "benutting_procent": 80,
        "overhead_methode": "beide",
        "opslag_algemene_kosten_procent": 5,
        "overhead_per_jaar": 150000,
        "verkooptarief_tonen": False,
        "winst_procent": 10,
    },
    # Verzonnen medewerkers (geen echte namen of salarissen)
    "personeel": [
        {"naam": "Medewerker 1", "groep": "A", "salaris_4_weken": 3000,
         "ploegentoeslag_procent": 10, "vakantiegeld_procent": 8,
         "werkgeverslasten_procent": 30, "productieve_uren_per_jaar": 1500},
        {"naam": "Medewerker 2", "groep": "A", "salaris_4_weken": 3300,
         "ploegentoeslag_procent": 15, "vakantiegeld_procent": 8,
         "werkgeverslasten_procent": 30, "productieve_uren_per_jaar": 1500},
        {"naam": "Medewerker 3", "groep": "A", "salaris_4_weken": 2800,
         "ploegentoeslag_procent": 0, "vakantiegeld_procent": 8,
         "werkgeverslasten_procent": 30, "productieve_uren_per_jaar": 1100},
        {"naam": "Medewerker 4", "groep": "B", "salaris_4_weken": 3100,
         "ploegentoeslag_procent": 10, "vakantiegeld_procent": 8,
         "werkgeverslasten_procent": 30, "productieve_uren_per_jaar": 1500},
        {"naam": "Medewerker 5", "groep": "C", "salaris_4_weken": 3500,
         "ploegentoeslag_procent": 15, "vakantiegeld_procent": 8,
         "werkgeverslasten_procent": 30, "productieve_uren_per_jaar": 1500},
        {"naam": "Medewerker 6", "groep": "C", "salaris_4_weken": 3200,
         "ploegentoeslag_procent": 15, "vakantiegeld_procent": 8,
         "werkgeverslasten_procent": 30, "productieve_uren_per_jaar": 1500},
        {"naam": "Medewerker 7", "groep": "D", "salaris_4_weken": 3000,
         "ploegentoeslag_procent": 0, "vakantiegeld_procent": 8,
         "werkgeverslasten_procent": 30, "productieve_uren_per_jaar": 1500},
    ],
    "machines": {
        "DR004": {"aanschafprijs": 300000, "restwaarde": 30000, "levensduur_jaren": 10,
                  "vloeroppervlak_m2": 30, "vermogen_kw": 15, "belasting_procent": 60,
                  "onderhoud_per_jaar": 9000, "gereedschap_per_jaar": 4000,
                  "verzekering_per_jaar": 1200, "operator_bezetting": 1},
        "DR0043": {"aanschafprijs": 500000, "restwaarde": 50000, "levensduur_jaren": 12,
                   "vloeroppervlak_m2": 40, "vermogen_kw": 20, "belasting_procent": 50,
                   "onderhoud_per_jaar": 12000, "gereedschap_per_jaar": 8000,
                   "verzekering_per_jaar": 2000, "operator_bezetting": 0.5},
        "FR003": {"aanschafprijs": 450000, "restwaarde": 40000, "levensduur_jaren": 12,
                  "vloeroppervlak_m2": 35, "vermogen_kw": 25, "belasting_procent": 55,
                  "onderhoud_per_jaar": 10000, "gereedschap_per_jaar": 6000,
                  "verzekering_per_jaar": 1500, "productieve_uren_per_jaar": 2500,
                  "operator_bezetting": 0.5},
        "VT002": {"aanschafprijs": 150000, "restwaarde": 10000, "levensduur_jaren": 15,
                  "vloeroppervlak_m2": 20, "vermogen_kw": 10, "belasting_procent": 50,
                  "onderhoud_per_jaar": 4000, "operator_bezetting": 1},
    },
    "overhead": _voorbeeld_overhead(),
}

# Geboekte uren per bewerkingsplaats per week (zoals de AO_TIJDR-import)
GEPRODUCEERD = [
    {"bewerkingsplaats": plaats, "jaarWeek": f"2026-{week:02d}", "uren": uren}
    for week in range(1, 49)
    for plaats, uren in (("DR004", 42), ("DR0043", 80), ("FR003", 45), ("VT002", 30))
]

# Artikelen met voorraad en kostprijs (zoals de LM_MAT-import)
VOORRAAD = [
    {"artikelnummer": "F.1001", "omschrijving": "As lang", "voorraad": 120, "kostprijs": 12.5},
    {"artikelnummer": "F.1002", "omschrijving": "As kort", "voorraad": 80, "kostprijs": 9.75},
    {"artikelnummer": "F.1003", "omschrijving": "Flens", "voorraad": 0, "kostprijs": 22.0},
    {"artikelnummer": "P.2001", "omschrijving": "Plaat 3 mm", "voorraad": 1000, "kostprijs": 0.85},
    {"artikelnummer": "P.2002", "omschrijving": "Plaat 5 mm", "voorraad": 450, "kostprijs": 1.4},
    {"artikelnummer": "P.2003", "omschrijving": "Tandwiel", "voorraad": 60, "kostprijs": 35.0},
    {"artikelnummer": "S.3001", "omschrijving": "Schroef M8", "voorraad": 5000, "kostprijs": 0.06},
    {"artikelnummer": "S.3002", "omschrijving": "Moer M8", "voorraad": -20, "kostprijs": 0.04},
    {"artikelnummer": "S.3003", "omschrijving": "Ring M8", "voorraad": 3000, "kostprijs": 0.0},
    {"artikelnummer": "M.4001", "omschrijving": "Motor 0,37 kW", "voorraad": 12, "kostprijs": 145.0},
    {"artikelnummer": "M.4002", "omschrijving": "Motor 0,55 kW", "voorraad": 8, "kostprijs": 178.0},
    {"artikelnummer": "SP.5001", "omschrijving": "Spie", "voorraad": 900, "kostprijs": 0.3},
]


# Storingen en onderhoud (zoals de tabel "storingen" van de Productieplanning)
STORINGEN = [
    {"id": 1, "bewerkingsplaats": "DR004", "machine": "DR004", "soort": "Storing",
     "oorzaak": "Spindel", "status": "Opgelost",
     "start_tijd": "2026-11-03T07:00:00+01:00", "eind_tijd": "2026-11-04T15:00:00+01:00"},
    {"id": 2, "bewerkingsplaats": "DR0043", "machine": "Star SR38-1", "soort": "Storing",
     "oorzaak": "Stangenlader", "status": "Opgelost",
     "start_tijd": "2026-10-12T10:00:00+02:00", "eind_tijd": "2026-10-12T18:00:00+02:00"},
    {"id": 3, "bewerkingsplaats": "FR003", "machine": "FR003", "soort": "Onderhoud",
     "oorzaak": "Jaarlijks onderhoud", "status": "Opgelost",
     "start_tijd": "2026-09-07T06:00:00+02:00", "eind_tijd": "2026-09-08T22:45:00+02:00"},
    {"id": 4, "bewerkingsplaats": "VT002", "machine": "VT002", "soort": "Storing",
     "oorzaak": "Hydrauliek", "status": "Open",
     "start_tijd": "2026-11-30T08:00:00+01:00", "eind_tijd": None},
    {"id": 5, "bewerkingsplaats": "FR004", "machine": "FR004", "soort": "Storing",
     "oorzaak": "Besturing", "status": "Opgelost",
     "start_tijd": "2026-08-18T09:00:00+02:00", "eind_tijd": "2026-08-18T21:00:00+02:00"},
]

VRIJE_DAGEN = [{"datum": "2026-12-25", "omschrijving": "Eerste Kerstdag"}]


def voorbeeld_database():
    """Nep-database met de voorbeeldgegevens (in het geheugen)."""
    from tests.nep_finance_supabase import NepSupabase

    def rij(naam, data):
        return {"naam": naam, "data": data, "bijgewerkt": "2026-12-01T10:00:00+00:00"}

    return NepSupabase({
        "finance_gegevens": [rij("machine_tarieven", TARIEVEN)],
        "gegevens": [rij("geproduceerd", GEPRODUCEERD), rij("voorraad", VOORRAAD)],
        "storingen": [dict(s) for s in STORINGEN],
        "vrije_dagen": [dict(d) for d in VRIJE_DAGEN],
    })
