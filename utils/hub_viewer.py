"""
Alleen-lezen viewer van het Dashboard (plattegrond verspaning) voor de lokale hub.

De hub haalt de tabellen hieronder op met de login van de gebruiker zelf (Row Level Security
blijft gelden) en geeft ze aan bouw_plattegrond(). Die tekent dezelfde plattegrond en stellingen
als de app (utils/plattegrond_tekening.py, utils/stelling_tekening.py) en geeft per klikbaar
onderdeel (data-kies) alleen informatie terug: geen knoppen, geen acties, niets om op te slaan.
Zonder Streamlit, zodat het te testen is. Versie apart van utils/hub_summary.py.
"""

import re

from data.bewerkingsplaatsen import groepnaam_van, omschrijving_van
from utils.plattegrond_tekening import bovenaanzicht
from utils.ruw_gietwerk import BREED_STANDAARD, schoon_breed
from utils.stelling_indeling import MACHINES, REKKEN, SOORTEN, item_titel, per_locatie, plek_info, soort_van
from utils.stelling_tekening import telling, vooraanzicht

CONTRACT_VERSION = 1
PLATTEGROND = "plattegrond"
# Tabel -> kolommen die de hub mag lezen (alleen deze, alleen lezen)
VIEWER_TABELLEN = {
    "verspaning_bundels": "id,locatie,materiaalsoort,diameter,lengte,aantal,po_nummer,artikelnummer",
    "verspaning_dragers": "id,locatie,soort,artikelnummer,po_nummer,aantal",
    "ruw_gietwerk_instelling": "id,breed",
}
VIEWER_GEGEVENS = ("voorraad",)  # alleen voor de omschrijving van een artikel
_KIES = re.compile(r'data-kies="([^"]+)"')


def _id(rij):
    try:
        return int(rij.get("id") or 0)
    except (TypeError, ValueError):
        return 0


def _tekst(item):
    tekst = item_titel(item)
    return tekst + (f" ({item['omschrijving']})" if item.get("omschrijving") else "")


def _info(kies, inhoud):
    """Wat de viewer toont bij een tik: titel, ondertitel, regels en eventueel een andere weergave."""
    soort, _, waarde = kies.partition(":")
    if soort == "machine" and waarde in MACHINES:
        plaats = MACHINES[waarde][0]
        regels = [groepnaam_van(plaats)] if plaats else []
        if omschrijving_van(plaats):
            regels.append(omschrijving_van(plaats))
        return {"title": waarde, "subtitle": f"Bewerkingsplaats {plaats}" if plaats else "Geen bewerkingsplaats",
                "lines": regels}
    if soort == "rek" and waarde in REKKEN:
        return {"title": f"Stelling {waarde}", "subtitle": telling([waarde], inhoud), "lines": [],
                "view": f"rek:{waarde}"}
    if soort == "loc":
        info = plek_info(waarde) or {"code": waarde, "titel": ""}
        items = inhoud.get(info["code"]) or inhoud.get(waarde) or []
        regels = [f"{SOORTEN[soort_van(b)]}: {_tekst(b)}" for b in items] or ["Deze plek is leeg."]
        return {"title": info["code"], "subtitle": info["titel"], "lines": regels}
    return None


def bouw_plattegrond(gegevens, tabellen, ontbreekt=()):
    """
    gegevens: {'voorraad': {'data': [...], 'bijgewerkt': ...} of None};
    tabellen: tabel uit VIEWER_TABELLEN -> rijen; ontbreekt: tabellen die niet gelezen konden worden.
    Geeft het viewer-contract: weergaven (SVG) en per data-kies de informatie.
    """
    voorraad = gegevens.get("voorraad") or {}
    omschrijvingen = {
        str(a.get("artikelnummer")): str(a.get("omschrijving") or "")
        for a in (voorraad.get("data") or []) if isinstance(a, dict) and a.get("artikelnummer")
    }
    bundels = sorted(tabellen.get("verspaning_bundels") or [], key=_id)
    dragers = sorted(tabellen.get("verspaning_dragers") or [], key=_id)
    inhoud = per_locatie(bundels, dragers, omschrijvingen)
    instelling = [r for r in tabellen.get("ruw_gietwerk_instelling") or [] if _id(r) == 1]
    breed = schoon_breed(instelling[0].get("breed")) if instelling else BREED_STANDAARD

    weergaven = [{"key": PLATTEGROND, "label": "Plattegrond", "svg": bovenaanzicht(inhoud, (), breed)}]
    weergaven += [{"key": f"rek:{r}", "label": f"Stelling {r}", "svg": vooraanzicht(r, inhoud)} for r in REKKEN]
    onderdelen = {}
    for weergave in weergaven:
        for kies in _KIES.findall(weergave["svg"]):
            if kies not in onderdelen and (info := _info(kies, inhoud)):
                onderdelen[kies] = info
    return {
        "contract_version": CONTRACT_VERSION,
        "state": "ready",
        "title": "Plattegrond verspaning",
        "views": weergaven,
        "items": onderdelen,
        "missing": sorted(ontbreekt),
        "source_updated": voorraad.get("bijgewerkt"),
        "legend": "Blauw = materiaal, grijs = bak, bruin = pallet, gestippeld = leeg.",
    }
