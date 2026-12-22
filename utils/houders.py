"""
Gereedschapsbeheer: samengestelde houders en hun plek (machine of Kardex).
Tabellen en rechten: sql/2026-12-gereedschapsbeheer.sql.
"""
import streamlit as st

from utils.opslag import ONTHOUDEN, data_versie, nieuwe_versie

TABEL = "gereedschap_houders"
KARDEX = "Kardex"
OPNAMES = ["SK40", "BT40", "HSK63"]
SPANSYSTEMEN = ["ER-spantang", "Krimp", "Hydraulisch", "Weldon", "Opsteekdoorn"]


def _sb():
    return st.session_state.supabase


def plek_tekst(houder):
    """Waar de houder ligt, als leesbare tekst."""
    if houder.get("machine"):
        return f"{houder['machine']}, magazijn {houder.get('magazijnnummer')}"
    return f"{KARDEX} la {houder.get('kardex_la')}, plek {houder.get('kardex_plek')}"


def plek_velden(waar, magazijnnummer=None, la=None, plek=None):
    """De vier plek-kolommen voor een machine of de Kardex; None als niet alles is ingevuld."""
    if waar == KARDEX:
        if not la or not plek:
            return None
        return {"machine": None, "magazijnnummer": None, "kardex_la": int(la), "kardex_plek": int(plek)}
    if not waar or not magazijnnummer:
        return None
    return {"machine": waar, "magazijnnummer": int(magazijnnummer), "kardex_la": None, "kardex_plek": None}


def bezet_door(houders, velden, eigen_id=None):
    """De houder die al op deze plek ligt (of None)."""
    for h in houders:
        if eigen_id is not None and h.get("id") == eigen_id:
            continue
        if all(h.get(k) == v for k, v in velden.items()):
            return h
    return None


def nummer_bestaat(houders, nummer, eigen_id=None):
    gezocht = str(nummer or "").strip().lower()
    return any(str(h.get("nummer") or "").strip().lower() == gezocht and h.get("id") != eigen_id
               for h in houders)


def _volgorde(houder):
    """Natuurlijke volgorde: H-2 komt vóór H-10."""
    import re
    return [int(d) if d.isdigit() else d for d in re.split(r"(\d+)", str(houder.get("nummer") or "").lower())]


def zoek(houders, tekst="", soort=None, diameter=None, min_uitsteek=None, waar=None):
    """Houders die aan alle ingevulde zoekvelden voldoen. tekst zoekt in nummer, code en omschrijving."""
    tekst = str(tekst or "").strip().lower()
    uit = []
    for h in houders:
        if tekst and not any(tekst in str(h.get(k) or "").lower()
                             for k in ("nummer", "toolcode", "omschrijving")):
            continue
        if soort and h.get("soort") != soort:
            continue
        if diameter and (h.get("diameter") is None or abs(float(h["diameter"]) - diameter) > 0.001):
            continue
        if min_uitsteek and float(h.get("uitsteeklengte") or 0) < min_uitsteek:
            continue
        if waar and (h.get("machine") or KARDEX) != waar:
            continue
        uit.append(h)
    return sorted(uit, key=_volgorde)


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _laad(_versie):
    lijst, begin = [], 0
    while True:
        deel = (_sb().table(TABEL).select("*").order("nummer")
                .range(begin, begin + 999).execute().data or [])
        lijst += deel
        if len(deel) < 1000:
            return lijst
        begin += 1000


def laad_houders():
    return _laad(data_versie())


def voeg_toe(houder):
    _sb().table(TABEL).insert(houder).execute()
    nieuwe_versie()


def wijzig(houder_id, velden):
    _sb().table(TABEL).update(velden).eq("id", houder_id).execute()
    nieuwe_versie()


def verwijder(houder_id):
    _sb().table(TABEL).delete().eq("id", houder_id).execute()
    nieuwe_versie()


def verplaats(houder_id, velden):
    _sb().rpc("gereedschap_houder_verplaats", {
        "p_id": houder_id, "p_machine": velden["machine"],
        "p_magazijnnummer": velden["magazijnnummer"],
        "p_la": velden["kardex_la"], "p_plek": velden["kardex_plek"],
    }).execute()
    nieuwe_versie()


def geschiedenis(houder_id):
    """De laatste verplaatsingen van één houder, nieuwste eerst."""
    return (_sb().table("gereedschap_verplaatsingen").select("op,van,naar,door")
            .eq("houder_id", houder_id).order("op", desc=True).limit(10).execute().data or [])
