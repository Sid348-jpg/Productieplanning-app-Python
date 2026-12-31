"""Dashboard: 'Nog te verplaatsen' en 'Status herstellen' (voorbeeldgegevens, nep-database)."""
from pathlib import Path
from unittest.mock import patch

import pytest
from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils import bakken_controle as bc
from utils import gebruikers
from utils.opslag import wis_cache
from utils.status import _haal_tabel_uit_supabase

PAGINA = str(Path(__file__).resolve().parent.parent / "paginas" / "stellingen.py")
ROUTES = {"100": [("DR004", "2026-12-01"), ("VT004", "2026-12-02"), ("WAS001", "2026-12-03")]}
HALF_KLAAR = [("100", "WAS001", "03-12-2026"), ("999", "DR004", "01-12-2026")]  # VT004 uit de weekbezetting


def _bak(id_=1, order="100", locatie="HALF-01", artikel="VB-ART", **extra):
    return {"id": id_, "locatie": locatie, "soort": "bak", "artikelnummer": artikel, "po_nummer": order,
            "aantal": 2, "weggehaald_op": None, "bijgewerkt": "2026-12-01T00:00:00+00:00", **extra}


def _lijst(bakken, planning=HALF_KLAAR, routes=ROUTES, gereed=(), **kw):
    return bc.te_verplaatsen(bakken, planning, routes, set(gereed), **kw)


def test_klaar_in_bemet_gaat_naar_de_volgende_parkeerplaats():
    [r] = _lijst([_bak()])
    assert (r["plaats"], r["bron"], r["volgende"], r["doel"]) == ("VT004", "Bemet", ["WAS001"], "WAS001")


def test_gereedgemeld_in_de_app_terwijl_bemet_hem_nog_toont():
    planning = [("100", "VT004", "02-12-2026"), ("100", "WAS001", "03-12-2026")]
    assert _lijst([_bak()], planning) == []  # nog niet gereed
    [r] = _lijst([_bak()], planning, gereed=[("100", "VT004")])
    assert (r["bron"], r["doel"]) == ("app", "WAS001")


def test_volgende_al_gestart_of_bak_staat_daar_al_dan_weghalen():
    assert _lijst([_bak()], gestart={("100", "WAS001")})[0]["doel"] == ""
    [r] = _lijst([_bak(), _bak(2, locatie="WAS001-1")])
    assert (r["bak"]["id"], r["doel"]) == (1, "")


def test_order_helemaal_uit_de_planning():
    rest = [("999", "DR004", "01-12-2026")]
    [r] = _lijst([_bak()], rest)
    assert (r["volgende"], r["doel"]) == ([], "GEREED")  # laatste bewerking was wassen
    [r] = _lijst([_bak()], rest, routes={})  # geen route bekend: zelf kiezen
    assert (r["plaats"], r["doel"]) == ("", None)


def test_nooit_op_de_lijst():
    assert _lijst([_bak()], planning=[]) == []  # planning leeg: niets bekend
    assert _lijst([_bak()], [("100", "VT003", "02-12-2026")], routes={}) == []  # wacht nog op vertanden
    assert _lijst([_bak()], [("100", "DR005", "02-12-2026")], routes={}) == []  # onbekend waarop hij wacht
    rest = [("999", "DR004", "01-12-2026")]
    for plek in ("GEREED-1", "UBH-1", "UBV-1", "FR001-HUIS"):  # geen parkeerplaats van een bewerkingsplaats
        assert _lijst([_bak(locatie=plek)], rest) == []
    assert _lijst([_bak(order="")], rest) == []


def test_verplaatste_bewerking_is_niet_klaar():
    """VT004 is in de app naar VT002 verplaatst: hij is dus niet uit de planning verdwenen."""
    planning = [("100", "VT002", "02-12-2026"), ("100", "WAS001", "03-12-2026")]
    assert _lijst([_bak(locatie="P200-1")], planning, kaart={("100", "VT004"): "VT002"}) == []


def test_uitbesteding_al_besteld_dan_weghalen():
    bak = _bak(locatie="WAS001-1", artikel="VB-ARTIH")
    rest = [("999", "DR004", "01-12-2026")]
    assert _lijst([bak], rest)[0]["doel"] == "UBH"
    assert _lijst([bak], rest, besteld={"100"})[0]["doel"] == ""


def _run(id_, order="200", gestopt="2026-12-01T07:01:00+00:00", **extra):
    return {"id": id_, "productieordernr": order, "artikelnummer": "VB-ART", "bewerkingsplaats": "WAS001",
            "machine": "WAS001", "operator": "Jan", "gestart_op": "2026-12-01T07:00:00+00:00",
            "gestopt_op": gestopt, **extra}


def test_gestopte_bewerkingen():
    planning = {("200", "WAS001"), ("300", "WAS001"), ("400", "WAS001"), ("500", "WAS001")}
    starts = [_run(1), _run(2, "300", None), _run(3, "400"), _run(4, "500", buiten_status=True), _run(5, "600")]
    gevonden = bc.gestopte_bewerkingen(starts, planning, {("400", "WAS001")})
    assert [[r["id"] for r in runs] for runs in gevonden] == [[1]]


# ---------------- Pagina ----------------

def _start(db, **rechten):
    wis_cache()
    _haal_tabel_uit_supabase.clear()
    at = AppTest.from_file(PAGINA, default_timeout=60)
    at.session_state["supabase"] = db
    at.session_state["gebruiker"] = "a@b.nl"
    at.session_state["is_beheerder"] = False
    for recht, waarde in rechten.items():
        at.session_state[recht] = waarde
    at.run()
    assert not at.exception
    return at


def _db(vol=False):
    planning = [{"productienummer": o, "plaats": "WAS001", "startTheoretisch": "03-12-2026", "artikel": "VB-ART",
                 "week": "2026-49"} for o in ("100", "200")]
    routes = [{"po": "100", "ops": [{"plaats": p, "start": s} for p, s in ROUTES["100"]]}]
    bakken = [_bak()] + [_bak(10 + n, "200", f"WAS001-{n}") for n in range(1, 7) if vol]
    return NepSupabase({
        "verspaning_dragers": bakken, "order_starts": [_run(1)],
        "gegevens": [{"naam": n, "data": d, "bijgewerkt": "2026-12-01T00:00:00+00:00"}
                     for n, d in (("weekbezetting", planning), ("routes", routes))],
    })


def _knoppen(at):
    return {b.key for b in at.button} & {"nog_te_verplaatsen", "status_herstellen"}


@pytest.mark.parametrize("rechten, knoppen", [
    ({}, set()), ({"mag_plaatsen": True}, set()),
    ({"mag_bakken_herplaatsen": True}, {"nog_te_verplaatsen"}),
    ({"mag_status_herstellen": True}, {"status_herstellen"}),
    ({"is_beheerder": True}, {"nog_te_verplaatsen", "status_herstellen"}),
])
def test_elk_vinkje_geeft_alleen_zijn_eigen_knop(rechten, knoppen):
    assert _knoppen(_start(_db(), **rechten)) == knoppen


def test_bak_herplaatsen_op_de_pagina():
    db = _db()
    at = _start(db, mag_bakken_herplaatsen=True)
    assert "1 bak nog te verplaatsen" in at.button(key="nog_te_verplaatsen").label
    at.button(key="nog_te_verplaatsen").click().run()
    at.radio(key="hb_bak").set_value(1).run()
    assert at.selectbox(key="hb_groep_1").value == "WAS001"
    assert db.tabellen["verspaning_dragers"][0]["weggehaald_op"] is None  # pas na bevestigen
    at.button(key="hb_opslaan").click().run()
    assert not at.exception
    oud, nieuw = db.tabellen["verspaning_dragers"]
    assert oud["weggehaald_op"] and (nieuw["locatie"], nieuw["aantal"]) == ("WAS001-1", 2)
    assert "nog_te_verplaatsen" not in _knoppen(at)


def test_alles_vol_geeft_een_waarschuwing_en_weghalen_kan():
    db = _db(vol=True)
    at = _start(db, mag_bakken_herplaatsen=True)
    at.button(key="nog_te_verplaatsen").click().run()
    at.radio(key="hb_bak").set_value(1).run()
    assert any("bezet" in w.value for w in at.warning)
    at.selectbox(key="hb_groep_1").set_value("").run()
    at.button(key="hb_opslaan").click().run()
    assert not at.exception
    assert db.aanroepen[-1][1]["p_locatie"] is None
    assert len(db.tabellen["verspaning_dragers"]) == 7


def test_status_terug_op_gepland():
    db = _db()
    at = _start(db, mag_status_herstellen=True)
    at.button(key="status_herstellen").click().run()
    at.radio(key="hs_run").set_value(1).run()
    assert at.button(key="hs_opslaan").disabled
    at.checkbox(key="hs_zeker_1").check().run()
    at.button(key="hs_opslaan").click().run()
    assert not at.exception
    assert db.tabellen["order_starts"][0]["buiten_status"] is True
    assert "status_herstellen" not in _knoppen(at)


def test_rechten_standaard_nee():
    with patch.object(gebruikers, "laad_herstel_rechten", return_value={"a@b.nl": {"mag_status_herstellen": True}}):
        assert gebruikers.eigen_mag_herstellen("A@b.nl", "mag_status_herstellen") is True
        assert gebruikers.eigen_mag_herstellen("a@b.nl", "mag_bakken_herplaatsen") is False
        assert gebruikers.eigen_mag_herstellen("c@d.nl", "mag_status_herstellen") is False
    with patch.object(gebruikers, "laad_herstel_rechten", return_value=None):
        assert gebruikers.eigen_mag_herstellen("a@b.nl", "mag_status_herstellen") is False
