"""Verzonnen voorbeeldgegevens voor de werkinstructies (nooit echte gegevens van De Gier).
Kern: planning, orders, voorraad, starts, gereedmeldingen, storingen, plattegrond, onderhoud."""
import datetime as dt
import random

from data.bewerkingsplaatsen import BEWERKINGSPLAATSEN

R = random.Random(7)
NU = dt.datetime.now(dt.timezone.utc).replace(second=0, microsecond=0)
VANDAAG = NU.date()
NAMEN = ["Jan Voorbeeld", "Piet Voorbeeld", "Kees Voorbeeld", "Anna Voorbeeld", "Sara Voorbeeld"]


def iso(moment):
    return moment.isoformat()


def geleden(dagen=0, uren=0, minuten=0):
    return NU - dt.timedelta(days=dagen, hours=uren, minutes=minuten)


def dag(plus):
    return (VANDAAG + dt.timedelta(days=plus)).isoformat()


def week(plus=0):
    jaar, w, _ = (VANDAAG + dt.timedelta(weeks=plus)).isocalendar()
    return f"{jaar}-{w:02d}"


ARTIKELEN = [  # artikel, omschrijving, voorraad, reservering, minimum, kostprijs
    ("F.1001.10", "Voorbeeld as 40 mm", 0, 60, 40, 11.50),
    ("F.1002.10", "Voorbeeld tandwiel z=32", 18, 40, 50, 14.25),
    ("F.1003.10", "Voorbeeld wormwiel", 120, 30, 60, 18.00),
    ("F.1004.10", "Voorbeeld huis", 25, 10, 25, 42.00),
    ("F.1005.10", "Voorbeeld deksel", 64, 20, 30, 21.00),
    ("F.1006.10", "Voorbeeld bus", 300, 120, 100, 3.75),
    ("F.1007.10", "Voorbeeld worm", 75, 90, 40, 9.80),
    ("F.1008.10", "Voorbeeld heugel 1 m", 210, 80, 100, 16.40),
    ("F.1009.10", "Voorbeeld flens", 44, 0, 20, 7.60),
    ("F.1010.10", "Voorbeeld spiebaanas", 12, 30, 25, 13.10),
    ("F.1011.10", "Voorbeeld ring", 520, 100, 200, 1.95),
    ("F.1012.10", "Voorbeeld koppeling", 35, 15, 30, 17.30),
    ("P.GW10.VB1", "GW10 voorbeeldmotor", 6, 4, 0, 110.00),
    ("P.THG40.R1", "THG40 voorbeeldheugel", 48, 20, 20, 26.00),
    ("E.2001.10", "Ruw gietwerk huis", 180, 40, 50, 12.00),
    ("E.2002.10", "Ruw gietwerk deksel", 160, 40, 50, 6.00),
]
OMS = {a[0]: a[1] for a in ARTIKELEN}
KOST = {a[0]: a[5] for a in ARTIKELEN}

# order, artikel, serie, gereed, leverdag, [(plaats, week +/-, uren, insteltijd min, cyclustijd min)]
ORDERS = [
    ("90001/001", "F.1001.10", 120, 0, -3, [("DR0042", -1, 8, 60, 1.5), ("VT002", 0, 10, 45, 4), ("WAS001", 0, 1, 0, .3)]),
    ("90002/001", "F.1002.10", 200, 80, 2, [("DR004", 0, 16, 60, 4), ("VT004", 0, 14, 45, 4), ("WAS001", 1, 1, 0, .3)]),
    ("90003/001", "F.1003.10", 150, 0, 9, [("DR0043", 0, 20, 90, 7), ("VT003", 1, 18, 60, 6), ("WAS002", 1, 1, 0, .3)]),
    ("90004/001", "F.1004.10", 60, 24, 1, [("FR003", 0, 22, 60, 20), ("WAS001", 0, 1, 0, .5)]),
    ("90005/001", "F.1005.10", 60, 0, 8, [("FR003", 0, 12, 45, 11), ("WAS001", 1, 1, 0, .5)]),
    ("90006/001", "F.1006.10", 800, 300, 3, [("DR0043", 0, 26, 40, 1.8)]),
    ("90007/001", "F.1007.10", 100, 0, 5, [("DR0042", 0, 18, 60, 10), ("BR001", 0, 2, 20, 1), ("WAS002", 1, 1, 0, .3)]),
    ("90008/001", "F.1008.10", 250, 0, 12, [("ZG002", 0, 4, 15, 1), ("VT005", 1, 7, 30, 1.5), ("BN001", 1, 3, 20, .5)]),
    ("90009/001", "F.1009.10", 90, 0, 15, [("DR001", 1, 12, 45, 7), ("WAS002", 1, 1, 0, .3)]),
    ("90010/001", "F.1010.10", 80, 0, -1, [("DR004", 0, 14, 60, 9), ("BR001", 0, 2, 20, 1), ("WAS001", 0, 1, 0, .3)]),
    ("90011/001", "F.1011.10", 1000, 0, 18, [("ZG003", 0, 6, 20, .3), ("DR001", 0, 24, 40, 1.4)]),
    ("90012/001", "F.1012.10", 120, 0, 16, [("DR005", 1, 14, 60, 6), ("VT002", 2, 16, 45, 7)]),
    ("90013/001", "F.1004.10", 60, 0, 20, [("FR001", 1, 22, 60, 20), ("AFPERS", 2, 2, 10, 1)]),
    ("90014/001", "F.1005.10", 80, 0, 22, [("FR002", 1, 16, 45, 11), ("WAS001", 2, 1, 0, .5)]),
    ("90015/001", "F.1003.10", 100, 0, 25, [("DR0042", 2, 40, 90, 12), ("VT003", 3, 14, 60, 6)]),
    ("90016/001", "F.1006.10", 600, 0, 28, [("DR0043", 2, 34, 40, 1.8)]),
    ("90017/001", "F.1007.10", 100, 0, 30, [("DR004", 2, 20, 60, 10), ("VT004", 3, 12, 45, 6)]),
    ("90018/001", "F.1002.10", 200, 0, 33, [("DR0042", 3, 52, 60, 4), ("VT002", 4, 28, 45, 4)]),
    ("90019/001", "F.1004.10", 90, 0, 35, [("FR004", 0, 34, 60, 20), ("FR005", 2, 20, 60, 12)]),
    ("90020/001", "F.1001.10", 150, 0, 38, [("DR0042", 1, 70, 60, 1.5), ("VT002", 1, 30, 45, 4)]),
]

INPRO = [{
    "ordernummer": nr, "klant": "-", "artikelnummer": art, "omschrijving": OMS[art],
    "aantal": serie - klaar, "leverdatum": dag(lev), "invoerdatum": dag(lev - 40),
    "statuscode": "7", "status": "In productie gegeven", "productiestatus": f"{klaar} van {serie} gereed",
} for nr, art, serie, klaar, lev, _ in ORDERS]

WEEKBEZ = []
for nr, art, serie, klaar, lev, stappen in ORDERS:
    for i, (plaats, w, uren, instel, cyclus) in enumerate(stappen):
        begin = VANDAAG - dt.timedelta(days=VANDAAG.weekday()) + dt.timedelta(weeks=w, days=min(i * 2, 4))
        WEEKBEZ.append({
            "status": "7", "projectnummer": "1", "klant": "Voorbeeld", "productienummer": nr,
            "artikel": art, "omschrijving": OMS[art],
            "startTheoretisch": begin.strftime("%d-%m-%Y"), "levDat": dag(lev),
            "startVolgend": (begin + dt.timedelta(days=5)).strftime("%d-%m-%Y"), "uren": uren,
            "seriegrootte": serie, "plaats": plaats, "cyclustijd": cyclus, "doorlooptijd": 5,
            "insteltijd": instel, "week": week(w),
        })

VOORRAAD = [{"artikelnummer": a, "omschrijving": o, "voorraad": v, "reserveringen": r, "minimum": m,
             "kostprijs": k, "verkoopprijs": 0} for a, o, v, r, m, k in ARTIKELEN]
GROEP = {b["plaats"]: b["groep"] for b in BEWERKINGSPLAATSEN}
_nr = iter(range(1, 100000))


def start(order, art, plaats, begin, eind=None, machine=None, door=0, gemaakt=None, **extra):
    return {"id": next(_nr), "productieordernr": order, "artikelnummer": art, "bewerkingsplaats": plaats,
            "machine": machine or plaats, "machinegroep": GROEP.get(plaats, ""), "operator": NAMEN[door],
            "gestart_op": iso(begin), "gestopt_op": iso(eind) if eind else None, "onbemand": False,
            "onbemand_uren": None, "aantal_gemaakt": gemaakt, "buiten_status": False,
            "gestopt_door_storing": None, "overgeslagen_reden": None, **extra}


def gereed(order, art, plaats, moment, goed, afkeur=None, machine=None, door=0, insteller=1,
           instel=60, cyclus=90, plan_instel=60, plan_cyclus=90, rapport=True):
    afkeur = afkeur or []
    return {"id": next(_nr), "productieordernr": order, "artikelnummer": art, "omschrijving": OMS.get(art, ""),
            "bewerkingsplaats": plaats, "machine": machine or plaats, "machinegroep": GROEP.get(plaats, ""),
            "operator": NAMEN[door], "eerste_controle_door": NAMEN[2], "insteller": NAMEN[insteller],
            "aantal_goed": goed, "totaal_afkeur": sum(a["aantal"] for a in afkeur), "afkeur": afkeur,
            "insteltijd_min": instel, "cyclustijd_sec": cyclus, "geplande_insteltijd_min": plan_instel,
            "geplande_cyclustijd_sec": plan_cyclus, "gereed": True,
            "meetrapporten": [{"naam": "meetrapport-voorbeeld.pdf", "pad": "voorbeeld.pdf"}] if rapport else [],
            "aangemaakt_op": iso(moment), "created_at": iso(moment)}


STARTS = [
    start("90001/001", "F.1001.10", "DR0042", geleden(4, 3), geleden(3, 5), "Sprint 65-2"),
    start("90002/001", "F.1002.10", "DR004", geleden(0, 3), None, door=1),
    start("90003/001", "F.1003.10", "DR0043", geleden(0, 2), None, "Star SR38-1", 2),
    start("90004/001", "F.1004.10", "FR003", geleden(1, 2), None, door=3),
    start("90005/001", "F.1005.10", "FR003", geleden(0, 1), None, door=3),
    start("90006/001", "F.1006.10", "DR0043", geleden(1, 4), geleden(0, 20), "Star SR38-2", 2, gemaakt=300),
    start("90007/001", "F.1007.10", "DR0042", geleden(0, 1, 30), None, "Sprint 65-3", 4),
    start("90011/001", "F.1011.10", "ZG003", geleden(1, 1), geleden(0, 22), door=0, gemaakt=400),
]
REG = [gereed("90001/001", "F.1001.10", "DR0042", geleden(3, 5), 118, [{"oorzaak": "Instellen machine", "aantal": 2}], "Sprint 65-2")]
HISTORIE = []
ROUTES = {
    1: [("DR0042", 9), ("VT002", 8), ("WAS001", 1)], 2: [("DR004", 9), ("BR001", 2), ("WAS002", 1)],
    3: [("DR0043", 10), ("WAS002", 1)], 4: [("FR003", 12), ("WAS001", 1)], 5: [("FR004", 12), ("AFPERS", 2)],
    6: [("DR001", 9), ("WAS002", 1)],
}
OUDE_ARTIKELEN = [a[0] for a in ARTIKELEN[:12]]
OORZAKEN = ["Instellen machine", "Ger. Breuk", "Meetfout", "Materiaal", "Prgr.Fout"]
for i in range(36):  # afgeronde orders van de laatste maanden
    nr, art, serie = f"{80001 + i}/001", OUDE_ARTIKELEN[i % 12], R.choice([60, 80, 100, 150, 200])
    route = ROUTES[i % 6 + 1]
    moment = (NU - dt.timedelta(days=88 - i * 2.2)).replace(hour=7, minute=0)
    while moment.weekday() > 2:
        moment += dt.timedelta(days=1)
    begin0 = moment
    for j, (plaats, uren) in enumerate(route):
        eind = moment + dt.timedelta(hours=uren)
        machine = {"DR0042": "Sprint 65-2", "DR0043": "Star SR38-1"}.get(plaats, plaats)
        overslaan = i in (28, 31, 34) and plaats in ("BR001", "WAS001", "WAS002") and j == 1 and len(route) > 2
        if not overslaan:
            STARTS.append(start(nr, art, plaats, moment, eind, machine, i % 5))
        if not overslaan:
            traag = R.choice([1, 1, 1.03, .95, 1.12, 1.3])
            plan_c = 90
            fout = [{"oorzaak": R.choice(OORZAKEN[1:]), "aantal": R.choice([1, 2, 4, 9])}] if i % 3 == 0 and j == 0 else []
            if i % 2 == 0 and j == 0:
                fout = fout + [{"oorzaak": "Instellen machine", "aantal": R.choice([1, 2, 3])}]
            was = plaats.startswith("WAS")
            REG.append(gereed(nr, art, plaats, eind, serie - sum(f["aantal"] for f in fout), fout, machine, i % 5, (i + 1) % 5,
                              0 if was else round(60 * R.choice([1, 1, 1.1, .9, 1.4])), 20 if was else round(plan_c * traag),
                              None if was else 60, 20 if was else plan_c, rapport=i % 7 != 0))
        moment = eind + dt.timedelta(hours=R.choice([6, 20, 30]))
        while moment.weekday() > 4:
            moment += dt.timedelta(days=1)
        moment = moment.replace(hour=R.choice([7, 9, 13]))
    HISTORIE.append({"productienummer": nr, "artikelnummer": art, "omschrijving": OMS[art], "status": "X",
                     "inproductiedatum": (begin0 - dt.timedelta(days=9)).date().isoformat(),
                     "productie_gereed": (moment + dt.timedelta(days=1)).date().isoformat(),
                     "leverdatum": (moment + dt.timedelta(days=4)).date().isoformat(), "seriegrootte": serie,
                     "bestelhoeveelheid": serie, "geproduceerd": serie, "geproduceerd_ja": True,
                     "bijgewerkt": iso(NU)})
for nr, art, serie, klaar, lev, _ in ORDERS:
    HISTORIE.append({"productienummer": nr, "artikelnummer": art, "omschrijving": OMS[art], "status": "7",
                     "inproductiedatum": dag(lev - 25), "productie_gereed": None, "leverdatum": dag(lev),
                     "seriegrootte": serie, "bestelhoeveelheid": serie, "geproduceerd": klaar,
                     "geproduceerd_ja": False, "bijgewerkt": iso(NU)})

CAPA = {b["plaats"]: b["week_capa"] for b in BEWERKINGSPLAATSEN if b["groep"]}
GEPRODUCEERD, PLAN_HIST = [], []
for w in range(-12, 1):
    for plaats, capa in CAPA.items():
        if not capa:
            continue
        plan = round(capa * R.uniform(.55, .95), 1)
        deel = .35 if w == 0 else R.uniform(.75, 1.05)
        GEPRODUCEERD.append({"mannummer": "1", "naam": "Voorbeeld", "bewerkingsplaats": plaats,
                             "jaarWeek": week(w), "datum": dag(w * 7), "uren": round(plan * deel, 1), "calculatienummer": ""})
        PLAN_HIST.append({"week": week(w), "plaats": plaats, "uren": plan})

STORINGEN = [
    {"id": 501, "bewerkingsplaats": "FR002", "machine": "FR002", "soort": "Storing", "oorzaak": "Machinestoring",
     "omschrijving": "Voorbeeld: spindel maakt geluid, machine staat stil.", "start_tijd": iso(geleden(0, 4)), "eind_tijd": None,
     "gemeld_door": NAMEN[3], "status": "Open", "fotos": []},
    {"id": 502, "bewerkingsplaats": "DR005", "machine": "DR005", "soort": "Onderhoud", "oorzaak": "Preventief onderhoud",
     "omschrijving": "Voorbeeld: jaarlijkse beurt.", "start_tijd": iso(geleden(0, 2)), "eind_tijd": iso(geleden(0, -7)),
     "gemeld_door": NAMEN[0], "status": "In behandeling", "fotos": []},
    {"id": 503, "bewerkingsplaats": "VT003", "machine": "VT003", "soort": "Melding", "oorzaak": "Kleine olielekkage",
     "omschrijving": "Voorbeeld: machine draait door, graag nakijken.", "start_tijd": iso(geleden(1, 2)), "eind_tijd": None,
     "gemeld_door": NAMEN[4], "status": "Open", "fotos": []},
] + [{"id": 510 + i, "bewerkingsplaats": p, "machine": m, "soort": s, "oorzaak": o, "omschrijving": "Voorbeeld, opgelost.",
      "start_tijd": iso(geleden(d, 2)), "eind_tijd": iso(geleden(d - 1, u)), "gemeld_door": NAMEN[i % 5], "status": "Opgelost", "fotos": []}
     for i, (p, m, s, o, d, u) in enumerate([
         ("DR004", "DR004", "Storing", "Machinestoring", 15, 4), ("DR0043", "Star SR38-2", "Storing", "Stangenlader", 34, 9),
         ("FR001", "FR001", "Onderhoud", "Preventief onderhoud", 48, 2), ("VT002", "VT002", "Storing", "Hydrauliek", 63, 1),
         ("DR0042", "Sprint 65-3", "Storing", "Besturing", 90, 5), ("FR004", "FR004", "Onderhoud", "Preventief onderhoud", 120, 8)])]

BUNDELS = [{"id": 700 + i, "locatie": l, "materiaalsoort": m, "diameter": d, "lengte": 6000, "aantal": n, "po_nummer": po,
            "artikelnummer": a, "geplaatst_door": "beheerder@voorbeeld.nl", "bijgewerkt": iso(geleden(dg, 3)),
            "weggehaald_op": None, "weggehaald_door": None} for i, (l, m, d, n, po, a, dg) in enumerate([
    ("VSA-01-2", "C45", 60, 7, "90012/001", "F.1012.10", 2), ("VSA-02-1", "42CrMo4", 40, 12, "90015/001", "F.1003.10", 1),
    ("VSA-04-3", "C45", 30, 19, "90016/001", "F.1006.10", 4), ("VSB-01-3", "16MnCr5", 50, 10, "90017/001", "F.1007.10", 1),
    ("VSB-03-2", "C45", 80, 4, "90020/001", "F.1001.10", 3)])]
DRAGERS = [{"id": 800 + i, "locatie": l, "soort": s, "artikelnummer": a, "po_nummer": po, "aantal": n,
            "geplaatst_door": "beheerder@voorbeeld.nl", "bijgewerkt": iso(geleden(dg, 5)), "weggehaald_op": None,
            "weggehaald_door": None} for i, (l, s, a, po, n, dg) in enumerate([
    ("P200-1", "bak", "F.1001.10", "90001/001", 2, 3), ("HALF-02", "bak", "F.1002.10", "90002/001", 1, 1),
    ("WAS001-1", "bak", "F.1010.10", "90010/001", 1, 1), ("GEREED-1", "bak", "F.1009.10", "90009/001", 1, 0),
    ("FR001-HUIS", "pallet", "E.2001.10", "90013/001", 1, 2), ("FR001-DEKSEL", "pallet", "E.2002.10", "", 1, 2),
    ("GIET-1", "pallet", "F.1004.10", "90004/001", 1, 1), ("RG-01-1", "pallet", "E.2001.10", "", 2, 6),
    ("RG-02-1", "pallet", "E.2002.10", "", 1, 6)])]
DRAGERS += [{"id": 850 + i, "locatie": R.choice(["P200-2", "HALF-01", "WAS001-2", "GEREED-2"]), "soort": "bak",
             "artikelnummer": OUDE_ARTIKELEN[i % 12], "po_nummer": f"{80015 + i}/001", "aantal": 1,
             "geplaatst_door": "beheerder@voorbeeld.nl", "bijgewerkt": iso(geleden(50 - i * 2, 4)),
             "weggehaald_op": iso(geleden(49 - i * 2, R.choice([2, 8]))), "weggehaald_door": "order gestart"} for i in range(20)]


def _controles():
    from data.onderhoud import ONDERHOUD_MACHINES
    from utils.onderhoud import week_code
    lijst = []
    for i, (_g, plaats, machine, _t) in enumerate(ONDERHOUD_MACHINES):
        if i in (3, 8, 14):
            continue
        status = {4: "groen", 6: "oranje"}.get(i, "groen")
        d = 0 if i % 3 else 7
        lijst.append({"id": 900 + i, "week": week_code((NU - dt.timedelta(days=d)).date()), "bewerkingsplaats": plaats,
                      "machine": machine, "afgevinkt": ["koelvloeistof", "smering", "perslucht"],
                      "koelvloeistof_procent": 7.5, "hydrauliek_procent": 80, "status": status,
                      "toelichting": "Voorbeeld: kleine lekkage bij de staaflader" if status != "groen" else None,
                      "risico": "Voorbeeld: olie op de vloer" if status != "groen" else None, "eigen_punt": None, "fotos": [],
                      "ingevuld_door": NAMEN[i % 5], "ingevuld_op": iso(geleden(d, 1)), "storing_id": None,
                      "monteur_ingezet_door": None, "monteur_ingezet_op": None, "laatste_mail_op": VANDAAG.isoformat()})
    return lijst, [{"machine": m, "verantwoordelijke": NAMEN[i % 5]} for i, (_g, _p, m, _t) in enumerate(ONDERHOUD_MACHINES)]


def tabellen():
    controles, verantw = _controles()
    from utils.overgeslagen import voeg_routes_samen
    oud = [{**{k: "" for k in ("status",)}, "productienummer": f"{80001 + i}/001", "plaats": p,
            "startTheoretisch": (NU - dt.timedelta(days=88 - i * 2.2 - j * 3)).strftime("%d-%m-%Y")}
           for i in range(36) for j, (p, _u) in enumerate(ROUTES[i % 6 + 1])]
    g = lambda naam, data: {"naam": naam, "data": data, "bijgewerkt": iso(NU)}
    return {
        "gegevens": [g("weekbezetting", WEEKBEZ), g("orders", INPRO), g("voorraad", VOORRAAD), g("voorraad_vervallen", []),
                     g("geproduceerd", GEPRODUCEERD), g("planning_historie", PLAN_HIST),
                     g("routes", voeg_routes_samen([], oud + WEEKBEZ))],
        "order_starts": STARTS, "afkeur_registraties": REG, "orderhistorie": HISTORIE, "storingen": STORINGEN,
        "verspaning_bundels": BUNDELS, "verspaning_dragers": DRAGERS, "onderhoud_controles": controles,
        "onderhoud_verantwoordelijken": verantw, "ruw_gietwerk_instelling": [{"id": 1, "breed": 6}],
        "vrije_dagen": [{"datum": "2026-12-25", "omschrijving": "Eerste Kerstdag"}, {"datum": "2027-01-01", "omschrijving": "Nieuwjaarsdag"}],
        "invoerdatums": [{"productienummer": o["ordernummer"], "invoerdatum": o["invoerdatum"]} for o in INPRO],
        "gebruikers_toegang": [{"email": "operator@voorbeeld.nl", "paginas": ["paginas/stellingen.py", "paginas/planning.py"],
                                "mag_stoppen": True, "mag_plaatsen": True, "mag_assemblage": False, "mag_volgen": False, "mag_klanten": False}],
        "uitbesteding": [{"sleutel": "90018|h", "productienummer": "90018", "bewerking": "Harderij", "leverancier": "Voorbeeld Harderij",
                          "verwacht": dag(6), "besteld_ja": True, "open": True, "omschrijving": "Inductie harden"}],
        "inkoop_levertijden": [{"productienummer": h["productienummer"].split("/")[0], "inkoop_besteld": h["inproductiedatum"],
                                "verwacht": (dt.date.fromisoformat(h["inproductiedatum"]) + dt.timedelta(days=6)).isoformat(),
                                "ontvangen": (dt.date.fromisoformat(h["inproductiedatum"]) + dt.timedelta(days=7)).isoformat(),
                                "materiaal_klaar": (dt.date.fromisoformat(h["inproductiedatum"]) + dt.timedelta(days=7)).isoformat(),
                                "leverancier": "Voorbeeld Staal"} for h in HISTORIE[::2]],
    }
