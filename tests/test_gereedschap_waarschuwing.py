# ‼️ Bij "Order gereed" zonder geboekt gereedschap: eerst waarschuwen (components/order_actie.py).
from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils import gereedschap_kosten_opslag as op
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


def _open(boekingen):
    db = NepSupabase({"order_starts": [dict(LOPEND)], "afkeur_registraties": [],
                      "gereedschap_boekingen": boekingen})
    op.wis_cache()
    _haal_tabel_uit_supabase.clear()
    at = AppTest.from_function(_venster, args=("FR001",), default_timeout=30)
    at.session_state["supabase"] = db
    at.session_state["mag_stoppen"] = True
    at.run()
    at.button(key="knop_stop_7").click().run()  # Stop order
    at.button(key="ja_7").click().run()          # Is de order gereed? Ja
    assert not at.exception
    return at, db


def test_zonder_gereedschap_eerst_waarschuwing_en_nog_niet_gestopt():
    at, db = _open([])
    assert any("geen gereedschap geboekt" in w.value for w in at.warning)
    assert db.tabellen["order_starts"][0]["gestopt_op"] is None
    # Toch gereedmelden mag: dan wordt de order gestopt
    at.button(key="oa_toch_7").click().run()
    assert not at.exception
    assert db.tabellen["order_starts"][0]["gestopt_op"] is not None


def test_met_gereedschap_geen_waarschuwing():
    boeking = {"id": "b1", "ordernummer": "200", "code": "A", "aantal": 1,
               "geboekt_door": "x@example.invalid", "geboekt_op": "2026-12-02T08:00:00+00:00"}
    at, db = _open([boeking])
    assert not any("geen gereedschap geboekt" in w.value for w in at.warning)
    assert db.tabellen["order_starts"][0]["gestopt_op"] is not None


def test_knop_gereedschap_boeken_bij_lopende_order():
    db = NepSupabase({"order_starts": [dict(LOPEND)], "afkeur_registraties": []})
    at = AppTest.from_function(_venster, args=("FR001",), default_timeout=30)
    at.session_state["supabase"] = db
    at.run()
    assert not at.exception
    assert any(b.key == "oa_boek_7" for b in at.button)


def test_zonder_recht_geen_stopknop():
    db = NepSupabase({"order_starts": [dict(LOPEND)], "afkeur_registraties": [],
                      "gereedschap_boekingen": []})
    op.wis_cache()
    _haal_tabel_uit_supabase.clear()
    at = AppTest.from_function(_venster, args=("FR001",), default_timeout=30)
    at.session_state["supabase"] = db
    at.session_state["mag_stoppen"] = False
    at.run()
    assert not at.exception
    assert not [k for k in at.button if k.key == "knop_stop_7"]
