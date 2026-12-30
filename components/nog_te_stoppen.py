"""
Lijstje "Nog te stoppen" (alleen de beheerder, op het Dashboard): orders die al uit de planning
zijn, maar in de app nooit gestopt. Via de planning kan dat niet meer; hier vult de beheerder de
echte stoptijd in, zodat de machinetijd klopt.
"""
import datetime as dt

import streamlit as st

from components.boekingen_beheer import GEEN_WIJZIGING, _naar_ams, _tekst
from components.order_actie import machine_label
from utils.hervatten import run_machine
from utils.status import AMS, _order_netjes, open_runs_uit_planning, wis_status_cache


def _label(run):
    return (
        f"{_order_netjes(run.get('productieordernr'))} · {machine_label(run_machine(run))} · "
        f"gestart {_tekst(_naar_ams(run.get('gestart_op')))}"
    )


def controleer_stoptijd(start, datum, tijd, nu):
    """(stoptijd, foutmelding) bij de ingevulde datum en tijd."""
    if datum is None or tijd is None:
        return None, "Vul de datum en de tijd in waarop de order gestopt is."
    stop = dt.datetime.combine(datum, tijd, tzinfo=AMS)
    if start is not None and stop <= start:
        return None, "De stoptijd moet na de starttijd liggen."
    if stop > nu:
        return None, "De stoptijd mag niet in de toekomst liggen."
    return stop, None


def te_stoppen_venster():
    runs = open_runs_uit_planning()
    if not runs:
        st.success("Er zijn geen orders meer die nog gestopt moeten worden.")
        return
    st.caption(
        "Deze orders zijn uit de planning, maar in de app nooit gestopt. "
        "Vul in wanneer de order echt klaar was op de machine."
    )
    per_id = {int(r["id"]): r for r in runs}
    run_id = st.radio(
        "Welke order?", list(per_id), index=None, format_func=lambda i: _label(per_id[i]), key="ts_run"
    )
    if run_id is None:
        return
    run = per_id[run_id]
    st.caption(f"Artikel {run.get('artikelnummer') or '-'} · operator {run.get('operator') or '-'}")
    datum_kolom, tijd_kolom = st.columns(2)
    datum = datum_kolom.date_input("Datum gestopt", value=None, format="DD-MM-YYYY", key=f"ts_datum_{run_id}")
    tijd = tijd_kolom.time_input("Tijd gestopt", value=None, step=300, key=f"ts_tijd_{run_id}")
    if not st.button("Stoptijd opslaan", type="primary", width="stretch", key="ts_opslaan"):
        return

    stop, fout = controleer_stoptijd(_naar_ams(run.get("gestart_op")), datum, tijd, dt.datetime.now(AMS))
    if fout:
        st.error(fout)
        return
    try:
        antwoord = (
            st.session_state.supabase.table("order_starts")
            .update({"gestopt_op": stop.astimezone(dt.timezone.utc).isoformat()})
            .eq("id", run_id)
            .is_("gestopt_op", "null")  # intussen al gestopt: niet overschrijven
            .execute()
        )
    except Exception as fout_db:
        st.error(f"Opslaan mislukt: {fout_db}")
        return
    if not antwoord.data:
        st.error(GEEN_WIJZIGING)
        return
    wis_status_cache()
    st.session_state["vsp_melding"] = f"Order {_order_netjes(run.get('productieordernr'))} is gestopt op {_tekst(stop)}."
    st.rerun()  # het venster blijft open voor de volgende order
