"""
Vak "Ruw gietwerk" op de plattegrond verspaning: pallets, een aantal naast elkaar (in te stellen) en 3 hoog.
Per pallet één artikelnummer dat begint met E.R. Zonder Streamlit, zodat het te testen is.

Plekcode: RG-kolom-rij, kolom 1 = links, rij 1 = onder (bv. RG-03-2).
"""

HOOG = 3  # pallets boven elkaar (vast)
BREED_STANDAARD = 6  # pallets naast elkaar als er nog niets is ingesteld
BREED_MAX = 12
BEGIN_ARTIKEL = "E.R"


def plekcode(kolom, rij):
    """(3, 2) -> 'RG-03-2'."""
    return f"RG-{kolom:02d}-{rij}"


def plekken(breed):
    """Alle plekcodes, kolom voor kolom, van onder naar boven."""
    return [plekcode(k, r) for k in range(1, breed + 1) for r in range(1, HOOG + 1)]


def ontleed(code, breed):
    """'RG-03-2' -> {'kolom': 3, 'rij': 2}; None als de plek (bij deze breedte) niet bestaat."""
    try:
        voor, kolom, rij = str(code).strip().upper().split("-")
        uitkomst = {"kolom": int(kolom), "rij": int(rij)}
    except ValueError:
        return None
    if voor != "RG" or not (1 <= uitkomst["kolom"] <= breed) or not (1 <= uitkomst["rij"] <= HOOG):
        return None
    return uitkomst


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


def controleer_artikel(artikelnummer):
    """Lege tekst als het artikel goed is, anders de melding."""
    if not str(artikelnummer or "").strip():
        return "Kies een artikelnummer."
    if not is_gietwerk_artikel(artikelnummer):
        return f"Het artikelnummer moet beginnen met {BEGIN_ARTIKEL}."
    return ""


def bezet_buiten(pallets, breed):
    """Bezette plekken die wegvallen als er nog maar `breed` pallets naast elkaar zijn."""
    return sorted(c for c in pallets if (ontleed(c, BREED_MAX) or {"kolom": 0})["kolom"] > breed)


def zoek_pallets(pallets, zoek, omschrijvingen=None):
    """Plekken waarvan artikelnummer, omschrijving of plekcode bij de zoekopdracht past."""
    zoek = str(zoek or "").strip().lower()
    if not zoek:
        return set()
    omschrijvingen = omschrijvingen or {}
    gevonden = set()
    for code, pallet in pallets.items():
        artikel = str(pallet.get("artikelnummer") or "")
        if zoek in artikel.lower() or zoek in str(omschrijvingen.get(artikel, "")).lower() or code.lower().startswith(zoek):
            gevonden.add(code)
    return gevonden
