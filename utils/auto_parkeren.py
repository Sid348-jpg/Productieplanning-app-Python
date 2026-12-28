"""
Na het gereedmelden van een bewerking: de bakken van de order automatisch op de parkeerplaats van de
volgende bewerking zetten (plattegrond). Handmatig plaatsen blijft gewoon mogelijk.

Volgende bewerking = het eerstvolgende stapnummer van de order in de weekbezetting (33285700/010, /020, ...).
Hebben de regels hetzelfde nummer, dan telt de theoretische startdatum. Naar welke parkeerplaats: zie DOEL_VAN.
Het plaatsen doet de database (functie zet_bak_na_gereed, sql/2026-12-bak-na-gereedmelden.sql), zodat ook
een operator zonder het vinkje "Mag materiaal plaatsen" dit kan.
"""
import re

import streamlit as st

from data.bewerkingsplaatsen import groep_van
from utils import plek_orders, vertand_melding
from utils.opslag import nieuwe_versie
from utils.status import GEREED, _haal_tabel, _order_netjes, _plaats_netjes, _sleutel, status_per_bewerking
from utils.stelling_indeling import BAK_GROEPEN, bakken_van_groep

# Volgende bewerkingsplaats -> groep parkeerplekken; andere bewerkingen hebben geen parkeerplaats
DOEL_VAN = {"VT002": "P200", "VT003": "HALF", "VT004": "HALF", "WAS001": "WAS001", "WAS002": "WAS001"}
FREZEN = "C"  # gietwerk van de frezen gaat op pallets naar de wasplaats, niet in bakken: blijft handmatig


def _stap(nummer):
    """'33285700/010' -> 10; zonder stapnummer 0."""
    m = re.search(r"/\s*(\d+)\s*$", str(nummer or ""))
    return int(m.group(1)) if m else 0


def volgende_stap(bewerkingen, nummer, plaats, gestart=()):
    """
    De volgende bewerking (productienummer, plaats) van de order na 'plaats', of None als die er niet is,
    al gestart is of niet zeker is. bewerkingen: (productienummer, plaats, startTheoretisch, gereed).
    gestart: sleutels (order, plaats) die al eens gestart zijn.
    """
    order, plaats = _sleutel(nummer, plaats)
    laatst = plek_orders.dt.date.max
    eigen, rest = [], []
    for nr, plek, start, gereed in bewerkingen:
        if _order_netjes(nr) != order:
            continue
        datum = plek_orders._datum(start)
        if _plaats_netjes(plek) == plaats:
            eigen.append((str(nr).strip() != str(nummer).strip(), _stap(nr), datum or laatst))
        elif not gereed:
            rest.append(((_stap(nr), datum or laatst), str(nr).strip(), _plaats_netjes(plek)))
    if not eigen:
        return None
    hier = min(eigen)[1:]  # liefst de regel met precies dit nummer
    later = [r for r in rest if r[0] > hier and (r[0][0] > hier[0] or r[0][1] != laatst)]
    if not later:
        return None
    eerst = min(r[0] for r in later)
    keuze = {(nr, plek) for volgorde, nr, plek in later if volgorde == eerst}
    if len({plek for _, plek in keuze}) != 1:
        return None  # twee bewerkingen tegelijk aan de beurt: niet gokken
    nr, plek = min(keuze)
    return None if (order, plek) in gestart else (nr, plek)


def bepaal_doel(bewerkingen, nummer, plaats, gestart=()):
    """(groep parkeerplekken, productienummer van de volgende bewerking) of None."""
    stap = volgende_stap(bewerkingen, nummer, plaats, gestart)
    groep = DOEL_VAN.get(stap[1]) if stap else None
    if not groep or (groep == "WAS001" and groep_van(plaats) == FREZEN):
        return None
    return groep, stap[0]


def doel_na(nummer, plaats):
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
        return bepaal_doel(
            zip(planning["productienummer"], planning["plaats"], datums, planning["app_status"] == GEREED),
            nummer, plaats, gestart,
        )
    except Exception:
        return None


def doel_naam(groep):
    return BAK_GROEPEN[groep][0]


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
        return " De order stond al op een parkeerplaats; er is geen bak bijgezet."
    tekst = f" {int(aantal)} {'bak' if int(aantal) == 1 else 'bakken'} op {code} ({doel_naam(groep)})."
    if vertand_melding.is_vertand_plek(code):  # zelfde melding als bij handmatig plaatsen
        try:
            vertand_melding.stuur_melding(st.secrets, code, artikel, nummer, aantal, door)
        except Exception:
            tekst += " De melding naar de vertanders is niet gelukt; laat het ze zelf weten."
    return tekst
