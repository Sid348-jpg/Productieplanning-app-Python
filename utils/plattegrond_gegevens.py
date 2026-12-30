# Gegevens voor de plattegrond, gedeeld door het Dashboard (paginas/stellingen.py) en de
# TV-weergave (paginas/tv.py). Alleen lezen.
import streamlit as st

from data.bewerkingsplaatsen import juiste_plaats
from data.machines import machine_sleutel
from utils import kaart_stijl as ks
from utils import plek_prio
from utils.opslag import laad_gegevens
from utils.planning_kaarten import LAMP_UITLEG, ROBOT_LAMP_UITLEG, machine_lamp, order_tegel, robot_lamp
from utils.prio import laad_handmatige_prio
from utils.status import GESTOPT, _haal_tabel, _order_netjes, machine_toestand, status_per_bewerking
from utils.stelling_indeling import MACHINES, ROBOTS


def laad():
    """(voorraad, orders, artikelen per nummer, omschrijving per artikelnummer)."""
    voorraad, _ = laad_gegevens("voorraad")
    artikelen = {a["artikelnummer"]: a for a in (voorraad or []) if a.get("artikelnummer")}
    orders, _ = laad_gegevens("orders")
    orders = orders or []
    omschrijvingen = {n: a.get("omschrijving", "") for n, a in artikelen.items()}
    omschrijvingen.update({o["artikelnummer"]: o.get("omschrijving", "") for o in orders if o.get("artikelnummer")})
    return voorraad, orders, artikelen, omschrijvingen


def merken_van_bakken(inhoud, voorraad):
    """(merken, achterstand) van de bakken op de parkeerplaatsen, zie plek_prio.merken_per_locatie."""
    if not plek_prio.bakken_op_parkeerplaats(inhoud):  # alleen ophalen en rekenen als er zo'n bak staat
        return {}, {}
    try:
        planning = status_per_bewerking()
        if not planning.empty:
            planning["plaats"] = planning["plaats"].map(juiste_plaats)
        return plek_prio.merken_per_locatie(
            inhoud, planning, _haal_tabel("order_starts"), voorraad, laad_handmatige_prio())
    except Exception:
        st.warning("Achterstand en prio van de bakken konden niet worden bepaald.")
        return {}, {}


def toestand_van_machines():
    """Per machine en robot de status, de lamp en de order(s), voor de plattegrond."""
    sleutel_van = {naam: machine_sleutel(code, naam) for naam, (code, _s) in MACHINES.items() if code}
    sleutel_van.update({naam: code for naam, (code, _soort, _bouw) in ROBOTS.items()})  # robots: alleen storing/onderhoud
    ruw = machine_toestand(set(sleutel_van.values()))
    toestand = {}
    for naam, sleutel in sleutel_van.items():
        stand = ruw.get(sleutel) or {"status": "", "orders": []}
        toestand[naam] = {
            "status": stand["status"],
            "lamp": (robot_lamp(stand["status"], ROBOTS[naam][2]) if naam in ROBOTS
                     else machine_lamp([stand["status"]])),
            "regels": stand["orders"],
            "orders": [(_order_netjes(r.get("productieordernr")), str(r.get("artikelnummer") or ""))
                       for r in stand["orders"]],
        }
    return toestand


def order_kaartjes(naam, toestand, omschrijvingen):
    """Het kaartje van de order op de machine, zoals in de Productieplanning."""
    stand = toestand.get(naam)
    if not stand:
        return
    if naam in ROBOTS:
        st.caption(ROBOT_LAMP_UITLEG[stand["lamp"]].capitalize())
        return
    st.caption(LAMP_UITLEG[stand["lamp"]].capitalize())
    if not stand["regels"]:
        return
    tegels = ""
    for r in stand["regels"]:
        artikel = str(r.get("artikelnummer") or "")
        tegels += order_tegel({
            "artikel": artikel,
            "productienr": _order_netjes(r.get("productieordernr")),
            "omschrijving": omschrijvingen.get(artikel, ""),
            "status": stand["status"],
            "status_tekst": "Gestopt" if stand["status"] == GESTOPT else "",
        }, [], "")
    st.html(ks.TEGEL_CSS + tegels)
