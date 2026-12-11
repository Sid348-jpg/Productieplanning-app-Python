# Zonder het recht 'mag orders stoppen' geen stopknop in het orderscherm (components/order_actie.py).
from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils.status import _haal_tabel_uit_supabase

LOPEND = {"id": 7, "productieordernr": "200", "bewerkingsplaats": "FR001", "machine": "FR001",
          "gestart_op": "2026-12-01T07:00:00+00:00", "operator": "Piet", "gestopt_op": None}


def _venster(plaats):
    import streamlit as st

    from components.order_actie import bereid_voor, order_actie

    if "klaar" not in st.session_state:
        st.session_state.klaar = True
        bereid_voor()
    order_actie("200", "ART200", plaats)


def _open(mag_stoppen):
    _haal_tabel_uit_supabase.clear()
    at = AppTest.from_function(_venster, args=("FR001",), default_timeout=30)
    at.session_state["supabase"] = NepSupabase({"order_starts": [dict(LOPEND)], "afkeur_registraties": []})
    at.session_state["mag_stoppen"] = mag_stoppen
    at.run()
    assert not at.exception, at.exception
    return at


def test_zonder_recht_geen_stopknop():
    assert not [k for k in _open(False).button if k.key == "knop_stop_7"]


def test_met_recht_wel_stopknop():
    assert [k for k in _open(True).button if k.key == "knop_stop_7"]


def _klik(at, sleutel):
    next(k for k in at.button if k.key == sleutel).click()
    at.run()
    at.run()  # st.rerun doet in deze test niets: nog een keer om het resultaat te zien
    assert not at.exception, at.exception


def test_stoppen_met_nee_vraagt_aantal_en_slaat_het_op(monkeypatch):
    import streamlit

    # AppTest kent geen herladen van alleen het venster (fragment)
    monkeypatch.setattr(streamlit, "rerun", lambda *a, **k: None)
    at = _open(True)
    supabase = at.session_state["supabase"]
    _klik(at, "knop_stop_7")
    _klik(at, "nee_7")
    # Zonder keuze en aantal: niet stoppen
    next(k for k in at.button if k.key == "stop_nee_7").click()
    at.run()
    assert at.error
    assert supabase.tabellen["order_starts"][0]["gestopt_op"] is None
    at.radio(key="oa_soort_7").set_value(at.radio(key="oa_soort_7").options[1])
    at.number_input(key="oa_aantal_7").set_value(0)
    next(k for k in at.button if k.key == "stop_nee_7").click()
    at.run()
    rij = supabase.tabellen["order_starts"][0]
    assert rij["gestopt_op"] is not None
    assert rij["aantal_gemaakt"] == 0
