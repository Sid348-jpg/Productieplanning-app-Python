"""
Indeling van de verspaning: de machines en de materiaalstellingen (bovenaanzicht).
Zonder Streamlit, zodat het te testen is.

Dezelfde stellingen en locatiecodes als in de logistiek-app (logistiek/indeling.py,
lijn "VSTEL"). De bundels staan in de tabel verspaning_bundels (meerdere per plek).
Stellingen voor staven van 6 m: 6 vakken breed, 6 niveaus hoog.
LET OP: het aantal stellingen (2) is nog aangenomen; pas het in beide apps aan.
"""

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
    "WAS001": ("", "wassen"), "WAS002": ("", "wassen"),
    "Star SR38-2": ("DR0043", "langdraaien"), "Star SR38-1": ("DR0043", "langdraaien"),
    "Sprint 65-3": ("DR0042", "draaien"), "Sprint 65-2": ("DR0042", "draaien"), "Sprint 65-1": ("DR004", "draaien"),
    "Sprint 50": ("DR003", "draaien"),
    "Draaibank": ("", "draaien"), "Freesbank": ("", "frezen"),  # naam en bewerkingsplaats volgen nog
    "P90": ("VT004", "vertanden"), "P60": ("VT003", "vertanden"), "P200": ("VT002", "vertanden"),
}


def locatiecode(rek_id, vak, niveau):
    """('VSA', 2, 3) -> 'VSA-02-3' (stelling-vak-niveau)."""
    return f"{rek_id}-{vak:02d}-{niveau}"


def locaties_van(rek_id):
    """Alle locatiecodes van een stelling, vak voor vak, van onder naar boven."""
    return [locatiecode(rek_id, vak, niveau) for vak in range(1, REKKEN[rek_id] + 1) for niveau in range(1, NIVEAUS + 1)]


def alle_locaties():
    return [c for r in REKKEN for c in locaties_van(r)]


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
