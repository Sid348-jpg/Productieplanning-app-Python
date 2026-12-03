"""
Keuzelijsten voor het formulier van Gereedschap testen:
- machines per bewerking (uit data/bewerkingsplaatsen.py en data/machines.py)
- F-artikelen uit de voorraad (LM_MAT)
"""

from data.bewerkingsplaatsen import BEWERKINGSPLAATSEN
from data.machines import machines_van
from utils.voorraadwaarde import artikelgroep

# Welke machinegroep bij welke bewerking hoort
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


# Rekenvelden per bewerking: (kolom, label, stap, opmaak)
VELDEN = {
    "Draaien": [
        ("vc", "Snijsnelheid vc (m/min)", 5.0, "%.0f"),
        ("voeding_f", "Voeding f (mm/omw)", 0.01, "%.3f"),
        ("snedediepte_ap", "Snedediepte ap (mm)", 0.1, "%.2f"),
        ("diameter", "Werkstukdiameter D (mm)", 1.0, "%.1f"),
        ("snijlengte", "Snijlengte L (mm)", 1.0, "%.1f"),
    ],
    "Frezen": [
        ("vc", "Snijsnelheid vc (m/min)", 5.0, "%.0f"),
        ("voeding_fz", "Voeding per tand fz (mm)", 0.01, "%.3f"),
        ("aantal_tanden", "Aantal tanden z", 1, "%d"),
        ("diameter", "Freesdiameter D (mm)", 1.0, "%.1f"),
        ("snedediepte_ap", "Snedediepte ap (mm)", 0.1, "%.2f"),
        ("snedebreedte_ae", "Snedebreedte ae (mm)", 0.1, "%.2f"),
        ("snijlengte", "Freesbaanlengte L (mm)", 1.0, "%.1f"),
    ],
    "Vertanden": [
        ("vc", "Snijsnelheid vc (m/min)", 5.0, "%.0f"),
        ("voeding_f", "Voeding (mm/omw)", 0.1, "%.2f"),
    ],
}
