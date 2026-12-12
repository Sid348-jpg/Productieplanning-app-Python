"""
Voorraadbeheer (paginas/voorraad.py) in de nieuwe stijl (utils/kaart_stijl.py):
per artikel een aantikbare tegel met status en de voorraadgetallen als blokjes.
"""

from utils import kaart_stijl as ks
from utils.tabel_stijl import PIL_STATUS

PER_KEER = 30  # zoveel tegels tegelijk, daarna "Toon meer"
_WEG = ["🟢 ", "🟠 ", "🟣 ", "✅ ", "🔴 ", "🔧 "]


def status_tekst(status):
    for teken in _WEG:
        status = status.replace(teken, "")
    return status


def euro(waarde):
    return "€ " + f"{waarde:.4f}".replace(".", ",")


def status_kleur(status):
    """Kleur van de pil; ook bij een status met extra tekst (bijv. '🟠 Gestopt 120/500')."""
    for naam, kleur in PIL_STATUS.items():
        if status == naam or status.startswith(naam + " "):
            return kleur
    return None


def artikel_tegel(rij):
    """Tegel van één artikel. rij: dict met artikelnummer, omschrijving, status, voorraad,
    reserveringen, beschikbaar, minimum en kostprijs."""
    status = rij.get("status") or ""
    kleur = status_kleur(status)
    pillen = ks.pil(status_tekst(status), *kleur) if kleur else ""
    streep = kleur[1] if kleur else "#d6d8dc"
    beschikbaar = rij.get("beschikbaar") or 0
    chips = (
        ks.chip(f"Voorraad <b>{ks.getal(rij.get('voorraad') or 0, 0)}</b>")
        + ks.chip(f"Gereserveerd {ks.getal(rij.get('reserveringen') or 0, 0)}")
        + ks.chip(f"Beschikbaar <b>{ks.getal(beschikbaar, 0)}</b>", "rood" if beschikbaar < 0 else "")
    )
    if rij.get("minimum"):
        chips += ks.chip(f"Min. {ks.getal(rij['minimum'], 0)}")
    if rij.get("kostprijs"):
        chips += ks.chip(f"Kostprijs {euro(rij['kostprijs'])}")
    return (f"<div class='ks-tegel' style='border-left-color:{streep}'>"
            f"<div class='ks-tegelkop'><div><div class='ks-art'>{ks.e(rij.get('artikelnummer'))}</div>"
            f"<div class='ks-sub'>{ks.e(rij.get('omschrijving') or '')}</div></div>"
            f"<div class='ks-pillen'>{pillen}</div></div>"
            f"<div class='ks-chips'>{chips}</div></div>")
