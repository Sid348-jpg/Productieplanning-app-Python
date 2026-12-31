"""
Vensters op het Dashboard om de digitale situatie te herstellen:
- "Nog te verplaatsen": bakken op de parkeerplaats van een bewerking die al gereed is (vinkje "Mag bakken herplaatsen");
- "Status herstellen": een per ongeluk gestarte bewerking terug op Gepland (vinkje "Mag status herstellen").
De database controleert de vinkjes ook (sql/2026-12-bakken-en-status-herstellen.sql).
"""
import streamlit as st

from components.boekingen_beheer import _naar_ams, _tekst
from components.order_actie import machine_label
from utils import auto_parkeren as ap
from utils import bakken_controle as bc
from utils.hervatten import run_machine
from utils.status import _order_netjes, _plaats_netjes, wis_status_cache
from utils.stelling_indeling import bakken_van_groep
from utils.stelling_opslag import data_versie, _dragers

WEGHALEN = ""
DOELEN = ("HALF", "P200", "WAS001", "GEREED", "UBH", "UBV")
SQL = "sql/2026-12-bakken-en-status-herstellen.sql"


def _fout_tekst(fout):
    tekst = getattr(fout, "message", None) or str(fout)
    if "PGRST202" in str(fout) or "Could not find the function" in str(fout):
        return f"Voer eerst {SQL} uit in Supabase."
    return f"Opslaan mislukt: {tekst}"


def _bakken(aantal):
    return f"{aantal} {'bak' if aantal == 1 else 'bakken'}"


def _uitleg(regel):
    wie = "gereedgemeld in de app" if regel["bron"] == "app" else "klaar volgens Bemet"
    wat = f"{regel['plaats']} is {wie}" if regel["plaats"] else "De hele order is uit de planning (klaar volgens Bemet)"
    if regel["volgende"]:
        return f"{wat}. Volgende bewerking: {regel['volgende'][0]}."
    if regel["volgende"] == []:
        return f"{wat}. Er volgt geen bewerking meer."
    return f"{wat}. De app weet niet zeker waar de bak nu hoort: kies zelf."


def verplaatsen_venster():
    regels = bc.lijst_te_verplaatsen()
    if not regels:
        st.success("Alle bakken op de parkeerplaatsen staan goed.")
        return
    st.caption("De bewerking van deze parkeerplaats is al gereed. Kijk waar de bak echt staat en bevestig dat hier.")
    per_id = {int(r["bak"]["id"]): r for r in regels}
    bak_id = st.radio(
        "Welke bak?", list(per_id), index=None, key="hb_bak",
        format_func=lambda i: f"{per_id[i]['order']} · {per_id[i]['bak']['locatie']} · {_bakken(per_id[i]['bak']['aantal'])}",
    )
    if bak_id is None:
        return
    regel = per_id[bak_id]
    bak = regel["bak"]
    st.caption(f"Artikel {bak.get('artikelnummer') or '-'}. {_uitleg(regel)}")
    keuzes = [g for g in DOELEN if g != regel["groep"]] + [WEGHALEN]
    advies = regel["doel"]
    groep = st.selectbox(
        "Waar naartoe?", keuzes, index=keuzes.index(advies) if advies in keuzes else None, key=f"hb_groep_{bak_id}",
        placeholder="Kies",
        format_func=lambda g: ("Weghalen (staat niet meer op een parkeerplaats)" if g == WEGHALEN else ap.doel_naam(g))
        + (" (advies)" if g == advies else ""),
    )
    plek, aantal = None, bak["aantal"]
    if groep:
        bezet = [d["locatie"] for d in _dragers(data_versie())]
        plekken = bakken_van_groep(groep)
        if all(p in bezet for p in plekken):
            st.warning(f"Alle plaatsen van {ap.doel_naam(groep)} zijn bezet. Voorgesteld: de plaats waar het minst staat.")
        plek = st.selectbox(
            "Plaats", plekken, index=plekken.index(ap.kies_plek(groep, bezet)), key=f"hb_plek_{bak_id}_{groep}",
            format_func=lambda p: f"{p} ({'bezet' if p in bezet else 'leeg'})",
        )
        aantal = st.number_input("Aantal bakken", min_value=1, max_value=99, step=1, value=int(bak["aantal"]),
                                 key=f"hb_aantal_{bak_id}")
    if not st.button("Bevestigen", type="primary", width="stretch", key="hb_opslaan", disabled=groep is None):
        return
    try:
        gelukt = bc.herplaats(bak, plek, aantal)
    except Exception as fout:
        st.error(_fout_tekst(fout))
        return
    tekst = f"Order {regel['order']}: "
    if not gelukt:
        tekst += "de bak stond hier al niet meer; er is niets gewijzigd."
    elif plek:
        tekst += f"{_bakken(int(aantal))} van {bak['locatie']} naar {plek}."
        tekst += ap.meld_plaatsing(plek, bak.get("artikelnummer") or "", bak["po_nummer"], aantal,
                                   st.session_state.get("gebruiker", ""))
    else:
        tekst += f"weggehaald van {bak['locatie']}."
    st.session_state["vsp_melding"] = tekst
    st.rerun()  # het venster blijft open voor de volgende bak


def status_venster():
    bewerkingen = bc.lijst_gestopt()
    if not bewerkingen:
        st.success("Er zijn geen gestopte bewerkingen.")
        return
    st.caption(
        "Alleen voor bewerkingen die per ongeluk gestart zijn. Is er echt aan gewerkt, laat de bewerking dan op Gestopt staan."
    )
    per_id = {int(runs[-1]["id"]): runs for runs in bewerkingen}

    def label(i):
        run = per_id[i][-1]
        return f"{_order_netjes(run.get('productieordernr'))} · {machine_label(run_machine(run))}"

    gekozen = st.radio("Welke bewerking?", list(per_id), index=None, format_func=label, key="hs_run")
    if gekozen is None:
        return
    runs = per_id[gekozen]
    st.caption(f"Artikel {runs[-1].get('artikelnummer') or '-'}")
    for r in runs:
        st.write(f"{_tekst(_naar_ams(r.get('gestart_op')))} tot {_tekst(_naar_ams(r.get('gestopt_op')))} · "
                 f"operator {r.get('operator') or '-'}")
    if any((r.get("aantal_gemaakt") or 0) > 0 for r in runs):  # NaN > 0 is False
        st.warning("Er zijn al producten gemaakt bij deze bewerking. Weet je zeker dat hij per ongeluk gestart is?")
    zeker = st.checkbox("Ja, deze bewerking is per ongeluk gestart", key=f"hs_zeker_{gekozen}")
    if not st.button("Terug naar Gepland", type="primary", width="stretch", key="hs_opslaan", disabled=not zeker):
        return
    try:
        aantal = bc.zet_op_gepland(runs)
    except Exception as fout:
        st.error(_fout_tekst(fout))
        return
    finally:
        wis_status_cache()
    if not aantal:
        st.error("Er is niets gewijzigd; waarschijnlijk was de status al hersteld.")
        return
    tekst = f"Order {_order_netjes(runs[-1].get('productieordernr'))} staat bij {machine_label(run_machine(runs[-1]))} weer op Gepland."
    if _plaats_netjes(runs[-1].get("bewerkingsplaats")) in ap.DOEL_VAN:
        tekst += " Bij het starten is de bak van de parkeerplaats gehaald; zet hem zo nodig weer neer."
    st.session_state["vsp_melding"] = tekst
    st.rerun()
