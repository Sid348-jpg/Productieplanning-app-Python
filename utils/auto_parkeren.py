"""
Na het gereedmelden van een bewerking: de bakken van de order automatisch op de parkeerplaats van de
volgende bewerking zetten (plattegrond). Handmatig plaatsen blijft gewoon mogelijk.

Volgende bewerking = het eerstvolgende stapnummer van de order in de weekbezetting (33285700/010, /020, ...).
De regels van een order
hebben meestal hetzelfde nummer; dan telt de theoretische startdatum. Is de eigen bewerking al uit de weekbezetting
(klaar in Bemet), dan komt zijn startdatum uit de bewaarde routes (utils/overgeslagen.py). Naar welke parkeerplaats: zie DOEL_VAN.
Het plaatsen doet de database (functie zet_bak_na_gereed, sql/2026-12-bak-na-gereedmelden.sql), zodat ook
een operator zonder het vinkje "Mag materiaal plaatsen" dit kan.
"""
import datetime as dt
import re

import streamlit as st

from data.bewerkingsplaatsen import groep_van
from utils import gereed_melding, plek_orders, vertand_melding
from utils.opslag import laad_gegevens, nieuwe_versie
from utils.overgeslagen import routes_per_order
from utils.pce_route import NIET_IN_APP
from utils.status import GEREED, _haal_tabel, _order_netjes, _plaats_netjes, _sleutel, status_per_bewerking
from utils.stelling_indeling import BAK_GROEPEN, bakken_van_groep, is_gereed_plek
from utils.uitbesteding import al_besteld, ub_soort, uitbesteed_per_order

# Volgende bewerkingsplaats -> groep parkeerplekken; andere bewerkingen hebben geen parkeerplaats.
# Uitbesteden en gereed product: zie bepaal_doel
DOEL_VAN = {"VT002": "P200", "VT003": "HALF", "VT004": "HALF", "WAS001": "WAS001", "WAS002": "WAS001"}
VERTANDEN, WASSEN = "D", "G"  # machinegroepen
FREZEN = "C"  # gietwerk van de frezen gaat op pallets naar de wasplaats, niet in bakken: blijft handmatig


def _stap(nummer):
    """'33285700/010' -> 10; zonder stapnummer 0."""
    m = re.search(r"/\s*(\d+)\s*$", str(nummer or ""))
    return int(m.group(1)) if m else 0


def stappen_na(bewerkingen, nummer, plaats):
    """
    De bewerkingen van de order na 'plaats' die nog niet gereed zijn: [(productienummer, plaats)] op volgorde,
    leeg als er geen meer is, None als de volgorde niet zeker is (dan niet gokken).
    bewerkingen: (productienummer, plaats, startTheoretisch, gereed).
    """
    order, plaats = _sleutel(nummer, plaats)
    eigen, rest = [], []
    for nr, plek, start, gereed in bewerkingen:
        if _order_netjes(nr) != order:
            continue
        plek, datum = _plaats_netjes(plek), plek_orders._datum(start)
        if plek == plaats:
            eigen.append((str(nr).strip() != str(nummer).strip(), _stap(nr), datum or dt.date.max))
        elif not gereed and plek not in NIET_IN_APP:
            rest.append((_stap(nr), datum or dt.date.max, str(nr).strip(), plek))
    if not eigen:
        return None
    _, stap, datum = min(eigen)  # liefst de regel met precies dit nummer
    if any(r[0] == stap and (dt.date.max in (datum, r[1]) or r[1] == datum) for r in rest):
        return None
    later = sorted(r for r in rest if r[:2] > (stap, datum))
    if len({r[3] for r in later if r[:2] == later[0][:2]}) > 1:
        return None  # twee bewerkingen tegelijk aan de beurt
    return [r[2:] for r in later]


def bepaal_doel(bewerkingen, nummer, plaats, gestart=(), artikel="", besteld=False):
    """
    (groep parkeerplekken, productienummer voor op de bak) of None. gestart: sleutels (order, plaats) die al
    eens gestart zijn. besteld: de uitbesteding is al ingekocht (dan staat de order al bij "nu weg").
    Uitbesteden (UB), afgesproken met de gebruiker, volgens het eind van het artikelnummer:
      IH: eerst wassen, dan UB Harderij. CH: na vertanden naar UB Harderij, niet wassen.
      EZ: na de laatste bewerking naar Verzinken, niet wassen.
    Zonder IH/CH/EZ gaat de order na het wassen, als er niets meer volgt, naar Gereed product.
    """
    later = stappen_na(bewerkingen, nummer, plaats)
    if later is None:
        return None
    eigen, ub = groep_van(_plaats_netjes(plaats)), ub_soort(artikel)
    alleen_wassen = all(groep_van(plek) == WASSEN for _, plek in later)  # ook als er niets meer volgt
    naar_ub = (
        "UBH" if (ub == "IH" and eigen == WASSEN and not later) or (ub == "CH" and eigen == VERTANDEN and alleen_wassen)
        else "UBV" if ub == "EZ" and alleen_wassen and eigen != FREZEN else None
    )
    if naar_ub:
        return None if besteld else (naar_ub, str(nummer).strip())
    if not later:
        return ("GEREED", str(nummer).strip()) if eigen == WASSEN and not ub else None
    nr, plek = later[0]
    groep = DOEL_VAN.get(plek)
    if not groep or (_order_netjes(nummer), plek) in gestart or (groep == "WAS001" and eigen == FREZEN):
        return None
    return groep, nr


def met_eigen_stap(bewerkingen, nummer, plaats, routes=None):
    """De bewerkingen, aangevuld met de eigen bewerking uit de bewaarde routes als die niet meer in de planning staat."""
    eigen = _sleutel(nummer, plaats)
    if any(_sleutel(nr, plek) == eigen for nr, plek, *_ in bewerkingen):
        return bewerkingen
    if routes is None:
        routes, _ = laad_gegevens("routes")
    for nr, route in routes_per_order(routes).items():
        for plek, start in route if _order_netjes(nr) == eigen[0] else []:
            if _plaats_netjes(plek) == eigen[1] and start:
                return bewerkingen + [(nr, plek, dt.date.fromisoformat(start).strftime("%d-%m-%Y"), True)]
    return bewerkingen


def doel_na(nummer, plaats, artikel=""):
    """Zoals bepaal_doel, met de gegevens van de app. Mag het gereedmelden nooit tegenhouden: fout = None."""
    try:
        planning = status_per_bewerking()
        if planning.empty:
            return None
        starts = _haal_tabel("order_starts")
        gestart = set()
        if not starts.empty and {"productieordernr", "bewerkingsplaats"} <= set(starts.columns):
            if "buiten_status" in starts.columns:
                starts = starts[starts["buiten_status"] != True]
            gestart = {_sleutel(o, p) for o, p in zip(starts["productieordernr"], starts["bewerkingsplaats"])}
        datums = planning["startTheoretisch"] if "startTheoretisch" in planning else [""] * len(planning)
        bewerkingen = list(zip(planning["productienummer"], planning["plaats"], datums, planning["app_status"] == GEREED))
        return bepaal_doel(
            met_eigen_stap(bewerkingen, nummer, plaats),
            nummer, plaats, gestart, artikel,
            bool(ub_soort(artikel)) and al_besteld(uitbesteed_per_order().get(_order_netjes(nummer))),
        )
    except Exception:
        return None


def doel_naam(groep):
    return BAK_GROEPEN[groep][0].split(" (")[0]


def kies_plek(groep, bezet):
    """Eerste lege plek van de groep; is alles vol, dan de plek waar het minst staat. bezet: locaties (met dubbele)."""
    bezet = list(bezet)
    return min(bakken_van_groep(groep), key=bezet.count)


def veld_aantal(doel):
    """Invulveld op het gereedmeldvenster; None als de order niet automatisch naar een parkeerplaats gaat."""
    if not doel:
        return None
    return st.number_input(
        f"Aantal bakken naar parkeerplaats {doel_naam(doel[0])}", min_value=0, step=1, value=1, key="ap_bakken",
        help="Bij gereedmelden zet de app de bakken daar neer. 0 = niet neerzetten.",
    )


def meld_plaatsing(code, artikel, nummer, aantal, door=""):
    """Pushmelding na het plaatsen op een parkeerplaats (vertanders of controleurs). Geeft een zin als dat mislukt."""
    tekst = ""
    if vertand_melding.is_vertand_plek(code):  # zelfde melding als bij handmatig plaatsen
        try:
            vertand_melding.stuur_melding(st.secrets, code, artikel, nummer, aantal, door)
        except Exception:
            tekst += " De melding naar de vertanders is niet gelukt; laat het ze zelf weten."
    elif is_gereed_plek(code):
        try:
            gereed_melding.stuur_melding(st.secrets, code, artikel, nummer, aantal, door)
        except Exception:
            tekst += " De melding naar de controleurs is niet gelukt; laat het ze zelf weten."
    return tekst


def zet_neer(supabase, doel, artikel, aantal, door=""):
    """Na het gereedmelden de bakken plaatsen. Geeft de zin voor de melding ('' = niets gedaan)."""
    if not doel or not aantal:
        return ""
    groep, nummer = doel
    try:
        rijen = (
            supabase.table("verspaning_dragers").select("locatie").like("locatie", f"{groep}-%")
            .is_("weggehaald_op", "null").execute().data or []
        )
        code = kies_plek(groep, [r["locatie"] for r in rijen])
        geplaatst = supabase.rpc("zet_bak_na_gereed", {
            "p_locatie": code, "p_artikel": str(artikel), "p_po_nummer": nummer, "p_aantal": int(aantal),
        }).execute().data
    except Exception:
        return f" Let op: de bakken zijn niet automatisch neergezet; zet ze zelf op {doel_naam(groep)} (Dashboard)."
    finally:
        nieuwe_versie()
    if not geplaatst:
        return (" De order stond al op een parkeerplaats; er is geen bak bijgezet. Staat hij nog verkeerd, kijk dan "
                "op het Dashboard bij 'Nog te verplaatsen'.")
    tekst = f" {int(aantal)} {'bak' if int(aantal) == 1 else 'bakken'} op {code} ({doel_naam(groep)})."
    return tekst + meld_plaatsing(code, artikel, nummer, aantal, door)
