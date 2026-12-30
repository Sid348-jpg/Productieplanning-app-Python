"""Lijstje 'Nog te stoppen' op het Dashboard (nep-database)."""
import datetime as dt
from pathlib import Path

from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils.opslag import wis_cache
from utils.status import _haal_tabel_uit_supabase, nooit_gestopt

PAGINA = str(Path(__file__).resolve().parent.parent / "paginas" / "stellingen.py")


def _run(id_, order, gestopt=None):
    return {"id": id_, "productieordernr": order, "artikelnummer": "VB-ART", "bewerkingsplaats": "FR004",
            "machine": "FR004", "operator": "Jan", "gestart_op": "2026-12-01T07:00:00+00:00", "gestopt_op": gestopt}


PLANNING = [{"productienummer": "300/001", "plaats": "WAS001"}]


def _db():
    return NepSupabase({
        "order_starts": [_run(1, "100"), _run(2, "200", "2026-12-01T09:00:00+00:00"), _run(3, "300")],
        "gegevens": [{"naam": "weekbezetting", "data": PLANNING, "bijgewerkt": "2026-12-01T00:00:00+00:00"}],
    })


def _start(db, beheerder=True):
    wis_cache()
    _haal_tabel_uit_supabase.clear()
    at = AppTest.from_file(PAGINA, default_timeout=60)
    at.session_state["supabase"] = db
    at.session_state["is_beheerder"] = beheerder
    at.run()
    assert not at.exception
    return at


def test_alleen_open_runs_van_orders_uit_de_planning():
    starts = _db().tabellen["order_starts"]
    assert [r["id"] for r in nooit_gestopt(starts, PLANNING)] == [1]
    assert nooit_gestopt(starts, []) == []


def test_beheerder_vult_de_echte_stoptijd_in():
    db = _db()
    at = _start(db)
    assert "1 order nog te stoppen" in at.button(key="nog_te_stoppen").label
    at.button(key="nog_te_stoppen").click().run()
    at.radio(key="ts_run").set_value(1).run()
    at.button(key="ts_opslaan").click().run()
    assert any("Vul de datum" in e.value for e in at.error)
    at.date_input(key="ts_datum_1").set_value(dt.date(2026, 12, 1))
    at.time_input(key="ts_tijd_1").set_value(dt.time(7, 0))  # vóór de start (08:00 Nederlandse tijd)
    at.button(key="ts_opslaan").click().run()
    assert any("na de starttijd" in e.value for e in at.error)
    assert db.tabellen["order_starts"][0]["gestopt_op"] is None
    at.time_input(key="ts_tijd_1").set_value(dt.time(15, 0))
    at.button(key="ts_opslaan").click().run()
    assert not at.exception
    assert db.tabellen["order_starts"][0]["gestopt_op"] == "2026-12-01T14:00:00+00:00"
    assert db.tabellen["order_starts"][2]["gestopt_op"] is None
    assert not [b for b in at.button if b.key == "nog_te_stoppen"]


def test_niet_voor_anderen():
    at = _start(_db(), beheerder=False)
    assert not [b for b in at.button if b.key == "nog_te_stoppen"]
