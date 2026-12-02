# Rekent het machine-uurtarief per bewerkingsplaats uit.
# Alleen rekenwerk, geen database en geen Streamlit: zo is alles met tests te controleren.
#
# Machine-uurtarief = alle kosten van de machine per jaar ÷ productieve uren per jaar
# Integrale kostprijs per uur = machine + operator + overhead
# Zie Rules/machine-hourly-rate.md voor de regels en formules.

# Velden die per bewerkingsplaats ingevuld worden (veldnaam, label in de app, eenheid)
MACHINE_VELDEN = [
    ("aanschafprijs", "Aanschafprijs", "€"),
    ("restwaarde", "Restwaarde", "€"),
    ("levensduur_jaren", "Levensduur", "jaar"),
    ("vloeroppervlak_m2", "Vloeroppervlak", "m²"),
    ("vermogen_kw", "Vermogen", "kW"),
    ("belasting_procent", "Gem. belasting", "%"),
    ("onderhoud_per_jaar", "Onderhoud", "€/jaar"),
    ("gereedschap_per_jaar", "Gereedschap en verbruik", "€/jaar"),
    ("verzekering_per_jaar", "Verzekering", "€/jaar"),
    ("overige_kosten_per_jaar", "Overige kosten", "€/jaar"),
    ("productieve_uren_per_jaar", "Productieve uren (handmatig)", "uur/jaar"),
    ("operator_bezetting", "Operator per machine-uur", "factor"),
]

# Algemene gegevens die voor alle bewerkingsplaatsen gelden
ALGEMENE_VELDEN = [
    ("rente_procent", "Rente", "%"),
    ("prijs_m2_per_jaar", "Kosten per m² per jaar", "€"),
    ("stroomprijs_kwh", "Stroomprijs", "€/kWh"),
    ("werkweken_per_jaar", "Werkweken per jaar", "weken"),
    ("benutting_procent", "Verwachte benutting van de capaciteit", "%"),
]

# Overhead (kantoor, werkvoorbereiding, inkoop, kwaliteit, management, IT, ...)
OVERHEAD_VELDEN = [
    ("opslag_algemene_kosten_procent", "Overhead als percentage", "%"),
    ("overhead_per_jaar", "Overhead als bedrag per jaar", "€/jaar"),
]
OVERHEAD_METHODES = {
    "procent": "Percentage bovenop machine + operator",
    "bedrag": "Bedrag per jaar, verdeeld over alle productieve machine-uren",
    "beide": "Beide",
}

# Winstopslag: alleen als het verkooptarief aan staat (eigen product: meestal uit)
WINST_VELDEN = [("winst_procent", "Winstopslag", "%")]

# Personeel: per medewerker (naam/personeelsnummer en machinegroep staan er los bij)
PERSONEEL_VELDEN = [
    ("salaris_4_weken", "Bruto 4-wekensalaris", "€"),
    ("ploegentoeslag_procent", "Ploegentoeslag", "%"),
    ("vakantiegeld_procent", "Vakantiegeld", "%"),
    ("werkgeverslasten_procent", "Werkgeverslasten", "%"),
    ("productieve_uren_per_jaar", "Productieve uren", "uur/jaar"),
]
PERIODES_PER_JAAR = 13  # 4-wekenperiodes per jaar (52 weken ÷ 4)

# De kostenposten in de volgorde waarin ze in de app staan
KOSTENPOSTEN = [
    ("afschrijving", "Afschrijving"),
    ("rente", "Rente"),
    ("ruimte", "Ruimte"),
    ("energie", "Energie"),
    ("onderhoud", "Onderhoud"),
    ("gereedschap", "Gereedschap en verbruik"),
    ("verzekering", "Verzekering"),
    ("overig", "Overige kosten"),
]


def getal(waarde):
    """Lege of foute waarde -> 0.0, anders een getal."""
    try:
        if waarde is None or waarde == "":
            return 0.0
        uitkomst = float(waarde)
    except (TypeError, ValueError):
        return 0.0
    # NaN (leeg vakje uit een tabel) telt als 0
    return 0.0 if uitkomst != uitkomst else uitkomst


def productieve_uren(machine, algemeen, week_capa):
    """
    Productieve uren per jaar.
    - Handmatig ingevuld (> 0): dat getal.
    - Anders: WeekCapa × werkweken per jaar × verwachte benutting.
    Geeft (uren, bron) met bron 'handmatig', 'capaciteit' of 'onbekend'.
    """
    handmatig = getal(machine.get("productieve_uren_per_jaar"))
    if handmatig > 0:
        return handmatig, "handmatig"
    uren = (
        getal(week_capa)
        * getal(algemeen.get("werkweken_per_jaar"))
        * getal(algemeen.get("benutting_procent"))
        / 100
    )
    if uren > 0:
        return uren, "capaciteit"
    return 0.0, "onbekend"


def kosten_per_jaar(machine, algemeen, uren):
    """Alle kostenposten per jaar in euro (zie KOSTENPOSTEN)."""
    aanschaf = getal(machine.get("aanschafprijs"))
    rest = getal(machine.get("restwaarde"))
    levensduur = getal(machine.get("levensduur_jaren"))

    afschrijving = (aanschaf - rest) / levensduur if levensduur > 0 else 0.0
    rente = (aanschaf + rest) / 2 * getal(algemeen.get("rente_procent")) / 100
    ruimte = getal(machine.get("vloeroppervlak_m2")) * getal(algemeen.get("prijs_m2_per_jaar"))
    energie = (
        getal(machine.get("vermogen_kw"))
        * getal(machine.get("belasting_procent")) / 100
        * uren
        * getal(algemeen.get("stroomprijs_kwh"))
    )
    return {
        "afschrijving": afschrijving,
        "rente": rente,
        "ruimte": ruimte,
        "energie": energie,
        "onderhoud": getal(machine.get("onderhoud_per_jaar")),
        "gereedschap": getal(machine.get("gereedschap_per_jaar")),
        "verzekering": getal(machine.get("verzekering_per_jaar")),
        "overig": getal(machine.get("overige_kosten_per_jaar")),
    }


def waarschuwingen(machine, uren):
    """Lijst met teksten over gegevens die ontbreken of niet kloppen."""
    meldingen = []
    aanschaf = getal(machine.get("aanschafprijs"))
    if aanschaf > 0 and getal(machine.get("levensduur_jaren")) <= 0:
        meldingen.append("Levensduur ontbreekt: geen afschrijving berekend.")
    if getal(machine.get("restwaarde")) > aanschaf > 0:
        meldingen.append("Restwaarde is hoger dan de aanschafprijs.")
    if uren <= 0:
        meldingen.append("Productieve uren onbekend: geen uurtarief te berekenen.")
    return meldingen


def loonkosten_persoon(persoon):
    """
    Loonkosten van één medewerker per jaar en per productief uur:
    - basisloon       = bruto 4-wekensalaris × 13
    - ploegentoeslag  = basisloon × ploegentoeslag %
    - vakantiegeld    = basisloon × vakantiegeld %  (alleen over het basisloon)
    - werkgeverslasten = (basisloon + ploegentoeslag + vakantiegeld) × werkgeverslasten %
    - totaal          = alles bij elkaar
    - per uur         = totaal ÷ productieve uren (None als de uren ontbreken)
    """
    persoon = persoon or {}
    basis = getal(persoon.get("salaris_4_weken")) * PERIODES_PER_JAAR
    ploeg = basis * getal(persoon.get("ploegentoeslag_procent")) / 100
    vakantie = basis * getal(persoon.get("vakantiegeld_procent")) / 100
    lasten = (basis + ploeg + vakantie) * getal(persoon.get("werkgeverslasten_procent")) / 100
    totaal = basis + ploeg + vakantie + lasten
    uren = getal(persoon.get("productieve_uren_per_jaar"))
    return {
        "basisloon": basis,
        "ploegentoeslag": ploeg,
        "vakantiegeld": vakantie,
        "werkgeverslasten": lasten,
        "totaal": totaal,
        "uren": uren,
        "per_uur": totaal / uren if uren > 0 else None,
    }


def loon_per_groep(personeel):
    """
    Loonkosten per productief uur per machinegroep: totale loonkosten van de medewerkers
    in de groep ÷ hun totale productieve uren (medewerkers zonder uren tellen niet mee).
    personeel = lijst met {'naam', 'groep', velden uit PERSONEEL_VELDEN}
    Geeft {groep: {'aantal', 'totaal', 'uren', 'per_uur'}}.
    """
    groepen = {}
    for persoon in personeel or []:
        kosten = loonkosten_persoon(persoon)
        if kosten["uren"] <= 0:
            continue
        groep = str(persoon.get("groep") or "")
        regel = groepen.setdefault(groep, {"aantal": 0, "totaal": 0.0, "uren": 0.0})
        regel["aantal"] += 1
        regel["totaal"] += kosten["totaal"]
        regel["uren"] += kosten["uren"]
    for regel in groepen.values():
        regel["per_uur"] = regel["totaal"] / regel["uren"]
    return groepen


def overhead_methode(algemeen):
    """'procent', 'bedrag' of 'beide' (standaard 'procent')."""
    methode = (algemeen or {}).get("overhead_methode")
    return methode if methode in OVERHEAD_METHODES else "procent"


def verkooptarief_aan(algemeen):
    return bool((algemeen or {}).get("verkooptarief_tonen"))


def bereken(machine, algemeen, week_capa=0, loon_per_uur=0.0, overhead_per_uur=0.0):
    """
    Rekent alles uit voor één bewerkingsplaats.
    machine   = woordenboek met de velden uit MACHINE_VELDEN
    algemeen  = woordenboek met de velden uit ALGEMENE_VELDEN, OVERHEAD_VELDEN, WINST_VELDEN,
                plus 'overhead_methode' en 'verkooptarief_tonen'
    week_capa = capaciteit in uren per week (uit data/bewerkingsplaatsen.py)
    loon_per_uur     = volledige loonkosten operator per uur van de machinegroep
    overhead_per_uur = overheadbedrag per machine-uur (bij methode 'bedrag' of 'beide')
    Tarieven zijn None als de productieve uren onbekend zijn.
    """
    uren, bron = productieve_uren(machine, algemeen, week_capa)
    kosten = kosten_per_jaar(machine, algemeen, uren)
    totaal = sum(kosten.values())
    operator_per_uur = getal(loon_per_uur) * getal(machine.get("operator_bezetting"))
    methode = overhead_methode(algemeen)
    tonen = verkooptarief_aan(algemeen)

    meldingen = waarschuwingen(machine, uren)
    if getal(machine.get("operator_bezetting")) > 0 and getal(loon_per_uur) <= 0:
        meldingen.append("Loonkosten van de machinegroep ontbreken: operator telt als € 0.")

    machine_tarief = kostprijs_tarief = None
    overhead_procent_per_uur = overhead_bedrag_per_uur = None
    integrale_kostprijs = verkoop_tarief = waarde_tarief = verwachte_waarde = None
    if uren > 0:
        machine_tarief = totaal / uren
        kostprijs_tarief = machine_tarief + operator_per_uur
        overhead_procent_per_uur = (
            kostprijs_tarief * getal(algemeen.get("opslag_algemene_kosten_procent")) / 100
            if methode in ("procent", "beide")
            else 0.0
        )
        overhead_bedrag_per_uur = (
            getal(overhead_per_uur) if methode in ("bedrag", "beide") else 0.0
        )
        integrale_kostprijs = kostprijs_tarief + overhead_procent_per_uur + overhead_bedrag_per_uur
        if tonen:
            verkoop_tarief = integrale_kostprijs * (1 + getal(algemeen.get("winst_procent")) / 100)
        waarde_tarief = verkoop_tarief if tonen else integrale_kostprijs
        verwachte_waarde = uren * waarde_tarief

    return {
        "kosten": kosten,
        "totaal_kosten": totaal,
        "uren": uren,
        "uren_bron": bron,
        "machine_tarief": machine_tarief,
        "operator_per_uur": operator_per_uur,
        "kostprijs_tarief": kostprijs_tarief,
        "overhead_procent_per_uur": overhead_procent_per_uur,
        "overhead_bedrag_per_uur": overhead_bedrag_per_uur,
        "integrale_kostprijs": integrale_kostprijs,
        "verkoop_tarief": verkoop_tarief,
        "waarde_tarief": waarde_tarief,
        "verwachte_waarde": verwachte_waarde,
        "waarschuwingen": meldingen,
    }


def bereken_alle(machines, algemeen, loon_per_uur, plaatsen):
    """
    Rekent alle bewerkingsplaatsen uit (twee rondes, omdat een overheadbedrag per jaar
    over de productieve uren van alle ingevulde machines verdeeld wordt).
    machines = {plaats: machinegegevens}  (alleen plaatsen met gegevens tellen mee)
    loon_per_uur = {groepsletter: loonkosten per uur}; '' = zonder groep
    plaatsen = {plaats: {'week_capa': ..., 'groep': ...}}
    Geeft (uitkomsten per plaats, overhead per machine-uur, totaal productieve uren).
    """
    ingevuld = {p: m for p, m in (machines or {}).items() if m and p in plaatsen}
    totaal_uren = sum(
        productieve_uren(m, algemeen, plaatsen[p]["week_capa"])[0] for p, m in ingevuld.items()
    )
    overhead_per_uur = 0.0
    if overhead_methode(algemeen) in ("bedrag", "beide") and totaal_uren > 0:
        overhead_per_uur = getal(algemeen.get("overhead_per_jaar")) / totaal_uren

    uitkomsten = {}
    for plaats, machine in ingevuld.items():
        info = plaatsen[plaats]
        loon = getal((loon_per_uur or {}).get(info.get("groep") or ""))
        uitkomsten[plaats] = bereken(machine, algemeen, info["week_capa"], loon, overhead_per_uur)
    return uitkomsten, overhead_per_uur, totaal_uren


def inkomen(uren, tarief):
    """Gewerkte uren × uurtarief; None als het tarief onbekend is."""
    if tarief is None:
        return None
    return getal(uren) * tarief


def gewerkte_uren_per_plaats(regels, weken=None, omzetten=None):
    """
    Telt de gewerkte uren (AO_TIJDR-import van de Productieplanning) op per bewerkingsplaats.
    regels   = lijst met {'bewerkingsplaats', 'jaarWeek', 'uren'}
    weken    = alleen deze jaar-weken meetellen (None = alles)
    omzetten = functie die een oude bewerkingsplaats omzet naar de huidige (bijv. juiste_plaats)
    """
    totaal = {}
    for regel in regels or []:
        if weken is not None and str(regel.get("jaarWeek")).strip() not in weken:
            continue
        plaats = str(regel.get("bewerkingsplaats") or "").strip()
        if plaats and omzetten:
            plaats = omzetten(plaats)
        if plaats:
            totaal[plaats] = totaal.get(plaats, 0.0) + getal(regel.get("uren"))
    return totaal


def laatste_weken(regels, aantal=52):
    """De laatste `aantal` jaar-weken die in de regels voorkomen (bijv. '2026-45')."""
    alle = sorted({str(r.get("jaarWeek")).strip() for r in regels or [] if r.get("jaarWeek")})
    return set(alle[-aantal:])


# Rekenvoorbeeld met verzonnen cijfers (alleen voor de uitleg in de app, geen echte machine)
VOORBEELD_MACHINE = {
    "aanschafprijs": 300000,
    "restwaarde": 30000,
    "levensduur_jaren": 10,
    "vloeroppervlak_m2": 30,
    "vermogen_kw": 15,
    "belasting_procent": 60,
    "onderhoud_per_jaar": 9000,
    "productieve_uren_per_jaar": 2800,
    "operator_bezetting": 1,
}
VOORBEELD_ALGEMEEN = {
    "rente_procent": 5,
    "prijs_m2_per_jaar": 80,
    "stroomprijs_kwh": 0.25,
    "overhead_methode": "procent",
    "opslag_algemene_kosten_procent": 0,
}
# Verzonnen medewerker: € 3.000 per 4 weken × 13 = € 39.000 basisloon
# + 10% ploegentoeslag (€ 3.900) + 8% vakantiegeld (€ 3.120) = € 46.020
# + 30% werkgeverslasten (€ 13.806) = € 59.826 ÷ 1.500 uur = € 39,88 per uur
VOORBEELD_PERSOON = {
    "naam": "Voorbeeld",
    "groep": "A",
    "salaris_4_weken": 3000,
    "ploegentoeslag_procent": 10,
    "vakantiegeld_procent": 8,
    "werkgeverslasten_procent": 30,
    "productieve_uren_per_jaar": 1500,
}


def tarieven_uit_opslag(opgeslagen, plaatsen):
    """
    Alle uitkomsten per bewerkingsplaats uit de opgeslagen gegevens van de pagina
    Machine-uurtarief ({'algemeen', 'personeel', 'machines'}).
    plaatsen = {plaats: {'week_capa', 'groep'}}. Geeft {plaats: uitkomst van bereken}.
    """
    opgeslagen = opgeslagen or {}
    loon = {g: r["per_uur"] for g, r in loon_per_groep(opgeslagen.get("personeel")).items()}
    uitkomsten, _, _ = bereken_alle(
        opgeslagen.get("machines", {}), opgeslagen.get("algemeen", {}), loon, plaatsen
    )
    return uitkomsten
