"""
Vak "Ruw gietwerk" op de plattegrond verspaning (Dashboard): palletplekken, een aantal naast elkaar
(in te stellen, utils/gietwerk_opslag.py) en 3 hoog. Het plaatsen gaat zoals bij de andere palletplekken
(tabel verspaning_dragers); het artikelnummer moet beginnen met E.R. Zonder Streamlit, zodat het te testen is.

Plekcode: RG-kolom-rij, kolom 1 = links, rij 1 = onder (bv. RG-03-2).
"""

HOOG = 3  # pallets boven elkaar (vast)
BREED_STANDAARD = 6  # pallets naast elkaar als er nog niets is ingesteld
BREED_MAX = 12
BEGIN_ARTIKEL = "E.R"


def plekcode(kolom, rij):
    """(3, 2) -> 'RG-03-2'."""
    return f"RG-{kolom:02d}-{rij}"


def ontleed(code):
    """'RG-03-2' -> {'kolom': 3, 'rij': 2}; None als het geen plek ruw gietwerk is."""
    try:
        voor, kolom, rij = str(code or "").strip().upper().split("-")
        uitkomst = {"kolom": int(kolom), "rij": int(rij)}
    except ValueError:
        return None
    if voor != "RG" or not (1 <= uitkomst["kolom"] <= BREED_MAX) or not (1 <= uitkomst["rij"] <= HOOG):
        return None
    return uitkomst


def is_plek(code):
    return ontleed(code) is not None


def schoon_breed(waarde):
    """Geldig aantal pallets naast elkaar (1..BREED_MAX); onleesbaar = standaard."""
    try:
        breed = int(waarde)
    except (TypeError, ValueError):
        return BREED_STANDAARD
    return min(max(breed, 1), BREED_MAX)


def is_gietwerk_artikel(artikelnummer):
    """Begint het artikelnummer met E.R (hoofdletters maakt niet uit)?"""
    return str(artikelnummer or "").strip().upper().startswith(BEGIN_ARTIKEL)


def gietwerk_artikelen(artikelnummers):
    """Alleen de artikelnummers die met E.R beginnen, gesorteerd."""
    return sorted(n for n in artikelnummers if is_gietwerk_artikel(n))


def bezet_buiten(inhoud, breed):
    """Bezette plekken ruw gietwerk die wegvallen als er nog maar `breed` pallets naast elkaar staan."""
    return sorted(c for c, items in inhoud.items() if items and (ontleed(c) or {"kolom": 0})["kolom"] > breed)
