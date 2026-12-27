"""
Hoeveel onderdelen van een productieorder zijn gemaakt, goed en afgekeurd. Zonder Streamlit.

Dezelfde onderdelen gaan langs meer bewerkingen (draaien, vertanden, wassen) en worden bij elke
bewerking gemeld. Ze tellen daarom één keer (afgesproken met de gebruiker):
  geproduceerd = de bewerking met de meeste onderdelen (goed + afkeur)
  afkeur       = de afkeur van alle bewerkingen samen
  goed         = geproduceerd - afkeur (dit gaat naar de voorraad)
"""

from data.bewerkingsplaatsen import juiste_plaats
from data.machines import plaats_van_machine
from utils.pce import basis_nummer


def _getal(waarde):
    try:
        return int(float(waarde or 0))
    except (TypeError, ValueError):  # leeg (NaN) of onleesbaar
        return 0


def tel_order(registraties):
    """(geproduceerd, goed, afkeur) van de registraties van één productieorder."""
    per_plaats = {}
    afkeur = 0
    for r in registraties:
        plaats = juiste_plaats(plaats_van_machine(r.get("machine") or r.get("bewerkingsplaats") or ""))
        afgekeurd = _getal(r.get("totaal_afkeur"))
        afkeur += afgekeurd
        per_plaats[plaats] = per_plaats.get(plaats, 0) + _getal(r.get("aantal_goed")) + afgekeurd
    geproduceerd = max(per_plaats.values(), default=0)
    return geproduceerd, max(geproduceerd - afkeur, 0), afkeur


def order_sleutel(registratie):
    """Registraties met dezelfde sleutel horen bij één order: het nummer vóór de "/", want
    12345/010 en 12345/020 zijn stappen van order 12345 (net als bij de PCE). Een Excelregel is altijd een eigen regel."""
    return registratie.get("sleutel") or basis_nummer(registratie.get("productieordernr"))


def tel_alles(registraties):
    """(geproduceerd, goed, afkeur) van alle orders samen."""
    per_order = {}
    for r in registraties:
        per_order.setdefault(order_sleutel(r), []).append(r)
    tellingen = [tel_order(regels) for regels in per_order.values()]
    return tuple(sum(t[i] for t in tellingen) for i in range(3))
