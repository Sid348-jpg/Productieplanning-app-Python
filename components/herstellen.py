"""
Vensters op het Dashboard om de digitale situatie te herstellen:
- "Nog te verplaatsen": bakken op de parkeerplaats van een bewerking die al gereed is, en orders waarvan de bak
  vergeten is neer te zetten (vinkje "Mag bakken herplaatsen");
- "Status herstellen": een per ongeluk gestarte bewerking terug op Gepland (vinkje "Mag status herstellen").
De database controleert de vinkjes ook (sql/2026-12-bakken-en-status-herstellen.sql en
sql/2026-12-bak-neerzetten-vergeten.sql).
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
SQL_VERGETEN = "sql/2026-12-bak-neerzetten-vergeten.sql"


def _fout_tekst(fout, sql=SQL):
    tekst = getattr(fout, "message", None) or str(fout)
    if "PGRST202" in str(fout) or "Could not find the function" in str(fout):
        return f"Voer eerst {sql} uit in Supabase."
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


def _label(regel):
    bak = regel["bak"]
    return f"{regel['order']} · " + (f"{bak['locatie']} · {_bakken(bak['aantal'])}" if bak else "geen bak gevonden")


def verplaatsen_venster():
    regels = bc.lijst_te_verplaatsen()
    if not regels:
        st.success("Alle bakken op de parkeerplaatsen staan goed.")
        return
    st.caption("Hier is een bewerking gereed, maar de bak is in de app niet verplaatst of niet neergezet. "
               "Kijk waar de bak echt staat en bevestig dat hier.")
    per_id = {int(r["bak"]["id"]) if r["bak"] else r["order"]: r for r in regels}
    gekozen = st.radio("Welke bak?", list(per_id), index=None, key="hb_bak", format_func=lambda i: _label(per_id[i]))
    if gekozen is None:
        return
    regel = per_id[gekozen]
    bak = regel["bak"]
    artikel = (bak or {}).get("artikelnummer") or regel.get("artikel") or ""
    st.caption(f"Artikel {artikel or '-'}. {_uitleg(regel)}")
    weghalen = ("Weghalen (staat niet meer op een parkeerplaats)" if bak
                else "Niet neerzetten (is al weg of niet nodig)")
    keuzes = [g for g in DOELEN if g != regel["groep"]] + [WEGHALEN]
    advies = regel["doel"]
    groep = st.selectbox(
        "Waar naartoe?", keuzes, index=keuzes.index(advies) if advies in keuzes else None, key=f"hb_groep_{gekozen}",
        placeholder="Kies",
        format_func=lambda g: (weghalen if g == WEGHALEN else ap.doel_naam(g)) + (" (advies)" if g == advies else ""),
    )
    plek, aantal = None, bak["aantal"] if bak else 1
    if groep:
        bezet = [d["locatie"] for d in _dragers(data_versie())]
        plekken = bakken_van_groep(groep)
        if all(p in bezet for p in plekken):
            st.warning(f"Alle plaatsen van {ap.doel_naam(groep)} zijn bezet. Voorgesteld: de plaats waar het minst staat.")
        plek = st.selectbox(
            "Plaats", plekken, index=plekken.index(ap.kies_plek(groep, bezet)), key=f"hb_plek_{gekozen}_{groep}",
            format_func=lambda p: f"{p} ({'bezet' if p in bezet else 'leeg'})",
        )
        aantal = st.number_input("Aantal bakken", min_value=1, max_value=99, step=1, value=int(aantal),
                                 key=f"hb_aantal_{gekozen}")
    if not st.button("Bevestigen", type="primary", width="stretch", key="hb_opslaan", disabled=groep is None):
        return
    try:
        if bak:
            gelukt = bc.herplaats(bak, plek, aantal)
        else:  # niet neerzetten: bewaard bij de parkeerplaats van het advies, zodat de order niet terugkomt
            gelukt = bc.zet_neer(regel, plek or bakken_van_groep(advies)[0], aantal, al_weg=plek is None)
    except Exception as fout:
        st.error(_fout_tekst(fout, SQL if bak else SQL_VERGETEN))
        return
    tekst = f"Order {regel['order']}: "
    if not gelukt:
        tekst += ("de bak stond hier al niet meer" if bak else "er staat intussen al een bak") + "; er is niets gewijzigd."
    elif plek:
        tekst += f"{_bakken(int(aantal))} " + (f"van {bak['locatie']} naar {plek}." if bak else f"neergezet op {plek}.")
        tekst += ap.meld_plaatsing(plek, artikel, bak["po_nummer"] if bak else regel["nummer"], aantal,
                                   st.session_state.get("gebruiker", ""))
    else:
        tekst += f"weggehaald van {bak['locatie']}." if bak else "er wordt geen bak neergezet."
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
