"""
Welke machinetekening (uit components/machine_tekening.py) bij een bewerkingsplaats hoort.
(Stond eerst bij het oude Dashboard met de grote knoppen; dat is vervangen door de plattegrond.)
"""

from data.onderhoud import ONDERHOUD_MACHINES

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
