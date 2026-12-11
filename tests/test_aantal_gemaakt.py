# Aantal gemaakt invullen bij het stoppen van een order (components/order_actie.py).
from streamlit.testing.v1 import AppTest

from components.order_actie import stop_gegevens
from tests.nep_supabase import NepSupabase
from utils.status import _haal_tabel_uit_supabase

LOPEND = {"id": 7, "productieordernr": "200", "bewerkingsplaats": "FR001", "machine": "FR001",
          "gestart_op": "2026-12-01T07:00:00+00:00", "operator": "Piet", "gestopt_op": None}


def test_aantal_wordt_meegestuurd():
    gegevens = stop_gegevens("nu", False, None, 25)
    assert gegevens["aantal_gemaakt"] == 25
    assert gegevens["onbemand_uren"] is None


def test_leeg_aantal_wordt_niet_meegestuurd():
    assert "aantal_gemaakt" not in stop_gegevens("nu", True, 6.5, None)


def _venster():
    import streamlit as st

    from components.order_actie import bereid_voor, order_actie

    if "klaar" not in st.session_state:
        st.session_state.klaar = True
        bereid_voor()
    order_actie("200", "ART200", "FR001")


def test_stoppen_met_aantal_slaat_aantal_op():
    _haal_tabel_uit_supabase.clear()
    nep = NepSupabase({"order_starts": [dict(LOPEND)], "afkeur_registraties": []})
    at = AppTest.from_function(_venster, default_timeout=30)
    at.session_state["supabase"] = nep
    at.session_state["mag_stoppen"] = True
    at.run()
    at.button(key="knop_stop_7").click().run()
    at.number_input(key="oa_aantal_7").set_value(40).run()
    at.button(key="nee_7").click().run()
    assert not at.exception, at.exception
    rij = nep.tabellen["order_starts"][0]
    assert rij["aantal_gemaakt"] == 40
    assert rij["gestopt_op"] is not None
