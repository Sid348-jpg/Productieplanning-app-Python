"""
Indeling van de verspaning: de machines en de materiaalstellingen (bovenaanzicht).
Zonder Streamlit, zodat het te testen is.

Dezelfde stellingen en locatiecodes als in de logistiek-app (logistiek/indeling.py,
lijn "VSTEL"): beide apps delen de tabel logistiek_bakken in Supabase.
LET OP: aantal stellingen, vakken en niveaus is nog aangenomen; pas het in beide apps aan.
"""

NIVEAUS = 5  # niveaus per stelling, 1 = onderste

# Stelling -> aantal vakken naast elkaar
REKKEN = {"VSA": 4, "VSB": 4}

# Machines per groep, van links naar rechts zoals in de hal.
# code = bewerkingsplaats (data/bewerkingsplaatsen.py); kleur = kleur op de tekening van de gebruiker;
# nog_niet = machines die nog niet op de plattegrond staan.
VERSPANING = [
    {"id": "ZAGEN", "naam": "Habrama / Kasto", "vlak": "zaag", "kleur": "#e0559a",
     "machines": [("Habrama", "VT005"), ("Kasto", "ZG002")]},
    {"id": "EE", "naam": "Eisele / Emag", "vlak": "ee", "kleur": "#7b3fd0",
     "machines": [("Eisele", "ZG003"), ("Emag VL100", "DR001")]},
    {"id": "FREZEN", "naam": "Frezen", "vlak": "frees", "kleur": "#f08c00",
     "machines": [("HEC500D 2", "FR004"), ("H50-3", "FR003"), ("H50-2", "FR002"), ("H50-1", "FR001")]},
    {"id": "STAR", "naam": "Star", "vlak": "star", "kleur": "#2e9e4f",
     "machines": [("Star SR38-1", "DR0043")], "nog_niet": ["Star SR38-2"]},
    {"id": "SPRINT", "naam": "Sprints", "vlak": "sprint", "kleur": "#2f6db5",
     "machines": [("Sprint 65-3", "DR0042"), ("Sprint 65-2", "DR0042"), ("Sprint 65-1", "DR004"),
                  ("Sprint 50", "DR003")]},
    {"id": "VERTANDEN", "naam": "Vertanden", "vlak": "vt", "kleur": "#e8b400",
     "machines": [("P90", "VT004"), ("P60", "VT003"), ("P200", "VT002")]},
]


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


def zoek_locaties(bakken, zoek):
    """Locaties die bij de zoekopdracht horen: artikelnummer, omschrijving of (begin van) locatiecode."""
    zoek = str(zoek or "").strip().lower()
    if not zoek:
        return set()
    return {
        code for code, bak in bakken.items()
        if zoek in str(bak.get("artikelnummer", "")).lower() or zoek in str(bak.get("omschrijving", "")).lower()
    } | {code for code in alle_locaties() if code.lower().startswith(zoek)}
