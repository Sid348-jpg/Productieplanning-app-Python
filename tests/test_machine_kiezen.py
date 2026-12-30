# Tests: bij DR0042 (Sprint 65-2/3) en DR0043 (Star SR38) kiest de operator
# de losse machine, zodat op beide machines tegelijk een order kan lopen.
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from components.order_actie import (
    MACHINE_CODES,
    MACHINE_INFO,
    MACHINE_KEUZES,
    machine_label,
    standaard_machine,
)
from data.bewerkingsplaatsen import groep_van
from data.machines import plaats_van_machine
from tests.nep_supabase import NepSupabase


def test_keuzelijst_heeft_losse_machines_in_plaats_van_de_plaats():
    for naam in ["Sprint 65-2", "Sprint 65-3", "Star SR38-1", "Star SR38-2"]:
        assert naam in MACHINE_KEUZES
    assert "DR0042" not in MACHINE_KEUZES and "DR0043" not in MACHINE_KEUZES
    assert "DR004" in MACHINE_KEUZES and "FR003" in MACHINE_KEUZES


def test_bewerkingsplaatsen_lijst_blijft_hetzelfde():
    # Storingen en filters werken nog met de bewerkingsplaatsen zelf
    assert "DR0042" in MACHINE_CODES and "Sprint 65-2" not in MACHINE_CODES


def test_label_en_gegevens_van_een_losse_machine():
    assert machine_label("Sprint 65-2") == "DR0042 - Sprint 65-2"
    assert machine_label("DR004") == "DR004 - Sprint 65-1"
    assert MACHINE_INFO["Star SR38-1"]["plaats"] == "DR0043"
    assert MACHINE_INFO["Star SR38-1"]["groep"] == "A"


def test_standaard_machine_bij_starten():
    assert standaard_machine("DR004") == "DR004"
    assert standaard_machine("DR0042") is None  # operator moet zelf kiezen
    assert standaard_machine("DR0043") is None


def test_losse_machine_hoort_bij_zijn_bewerkingsplaats():
    assert plaats_van_machine("Sprint 65-3") == "DR0042"
    assert plaats_van_machine("Star SR38-2") == "DR0043"
    assert plaats_van_machine("FR003") == "FR003"
    assert groep_van("Sprint 65-2") == "A"


def _venster(plaats):
    import streamlit as st

    from components.order_actie import bereid_voor, order_actie

    if "klaar" not in st.session_state:  # alleen bij het openen, zoals in de app
        st.session_state.klaar = True
        bereid_voor()
    order_actie("200", "ART200", plaats)


def _start_order(db, order, plaats, machine):
    from components.order_actie import _namen_uit_tabel

    _namen_uit_tabel.clear()  # operatornamen uit deze nep-database halen
    at = AppTest.from_function(_venster, args=(plaats,), default_timeout=30)
    at.session_state["supabase"] = db
    at.run()
    at.selectbox(key="oa_operator").set_value("Piet")
    at.selectbox(key=f"oa_machine_200_{plaats}").set_value(machine)
    at.run()
    at.button[-1].click()  # Start order
    at.run()
    assert not at.exception
    return at


def test_twee_orders_tegelijk_op_dr0042_op_verschillende_machines():
    lopend = {"id": 1, "productieordernr": "100", "bewerkingsplaats": "DR0042",
              "machine": "Sprint 65-2", "gestart_op": "2026-12-01T07:00:00+00:00",
              "operator": "Piet", "gestopt_op": None}
    db = NepSupabase({"order_starts": [lopend], "afkeur_registraties": []})
    _start_order(db, "200", "DR0042", "Sprint 65-3")
    nieuw = db.tabellen["order_starts"][-1]
    assert nieuw["machine"] == "Sprint 65-3"
    assert nieuw["bewerkingsplaats"] == "DR0042"
    assert nieuw["machinegroep"] == "Draaien"
    assert len(db.tabellen["order_starts"]) == 2


def test_zelfde_losse_machine_blijft_bezet():
    lopend = {"id": 1, "productieordernr": "100", "bewerkingsplaats": "DR0042",
              "machine": "Sprint 65-2", "gestart_op": "2026-12-01T07:00:00+00:00",
              "operator": "Piet", "gestopt_op": None}
    db = NepSupabase({"order_starts": [lopend], "afkeur_registraties": []})
    at = _start_order(db, "200", "DR0042", "Sprint 65-2")
    assert len(db.tabellen["order_starts"]) == 1
    assert any("loopt al een order" in e.value for e in at.error)


@pytest.mark.parametrize("machine", ["WAS001", "WAS002"])
def test_meerdere_orders_tegelijk_op_een_wasmachine(machine):
    lopend = {"id": 1, "productieordernr": "100", "bewerkingsplaats": machine,
              "machine": machine, "gestart_op": "2026-12-01T07:00:00+00:00",
              "operator": "Piet", "gestopt_op": None}
    db = NepSupabase({"order_starts": [lopend], "afkeur_registraties": []})
    at = _start_order(db, "200", machine, machine)
    assert not at.error
    assert [(r["productieordernr"], r.get("gestopt_op")) for r in db.tabellen["order_starts"]] == [
        ("100", None), ("200", None)]
