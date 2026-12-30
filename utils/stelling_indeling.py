"""
Indeling van de verspaning: de machines en de materiaalstellingen (bovenaanzicht).
Zonder Streamlit, zodat het te testen is.

Dezelfde stellingen en locatiecodes als in de logistiek-app (logistiek/indeling.py,
lijn "VSTEL"). De bundels staan in de tabel verspaning_bundels (meerdere per plek).
Stellingen voor staven van 6 m: 6 vakken breed, 6 niveaus hoog.
LET OP: het aantal stellingen (2) is nog aangenomen; pas het in beide apps aan.
"""

from utils import ruw_gietwerk as rg

NIVEAUS = 6  # niveaus per stelling, 1 = onderste
LENGTE_STELLING_M = 6  # stellingen voor staven tot 6 m

# Stelling -> aantal vakken naast elkaar
REKKEN = {"VSA": 6, "VSB": 6}

# Machines op de plattegrond: naam -> (bewerkingsplaats, soort tekening uit components/machine_tekening.py).
# code = bewerkingsplaats (data/bewerkingsplaatsen.py). De plek op de plattegrond staat in
# utils/plattegrond_tekening.py (afgesproken ontwerp, tools/ontwerp_plattegrond/).
MACHINES = {
    "Habrama": ("VT005", "zagen"), "Kasto": ("ZG002", "zagen"),
    "Eisele": ("ZG003", "zagen"), "Emag VL100": ("DR001", "draaien"),
    "HEC500D 2": ("FR004", "frezen"), "H50-3": ("FR003", "frezen"), "H50-2": ("FR002", "frezen"),
    "H50-1": ("FR001", "frezen"),
    "WAS001": ("WAS001", "wassen"), "WAS002": ("WAS002", "wassen"),
    "Star SR38-2": ("DR0043", "langdraaien"), "Star SR38-1": ("DR0043", "langdraaien"),
    "Sprint 65-3": ("DR0042", "draaien"), "Sprint 65-2": ("DR0042", "draaien"), "Sprint 65-1": ("DR004", "draaien"),
    "Sprint 50": ("DR003", "draaien"),
    "CTX400": ("DR005", "draaien"), "HEC500D 1": ("FR005", "frezen"),  # links onder (voorheen Draaibank / Freesbank)
    "Broots": ("BR001", "brootsen"),  # boven HEC500D 1
    "P90": ("VT004", "vertanden"), "P60": ("VT003", "vertanden"), "P200": ("VT002", "vertanden"),
}

# Robots op de plattegrond: naam -> (code, soort, in_aanbouw). Een robot is geen bewerkingsplaats in Bemet:
# de code is alleen voor Storingen & onderhoud (groep "Robots", geen invloed op de planning).
# In aanbouw = lampje grijs (nog niet in gebruik).
ROBOTS = {
    "KUKA Eisele": ("RB001", "KUKA", False),
    "KUKA Vertanden": ("RB002", "KUKA", True),
    "UR10 Star SR38-2": ("RB003", "UR10", True),
    "UR10 Star SR38-1": ("RB004", "UR10", True),
    "UR10 Sprint 65-3": ("RB005", "UR10", False),
    "UR10 Sprint 65-2": ("RB006", "UR10", False),
}
ROBOT_GROEP = "Robots"
ROBOT_INFO = {code: {"plaats": code, "groep": ROBOT_GROEP, "omschrijving": naam} for naam, (code, _s, _a) in ROBOTS.items()}


# Wat er op een plek mag staan: bundel materiaal, De Gier-bak of europallet
SOORTEN = {"materiaal": "Materiaal", "bak": "Bak", "pallet": "Pallet"}
DRAGER_NAAM = {"bak": ("bak", "bakken"), "pallet": ("pallet", "pallets")}
FREESMACHINES = ("HEC500D 2", "H50-3", "H50-2", "H50-1")
GIETWERK_PLEKKEN = 4  # pallets "Gietwerk te wassen" (max 8; later in te stellen door de beheerder)
WAS_BAKKEN = 6  # De Gier-bakken naast WAS001: 3 breed, 2 hoog
GEREED_PLEKKEN = 8  # parkeerplaats gereed product (De Gier-bakken) onder de Emag: controle, dan naar voorraad

# kaart "Uitbesteed (nu weg)": De Gier-bakken die bij de verzinkerij of harderij zijn (zelf plaatsen en weghalen)
UITBESTEED = {"ZINK": "Verzinkerij", "SABO": "Harderij Sabo", "BODY": "Harderij Bodycote"}
UITBESTEED_PLEKKEN = 6  # bakken per rij
UB_PARKEREN = {"UBH": "UB Harderij", "UBV": "Verzinken"}  # parkeerplaatsen in het Centraal magazijn: straks naar de leverancier
UB_PLEKKEN = 8  # bakken per parkeerplaats (4 breed, 2 hoog)
P200_BAKKEN = 8  # De Gier-bakken "Klaar voor P200" boven de P200: 4 onder elkaar, 2 rijen (kwartslag gedraaid)


def _vloerplekken():
    """Losse bak- en palletplekken op de vloer: code -> (soort, omschrijving). Plek op de tekening:
    utils/plattegrond_tekening.py."""
    plekken = {}
    for naam in FREESMACHINES:
        code = MACHINES[naam][0]
        plekken[f"{code}-HUIS"] = ("pallet", f"Pallet huis bij {naam}")
        plekken[f"{code}-DEKSEL"] = ("pallet", f"Pallet deksel bij {naam}")
    for nr in range(1, GIETWERK_PLEKKEN + 1):
        plekken[f"GIET-{nr}"] = ("pallet", f"Gietwerk te wassen, plek {nr}")
    for nr in range(1, WAS_BAKKEN + 1):
        plekken[f"WAS001-{nr}"] = ("bak", f"Bak {nr} bij WAS001")
    for nr in range(1, GEREED_PLEKKEN + 1):
        plekken[f"GEREED-{nr}"] = ("bak", f"Gereed product (controle, dan naar voorraad), bak {nr}")
    for nr in range(1, 11):
        plekken[f"HALF-{nr:02d}"] = ("bak", f"Halffabricaten, bak {nr}")
    for nr in range(1, P200_BAKKEN + 1):
        plekken[f"P200-{nr}"] = ("bak", f"Klaar voor P200, bak {nr}")
    for voorvoegsel, naam in UB_PARKEREN.items():
        for nr in range(1, UB_PLEKKEN + 1):
            plekken[f"{voorvoegsel}-{nr}"] = ("bak", f"Parkeerplaats {naam}, bak {nr}")
    for voorvoegsel, naam in UITBESTEED.items():
        for nr in range(1, UITBESTEED_PLEKKEN + 1):
            plekken[f"{voorvoegsel}-{nr}"] = ("bak", f"Uitbesteed: {naam}, bak {nr}")
    # ruw gietwerk: alle plekken tot de grootste breedte; getekend worden er zoveel als ingesteld
    for kolom in range(1, rg.BREED_MAX + 1):
        for rij in range(1, rg.HOOG + 1):
            plekken[rg.plekcode(kolom, rij)] = ("pallet", f"Ruw gietwerk, {kolom}e van links, rij {rij} (1 = onder)")
    return plekken


VLOERPLEKKEN = _vloerplekken()


# Groepen bak- en palletplekken op de vloer: groep -> (titel, voorvoegsel van de codes). Een tik op een plek op
# de plattegrond opent de hele groep groot (venster), daar tik je de plek aan om te plaatsen of weg te halen.
BAK_GROEPEN = {
    "HALF": ("Halffabricaten", "HALF-"),
    "P200": ("Klaar voor P200", "P200-"),
    "GEREED": ("Gereed product (controle, dan naar voorraad)", "GEREED-"),
    "WAS001": ("Bakken bij WAS001", "WAS001-"),
    "GIET": ("Gietwerk te wassen", "GIET-"),
    "RG": ("Ruw gietwerk", "RG-"),
    **{v: (naam, f"{v}-") for v, naam in UB_PARKEREN.items()},
    **{v: (f"Uitbesteed: {naam}", f"{v}-") for v, naam in UITBESTEED.items()},
    **{MACHINES[naam][0]: (f"Pallets bij {naam}", f"{MACHINES[naam][0]}-") for naam in FREESMACHINES},
}


def bakgroep_van(code):
    """'HALF-03' -> 'HALF', 'FR001-HUIS' -> 'FR001'; None als de plek niet in een groep zit."""
    code = str(code or "").upper()
    return next((g for g, (_t, begin) in BAK_GROEPEN.items() if code.startswith(begin)), None)


def bakken_van_groep(groep, breed=None):
    """Alle plekken van een groep, in volgorde. Ruw gietwerk: alleen de getekende plekken (breed naast elkaar),
    bovenste rij eerst, zoals op de plattegrond."""
    begin = BAK_GROEPEN[groep][1]
    codes = [c for c in VLOERPLEKKEN if c.startswith(begin)]
    if groep == "RG":
        breed = breed or rg.BREED_STANDAARD
        plekken = [(c, rg.ontleed(c)) for c in codes]
        codes = [c for c, p in sorted(plekken, key=lambda cp: (-cp[1]["rij"], cp[1]["kolom"])) if p["kolom"] <= breed]
    return codes


def kaart_naam(code):
    """Naam op de kaart in het venster: 'Bak 3', 'Pallet 2', 'Pallet 3.2' (ruw gietwerk), 'Huis', 'Deksel'."""
    code = str(code).upper()
    if plek := rg.ontleed(code):
        return f"Pallet {plek['kolom']}.{plek['rij']}"
    laatste = code.rsplit("-", 1)[-1]
    if laatste in ("HUIS", "DEKSEL"):
        return laatste.capitalize()
    soort = VLOERPLEKKEN.get(code, ("bak",))[0]
    return f"{'Pallet' if soort == 'pallet' else 'Bak'} {laatste.lstrip('0')}"


BEGIN_ONBEWERKT = "E"  # gietwerk bij de frezen is nog niet bewerkt: E-artikelen


def is_onbewerkt_plek(code):
    """Pallet Huis/Deksel bij een freesmachine: daar staat nog onbewerkt gietwerk (E-artikelen)."""
    return str(code).upper().endswith(("-HUIS", "-DEKSEL"))


def is_gereed_plek(code):
    """Parkeerplaats gereed product (GEREED-1..): daar gaat een melding naar de controleurs."""
    return str(code).startswith("GEREED-")


def locatiecode(rek_id, vak, niveau):
    """('VSA', 2, 3) -> 'VSA-02-3' (stelling-vak-niveau)."""
    return f"{rek_id}-{vak:02d}-{niveau}"


def locaties_van(rek_id):
    """Alle locatiecodes van een stelling, vak voor vak, van onder naar boven."""
    return [locatiecode(rek_id, vak, niveau) for vak in range(1, REKKEN[rek_id] + 1) for niveau in range(1, NIVEAUS + 1)]


def alle_locaties():
    return [c for r in REKKEN for c in locaties_van(r)] + list(VLOERPLEKKEN)


def plek_info(code):
    """
    Wat een plek is: {'code', 'titel', 'soorten'} (soorten = wat er mag staan), of None als de plek niet bestaat.
    Stellingplek: materiaal, bak en pallet. Vloerplek: alleen bak of alleen pallet.
    """
    code = str(code or "").strip().upper()
    if code in VLOERPLEKKEN:
        soort, titel = VLOERPLEKKEN[code]
        return {"code": code, "titel": titel, "soorten": [soort]}
    plek = ontleed(code)
    if not plek:
        return None
    return {
        "code": code,
        "titel": f"Stelling {plek['rek']} · vak {plek['vak']:02d} · niveau {plek['niveau']}",
        "soorten": list(SOORTEN),
    }


def ontleed(code):
    """'VSA-02-3' -> {'rek': 'VSA', 'vak': 2, 'niveau': 3}; None als de locatie niet bestaat."""
    try:
        rek_id, vak, niveau = str(code).strip().upper().split("-")
        uitkomst = {"rek": rek_id, "vak": int(vak), "niveau": int(niveau)}
    except ValueError:
        return None
    if rek_id not in REKKEN or not (1 <= uitkomst["vak"] <= REKKEN[rek_id]) or not (1 <= uitkomst["niveau"] <= NIVEAUS):
        return None
    return uitkomst


def getal(waarde):
    try:
        return float(waarde or 0)
    except (TypeError, ValueError):
        return 0.0


def maat(mm):
    """6000 -> '6 m', 2500 -> '2.5 m', 0 -> ''."""
    mm = getal(mm)
    return f"{mm / 1000:g} m" if mm > 0 else ""


def soort_van(item):
    """'materiaal' (bundel), 'bak' of 'pallet'."""
    return item.get("soort") or "materiaal"


def aantal_dragers(soort, aantal):
    """('bak', 2) -> '2 bakken'; ('pallet', 1) -> '1 pallet'."""
    enkel, meer = DRAGER_NAAM[soort]
    aantal = int(getal(aantal))
    return f"{aantal} {enkel if aantal == 1 else meer}"


def item_titel(item):
    """Eén regel voor wat er op een plek ligt (bundel, bak of pallet), voor lijsten en tooltips."""
    if soort_van(item) == "materiaal":
        regel1, regel2 = bundel_regels(item)
        return " · ".join(t for t in (regel1, regel2, bundel_kenmerk(item)) if t)
    delen = [aantal_dragers(soort_van(item), item.get("aantal")), f"art. {item.get('artikelnummer') or '?'}"]
    if item.get("po_nummer"):
        delen.append(f"PO {item['po_nummer']}")
    return " · ".join(delen)


def controleer_drager(artikel, aantal, code=""):
    """Lege lijst als de bak/pallet goed is ingevuld, anders de meldingen.
    Op een plek ruw gietwerk (RG-..) moet het artikelnummer met E beginnen; bij Huis/Deksel met E."""
    fouten = []
    if not str(artikel or "").strip():
        fouten.append("Kies het artikel.")
    elif rg.is_plek(code) and not rg.is_gietwerk_artikel(artikel):
        fouten.append(f"Op ruw gietwerk moet het artikelnummer beginnen met {rg.BEGIN_ARTIKEL}.")
    elif is_onbewerkt_plek(code) and not str(artikel).strip().upper().startswith(BEGIN_ONBEWERKT):
        fouten.append(f"Bij Huis/Deksel moet het artikelnummer beginnen met {BEGIN_ONBEWERKT} (onbewerkt gietwerk).")
    if getal(aantal) < 1 or getal(aantal) != int(getal(aantal)):
        fouten.append("Vul het aantal in (een heel getal, minstens 1).")
    return fouten


def bundel_regels(bak):
    """Twee korte regels voor een bundel: ('Ø60 C45', '12 st · 6 m')."""
    diameter = getal(bak.get("diameter"))
    boven = " ".join(t for t in (f"Ø{diameter:g}" if diameter else "", str(bak.get("materiaalsoort") or "")) if t)
    onder = " · ".join(t for t in (f"{getal(bak.get('aantal')):g} st", maat(bak.get("lengte"))) if t)
    return boven or str(bak.get("artikelnummer") or "bundel"), onder


def bundel_kenmerk(bak):
    """'PO 4500123 · art. 100234' (leeg als geen van beide is ingevuld)."""
    return " · ".join(t for t in (
        f"PO {bak['po_nummer']}" if bak.get("po_nummer") else "",
        f"art. {bak['artikelnummer']}" if bak.get("artikelnummer") else "",
    ) if t)


def controleer_bundel(soort, diameter, lengte, aantal):
    """Lege lijst als de bundel goed is ingevuld, anders de meldingen."""
    fouten = []
    if not str(soort or "").strip():
        fouten.append("Vul de soort materiaal in.")
    if getal(diameter) <= 0:
        fouten.append("Vul de diameter in (mm, meer dan 0).")
    if getal(lengte) <= 0:
        fouten.append("Vul de lengte in (mm, meer dan 0).")
    elif getal(lengte) > LENGTE_STELLING_M * 1000:
        fouten.append(f"Langer dan {LENGTE_STELLING_M} m past niet in de stelling.")
    if getal(aantal) <= 0:
        fouten.append("Vul het aantal lengtes in (meer dan 0).")
    return fouten


def zoek_locaties(bakken, zoek):
    """
    Locaties die bij de zoekopdracht horen. bakken = locatie -> lijst bundels.
    Zoekt op soort, diameter (bv. Ø60 of 60), PO-nummer, artikel, omschrijving of (begin van) locatiecode.
    """
    zoek = str(zoek or "").strip().lower()
    if not zoek:
        return set()
    zonder_teken = zoek.lstrip("ø").strip()
    gevonden = set()
    for code, bundels in bakken.items():
        for bak in bundels:
            teksten = (bak.get("artikelnummer"), bak.get("omschrijving"), bak.get("materiaalsoort"), bak.get("po_nummer"))
            if any(zoek in str(t or "").lower() for t in teksten) or (
                zonder_teken and getal(bak.get("diameter")) and f"{getal(bak['diameter']):g}" == zonder_teken
            ):
                gevonden.add(code)
    return gevonden | {code for code in alle_locaties() if code.lower().startswith(zoek)}


# Knoppen in het venster van een machine op het Dashboard: sleutel -> (tekst, pagina die je ervoor nodig hebt)
MACHINE_ACTIES = {
    "starten": ("Order starten", "paginas/planning.py"),
    "stoppen": ("Order stoppen", "paginas/planning.py"),
    "storing": ("Storing melden", "paginas/storingen.py"),
    "onderhoud": ("Onderhoud melden (gepland)", "paginas/storingen.py"),
    "wekelijks": ("Wekelijks onderhoud", "paginas/onderhoud.py"),
}


def machine_acties(naam, zichtbaar, mag_stoppen, machine_codes, onderhoud_namen):
    """
    Welke knoppen iemand bij een machine ziet: alleen naar pagina's die hij mag openen (zichtbaar).
    Order stoppen ook alleen met het recht om te stoppen; orders en storingen alleen voor machines met een
    bewerkingsplaats in de planning (machine_codes); wekelijks onderhoud alleen voor machines op die lijst.
    """
    robot = naam in ROBOTS
    plaats = ROBOTS[naam][0] if robot else MACHINES[naam][0]
    acties = []
    for sleutel, (_tekst, pagina) in MACHINE_ACTIES.items():
        if pagina not in zichtbaar:
            continue
        if robot:  # robots: alleen storing en onderhoud melden
            if sleutel in ("storing", "onderhoud"):
                acties.append(sleutel)
            continue
        if sleutel in ("starten", "stoppen", "storing", "onderhoud") and plaats not in machine_codes:
            continue
        if sleutel == "stoppen" and not mag_stoppen:
            continue
        if sleutel == "wekelijks" and naam not in onderhoud_namen:
            continue
        acties.append(sleutel)
    return acties
