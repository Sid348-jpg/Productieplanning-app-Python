"""
Controle op het Dashboard: staan de bakken nog op de juiste parkeerplaats, en welke bewerking is misschien per
ongeluk gestart? Wordt steeds opnieuw bepaald uit de gegevens van de app, dus ook na elke gereedmelding en elke import.

Afgesproken met de gebruiker: een bak komt alleen op de lijst als hij op een parkeerplaats van een bewerkingsplaats
staat (HALF, P200, WAS001) en die bewerking gereed is: gereedgemeld in de app, of uit de weekbezetting (Bemet).
Er verandert niets vanzelf: iemand met het vinkje "Mag bakken herplaatsen" bevestigt.
"""
import datetime as dt

import streamlit as st

from utils import auto_parkeren as ap
from utils import stelling_opslag
from utils.opslag import data_versie, laad_gegevens
from utils.overgeslagen import routes_per_order
from utils.pce_route import NIET_IN_APP
from utils.status import (
    GEREED, _gereed_sleutels, _haal_tabel, _is_leeg, _order_netjes, _plaats_netjes, _sleutel, _verplaatsingen,
    status_per_bewerking, verplaatste_plaats,
)
from utils.stelling_indeling import bakgroep_van
from utils.uitbesteding import al_besteld, ub_soort, uitbesteed_per_order

# Parkeerplaats -> bewerkingsplaatsen waarvoor de bakken daar wachten (ook in sql/2026-12-bakken-en-status-herstellen.sql)
PLAATSEN_VAN = {}
for _plaats, _groep in ap.DOEL_VAN.items():
    PLAATSEN_VAN.setdefault(_groep, set()).add(_plaats)


def _nl_datum(iso):
    return dt.date.fromisoformat(iso).strftime("%d-%m-%Y") if iso else ""


def bewerkingen_van(order, planning, routes, gereed_app, kaart=None):
    """
    Alle bekende bewerkingen van een order: [(productienummer, plaats, startTheoretisch, bron)], bron = "app",
    "Bemet" of None (nog niet gereed).
    planning: (productienummer, plaats, start) uit de weekbezetting, verplaatsingen al verwerkt; routes: zoals
    routes_per_order; gereed_app: sleutels (order, plaats); kaart: verplaatsingen.
    """
    regels = [r for r in planning if _order_netjes(r[0]) == order]
    in_planning = {_plaats_netjes(r[1]) for r in regels}
    uit = [(nr, plek, start, "app" if _sleutel(nr, plek) in gereed_app else None) for nr, plek, start in regels]
    for nr, route in routes.items():
        if _order_netjes(nr) != order:
            continue
        for plek, start in route:
            plek = _plaats_netjes(verplaatste_plaats(nr, plek, kaart or {}))
            if plek not in in_planning:  # uit de weekbezetting verdwenen = klaar in Bemet
                uit.append((nr, plek, _nl_datum(start), "app" if (order, plek) in gereed_app else "Bemet"))
    return uit


def te_verplaatsen(dragers, planning, routes, gereed_app, gestart=(), kaart=None, besteld=()):
    """
    Bakken op de parkeerplaats van een bewerking die al gereed is. Per bak een woordenboek met bak, order, groep,
    plaats en bron (welke bewerking gereed is en volgens wie), volgende (plaatsen die nog komen; None = volgorde niet
    zeker) en doel: groep parkeerplekken, "" = weghalen, None = niet zeker, zelf kiezen.
    planning leeg = niets bekend: lege lijst. besteld: orders waarvan de uitbesteding al besteld is.
    """
    if not planning:
        return []
    in_planning = {_order_netjes(r[0]) for r in planning}
    staat_op = {}
    for d in dragers:
        staat_op.setdefault(_order_netjes(d.get("po_nummer")), set()).add(bakgroep_van(d.get("locatie")))
    uitkomst = []
    for bak in dragers:
        groep, order = bakgroep_van(bak.get("locatie")), _order_netjes(bak.get("po_nummer"))
        if bak.get("soort") != "bak" or not order or groep not in PLAATSEN_VAN:
            continue
        bewerkingen = [b for b in bewerkingen_van(order, planning, routes, gereed_app, kaart)
                       if _plaats_netjes(b[1]) not in NIET_IN_APP]
        hier = [b for b in bewerkingen if _plaats_netjes(b[1]) in PLAATSEN_VAN[groep]]
        if any(b[3] is None for b in hier) or (not hier and order in in_planning):
            continue  # nog niet gereed, of niet bekend waar de bak op wacht
        regel = {"bak": bak, "order": order, "groep": groep, "plaats": "", "bron": "Bemet", "volgende": None, "doel": None}
        if hier:
            def datum(b):
                return ap.plek_orders._datum(b[2]) or dt.date.max

            eigen = max(hier, key=datum)
            regel.update(plaats=_plaats_netjes(eigen[1]), bron=eigen[3])
            # Is er daarna nog meer gereed, dan telt de laatste gereede bewerking
            laatste = max((b for b in bewerkingen if b[3] and datum(b) >= datum(eigen)), key=datum)
            stappen = [(nr, plek, start, bool(bron)) for nr, plek, start, bron in bewerkingen]
            later = ap.stappen_na(stappen, laatste[0], laatste[1])
            if later is not None:
                doel = ap.bepaal_doel(stappen, laatste[0], laatste[1], gestart, bak.get("artikelnummer") or "", order in besteld)
                naar = doel[0] if doel else ""
                if naar == groep:
                    continue  # staat al goed (bijv. wacht op de volgende bewerking van dezelfde parkeerplaats)
                regel["volgende"] = [plek for _nr, plek in later]
                regel["doel"] = "" if naar in staat_op[order] else naar  # staat daar al een bak: deze is oud
        uitkomst.append(regel)
    return uitkomst


def _gestart():
    """Sleutels (order, plaats) die gestart zijn en meetellen voor de status."""
    starts = _haal_tabel("order_starts")
    if starts.empty or not {"productieordernr", "bewerkingsplaats"} <= set(starts.columns):
        return []
    return [r for r in starts.to_dict("records") if r.get("buiten_status") is not True]


def lijst_te_verplaatsen():
    """te_verplaatsen met de gegevens van de app; leeg als iets niet te lezen is (dan niets voorstellen)."""
    try:
        dragers = stelling_opslag._dragers(data_versie())
    except stelling_opslag.GeenToegang:
        return []
    if not any(bakgroep_van(d.get("locatie")) in PLAATSEN_VAN for d in dragers):
        return []
    planning = status_per_bewerking()
    if planning.empty:
        return []
    datums = planning["startTheoretisch"] if "startTheoretisch" in planning else [""] * len(planning)
    routes, _ = laad_gegevens("routes")
    per_order = uitbesteed_per_order() if any(ub_soort(d.get("artikelnummer")) for d in dragers) else {}
    return te_verplaatsen(
        dragers, list(zip(planning["productienummer"], planning["plaats"], datums)), routes_per_order(routes),
        _gereed_sleutels(_haal_tabel("afkeur_registraties")),
        {_sleutel(r["productieordernr"], r["bewerkingsplaats"]) for r in _gestart()},
        _verplaatsingen(), {o for o, regels in per_order.items() if al_besteld(regels)},
    )


def gestopte_bewerkingen(starts, planning, gereed_app):
    """
    Bewerkingen in de planning die gestopt zijn maar niet gereedgemeld: [[starts, oudste eerst]], laatst gestopte
    bewerking eerst. Loopt er nog een start, dan eerst stoppen (niet in de lijst).
    planning: sleutels (order, plaats).
    """
    per_bewerking = {}
    for r in sorted(starts, key=lambda r: str(r.get("gestart_op") or "")):
        if r.get("buiten_status") is not True:
            per_bewerking.setdefault(_sleutel(r.get("productieordernr"), r.get("bewerkingsplaats")), []).append(r)
    gevonden = [
        runs for sleutel, runs in per_bewerking.items()
        if sleutel in planning and sleutel not in gereed_app and not any(_is_leeg(r.get("gestopt_op")) for r in runs)
    ]
    return sorted(gevonden, key=lambda runs: str(runs[-1]["gestopt_op"]), reverse=True)


def lijst_gestopt():
    """gestopte_bewerkingen met de gegevens van de app."""
    planning = status_per_bewerking()
    if planning.empty:
        return []
    open_ = planning[planning["app_status"] != GEREED]
    return gestopte_bewerkingen(
        _gestart(), {_sleutel(o, p) for o, p in zip(open_["productienummer"], open_["plaats"])},
        _gereed_sleutels(_haal_tabel("afkeur_registraties")),
    )


def herplaats(bak, locatie, aantal):
    """Bak naar een andere plek (locatie None = weghalen). False als hij er al niet meer stond."""
    try:
        return bool(st.session_state.supabase.rpc("herplaats_bak", {
            "p_id": bak["id"], "p_locatie": locatie, "p_aantal": int(aantal),
        }).execute().data)
    finally:
        stelling_opslag.nieuwe_versie()


def zet_op_gepland(runs):
    """Alle starts van een bewerking niet meer laten meetellen voor de status. Geeft hoeveel er gewijzigd zijn."""
    return st.session_state.supabase.rpc(
        "zet_bewerking_op_gepland", {"p_ids": [int(r["id"]) for r in runs]}
    ).execute().data or 0
