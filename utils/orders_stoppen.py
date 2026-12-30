"""
Lopende orders automatisch stoppen bij een storing of onderhoud.

Gebruikt door Storingen & onderhoud (paginas/storingen.py) en door
Wekelijks onderhoud (paginas/onderhoud.py, bij rood).
"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from data.machines import machines_van
from utils.hervatten import run_machine
from utils.status import wis_status_cache

TZ = ZoneInfo("Europe/Amsterdam")


def _nu():
    return datetime.now(TZ)


def _naar_tijd(tekst):
    if not tekst:
        return None
    return pd.to_datetime(tekst, utc=True).tz_convert(TZ)


def _doel_machines(plaats, machine):
    """Welke waarden in de kolom 'machine' van order_starts horen bij deze storing.
    Eén gekozen machine (bijv. Sprint 65-2): alleen die machine.
    'Beide' of een gewone bewerkingsplaats: de hele plaats."""
    if machine and machine != "Beide" and machine != plaats:
        return {machine}
    return {plaats, *machines_van(plaats)}


def _zet_gestopt(supabase, run_id, stoptijd, storing_id, aantal=None):
    """Eén run stoppen en onthouden door welke storing (kolom gestopt_door_storing).
    Bestaat die kolom (nog) niet in Supabase, dan alleen stoppen.
    aantal: stuks gemaakt in deze run (None = niet ingevuld)."""
    velden = {"gestopt_op": stoptijd.astimezone(timezone.utc).isoformat()}
    if aantal is not None:
        velden["aantal_gemaakt"] = int(aantal)
    if storing_id is not None:
        velden["gestopt_door_storing"] = str(storing_id)
    try:
        return (
            supabase.table("order_starts")
            .update(velden)
            .eq("id", run_id)
            .is_("gestopt_op", "null")
            .execute()
        )
    except Exception as fout:
        if "gestopt_door_storing" not in str(fout):
            raise
        st.session_state.waarschuwing_storingen = (
            "De kolom gestopt_door_storing ontbreekt in order_starts. "
            "Orders zijn wel gestopt, maar de app kan later niet vragen of ze hervat moeten worden."
        )
        velden.pop("gestopt_door_storing")
        return (
            supabase.table("order_starts")
            .update(velden)
            .eq("id", run_id)
            .is_("gestopt_op", "null")
            .execute()
        )


def te_stoppen_runs(supabase, plaats, machine, start, eind=None):
    """De runs die nu lopen op de machine van een storing en dus gestopt moeten worden.
    Matchen op de kolom 'machine' in order_starts (leeg -> bewerkingsplaats)."""
    if start > _nu():
        return []  # storing is nog niet begonnen

    doelen = _doel_machines(plaats, machine)
    runs = (
        supabase.table("order_starts")
        .select("id, productieordernr, bewerkingsplaats, machine, gestart_op")
        .is_("gestopt_op", "null")
        .execute()
        .data
        or []
    )
    uitkomst = []
    for run in runs:
        run_start = _naar_tijd(run.get("gestart_op"))
        if run_machine(run) not in doelen or run_start is None:
            continue
        if eind is not None and run_start >= eind:
            continue  # gestart nadat de machine weer draaide
        uitkomst.append(run)
    return uitkomst


def _stop_lopende_orders(supabase, plaats, machine, start, eind=None, storing_id=None, aantallen=None):
    """
    Stopt de orders die nu lopen op de machine van een storing.
    Stoptijd = starttijd van de storing, maar niet vóór de starttijd van de order.
    aantallen: {run-id: stuks gemaakt}, zie components/storing_aantallen.py.
    De id van de storing wordt bij de run bewaard, zodat de app na Opgelost
    of Verwijderen kan vragen of de order hervat moet worden.
    Geeft (gestopte orders, foutmeldingen) terug.
    """
    gestopt = []
    fouten = []
    for run in te_stoppen_runs(supabase, plaats, machine, start, eind):
        run_start = _naar_tijd(run.get("gestart_op"))
        stoptijd = max(start, run_start)
        try:
            resultaat = _zet_gestopt(
                supabase, run["id"], stoptijd, storing_id, (aantallen or {}).get(run["id"])
            )
            if resultaat.data:
                gestopt.append(str(run.get("productieordernr", "")).strip())
        except Exception as fout:
            fouten.append(f"Order {run.get('productieordernr')}: {fout}")

    if gestopt:
        wis_status_cache()
    return gestopt, fouten
