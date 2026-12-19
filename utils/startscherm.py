"""
Het nieuwe Dashboard (paginas/startscherm.py): grote knoppen voor de werkvloer.

Order starten / Order stoppen: eerst de machinegroep, dan de machine, dan de
Productieplanning met alleen die machine. Hier staat welke groepen en machines er
zijn en welke tekening (uit components/machine_tekening.py) erbij hoort.
"""

from data.bewerkingsplaatsen import BEWERKINGSPLAATSEN, GROEP_NAMEN, omschrijving_van, volgorde_van
from data.machines import machines_van
from data.onderhoud import ONDERHOUD_MACHINES

# Tekening per machinegroep
GROEP_SOORT = {"A": "draaien", "B": "zagen", "C": "frezen", "D": "vertanden", "E": "vertanden", "F": "wassen", "G": "wassen", "H": "afpersen", "I": "brootsen"}

# Tekening per machine: eerst zoals bij Wekelijks onderhoud, anders op de code
_SOORT_ONDERHOUD = {plaats: soort for _g, plaats, _n, soort in ONDERHOUD_MACHINES}
_SOORT_CODE = [
    ("WAS", "wassen"),
    ("BR", "brootsen"),
    ("AFPERS", "afpersen"),
    ("BN", "boren"),
    ("ZG", "zagen"),
    ("FR", "frezen"),
    ("VT", "vertanden"),
    ("DR", "draaien"),
]


def soort_van(plaats):
    """Welke machinetekening bij een bewerkingsplaats hoort (bijv. 'frezen')."""
    if plaats in _SOORT_ONDERHOUD:
        return _SOORT_ONDERHOUD[plaats]
    for begin, soort in _SOORT_CODE:
        if str(plaats).startswith(begin):
            return soort
    return "draaien"


def groepen():
    """Lijst met (letter, keuzetekst voor de planning, naam), bijv. ('A', 'A - Draaien', 'Draaien')."""
    return [(letter, f"{letter} - {naam}", naam) for letter, naam in GROEP_NAMEN.items()]


def machines_in_groep(letter):
    """Machines van een groep, in de volgorde van de planning, als
    (bewerkingsplaats, naam, tekening). Een bewerkingsplaats met meerdere
    machines (DR0042, DR0043) staat er per machine in, met dezelfde plaats."""
    plaatsen = sorted(
        (b["plaats"] for b in BEWERKINGSPLAATSEN if b["groep"] == letter), key=volgorde_van
    )
    lijst = []
    for plaats in plaatsen:
        losse = machines_van(plaats)
        if len(losse) > 1:
            lijst += [(plaats, naam, soort_van(plaats)) for naam in losse]
        else:
            lijst.append((plaats, omschrijving_van(plaats) or plaats, soort_van(plaats)))
    return lijst
