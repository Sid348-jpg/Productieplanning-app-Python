"""
Keuzelijsten voor het formulier van Gereedschap testen:
- machines per bewerking (uit data/bewerkingsplaatsen.py en data/machines.py)
- F-artikelen uit de voorraad (LM_MAT)
"""

from data.bewerkingsplaatsen import BEWERKINGSPLAATSEN
from data.machines import machines_van
from utils.voorraadwaarde import artikelgroep

# Welke machinegroep bij welke bewerking hoort
# Velden (en het begin van hun labels) die bij "Meerdere snedes" per snede gelden
SNEDE_VELDEN = ("snedediepte_ap", "snedebreedte_ae", "snijlengte")
SNEDE_LABELS = ("Snedediepte", "Snedebreedte", "Snijlengte", "Freesbaanlengte")

GROEP_PER_BEWERKING = {"Draaien": "A", "Frezen": "C", "Vertanden": "D"}


def machines_voor(bewerking):
    """Lijst van (machine, bewerkingsplaats) voor een bewerking.

    Een bewerkingsplaats met meerdere machines (bijv. DR0042) geeft elke machine
    apart (Sprint 65-2, Sprint 65-3); anders is de omschrijving de machine.
    """
    groep = GROEP_PER_BEWERKING.get(bewerking)
    lijst = []
    for b in BEWERKINGSPLAATSEN:
        if not isinstance(b, dict) or b.get("groep") != groep:
            continue
        losse = machines_van(b["plaats"])
        if losse == [b["plaats"]]:
            losse = [b["omschrijving"]]
        lijst.extend((machine, b["plaats"]) for machine in losse)
    return lijst


def f_artikelen(voorraad):
    """{artikelnummer: omschrijving} van alle F-artikelen, gesorteerd op nummer."""
    artikelen = {}
    for regel in voorraad or []:
        nummer = str(regel.get("artikelnummer") or "").strip()
        if nummer and artikelgroep(nummer) == "F":
            artikelen[nummer] = str(regel.get("omschrijving") or "").strip()
    return dict(sorted(artikelen.items()))


# Snijgegevens per rekenwijze (zie utils/gereedschap_berekening.rekenwijze):
# (kolom, label, stap, opmaak)
_VC = ("vc", "Snijsnelheid vc (m/min)", 5.0, "%.0f")
_F = ("voeding_f", "Voeding f (mm/omw)", 0.01, "%.3f")
_FZ = ("voeding_fz", "Voeding per tand fz (mm)", 0.01, "%.3f")
_Z = ("aantal_tanden", "Aantal tanden z", 1, "%d")
_SPOED = ("spoed", "Spoed P (mm)", 0.05, "%.2f")
VELDEN_PER_WIJZE = {
    "draaien": [_VC, _F, ("snedediepte_ap", "Snedediepte ap (mm)", 0.1, "%.2f"),
                ("diameter", "Werkstukdiameter D (mm)", 1.0, "%.1f"),
                ("snijlengte", "Snijlengte L (mm)", 1.0, "%.1f")],
    "insteken": [_VC, _F, ("diameter", "Werkstukdiameter D (mm)", 1.0, "%.1f"),
                 ("snedediepte_ap", "Insteekdiepte (mm)", 0.1, "%.2f"),
                 ("snedebreedte_ae", "Steekbreedte (mm)", 0.1, "%.2f")],
    "afsteken": [_VC, _F, ("diameter", "Werkstukdiameter D (mm)", 1.0, "%.1f"),
                 ("snedebreedte_ae", "Steekbreedte (mm)", 0.1, "%.2f")],
    "draadsnijden": [_VC, ("diameter", "Draaddiameter D (mm)", 1.0, "%.1f"), _SPOED,
                     ("aantal_snedes", "Aantal snedes", 1, "%d"),
                     ("snijlengte", "Draadlengte L (mm)", 1.0, "%.1f")],
    "boren": [_VC, _F, ("diameter", "Boordiameter D (mm)", 0.1, "%.2f"),
              ("snijlengte", "Boordiepte L (mm)", 1.0, "%.1f")],
    "tappen": [_VC, ("diameter", "Draaddiameter D (mm)", 1.0, "%.1f"), _SPOED,
               ("snijlengte", "Draaddiepte L (mm)", 1.0, "%.1f")],
    "ruimen": [_VC, _F, ("diameter", "Ruimerdiameter D (mm)", 0.01, "%.2f"),
               ("snijlengte", "Ruimdiepte L (mm)", 1.0, "%.1f")],
    "spiebaan": [("snedediepte_ap", "Max. diepte (mm)", 0.1, "%.2f"),
                 ("toerental", "Ingaand toerental (omw/min)", 10.0, "%.0f"),
                 ("voeding_f", "Voeding f (mm/omw ingaand)", 0.001, "%.3f")],
    "vertanden": [_VC, _FZ, ("aantal_tanden", "Aantal tanden frees z", 1, "%d"),
                  ("diameter", "Freesdiameter D (mm)", 1.0, "%.1f"),
                  ("snedediepte_ap", "Tandhoogte (mm)", 0.1, "%.2f"),
                  ("snijlengte", "L (mm)", 1.0, "%.1f")],
    "frezen": [_VC, _FZ, _Z, ("diameter", "Freesdiameter D (mm)", 1.0, "%.1f"),
               ("snedediepte_ap", "Snedediepte ap (mm)", 0.1, "%.2f"),
               ("snedebreedte_ae", "Snedebreedte ae (mm)", 0.1, "%.2f"),
               ("snijlengte", "Freesbaanlengte L (mm)", 1.0, "%.1f")],
    "draadfrezen": [_VC, _FZ, _Z, ("diameter", "Freesdiameter D (mm)", 1.0, "%.1f"), _SPOED,
                    ("snijlengte", "Freesbaanlengte L (mm, uit het programma)", 1.0, "%.1f")],
    "geen": [_VC, ("voeding_f", "Voeding (mm/omw)", 0.1, "%.2f")],
}


def velden_voor(test):
    """Snijgegevens-velden voor een test (dict met bewerking en soort_bewerking)."""
    from utils.gereedschap_berekening import VERTAND_PRODUCTEN, rekenwijze
    wijze = rekenwijze(test)
    velden = VELDEN_PER_WIJZE[wijze]
    if wijze == "vertanden":
        # Label van L hangt af van het product (tandwiel, worm, wormwiel)
        label = VERTAND_PRODUCTEN.get(test.get("vertand_product"), "L (mm)")
        velden = [(v, label if v == "snijlengte" else l, s, o) for v, l, s, o in velden]
    return velden


# Soort gereedschap: de standaardlijst bij Gereedschap testen (plus eigen soorten)
STANDAARD_TYPES = [
    "Wisselplaat", "VHM frees", "VHM boor",
    "Wisselpuntboor", "Tap", "Draadfrees",
]



def kies_uit(opties, waarde):
    """De optie die gelijk is aan de waarde (hoofdletters en spaties maken niet uit), anders None."""
    schoon = "".join(str(waarde or "").split()).lower()
    if not schoon:
        return None
    for optie in opties:
        if "".join(str(optie).split()).lower() == schoon:
            return optie
    return None
