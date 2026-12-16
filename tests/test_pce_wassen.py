# Tests voor de PCE van het wassen (utils/pce.py) en de tijd op de parkeerplaatsen
# (utils/plek_orders.py). Kleine voorbeelddata, nooit de echte database.
import datetime as dt

import pytest

import utils.pce as pce
from utils import plek_orders


def test_wassen_telt_mee_met_alleen_starten_en_stoppen(monkeypatch):
    """Draaien met gereedmelding, daarna wassen zonder gereedmelding: wassen staat in de order,
    met bewerkingstijd = tijd op de wasmachine."""
    registraties = [{
        "productieordernr": "100/001", "artikelnummer": "ART1", "bewerkingsplaats": "DR004",
        "machine": "DR004", "aantal_goed": 30, "totaal_afkeur": 0,
        "insteltijd_min": 30, "cyclustijd_sec": 60,
    }]
    starts = [
        # ma 9 maart 08:00-10:00 draaien, 12:00-13:00 wassen (Nederlandse tijd = UTC+1)
        {"productieordernr": "100/001", "artikelnummer": "ART1", "bewerkingsplaats": "DR004",
         "machine": "DR004", "onbemand_uren": 0,
         "gestart_op": "2026-03-09T07:00:00+00:00", "gestopt_op": "2026-03-09T09:00:00+00:00"},
        {"productieordernr": "100/001", "artikelnummer": "ART1", "bewerkingsplaats": "WAS001",
         "machine": "WAS001", "onbemand_uren": 0,
         "gestart_op": "2026-03-09T11:00:00+00:00", "gestopt_op": "2026-03-09T12:00:00+00:00"},
        # nog lopend wassen van een andere order: telt (nog) niet mee als bewerking
        {"productieordernr": "200/001", "artikelnummer": "ART2", "bewerkingsplaats": "WAS002",
         "machine": "WAS002", "onbemand_uren": 0,
         "gestart_op": "2026-03-09T11:00:00+00:00", "gestopt_op": None},
    ]
    monkeypatch.setattr(
        pce, "haal_alles", lambda tabel, *a, **k: registraties if tabel == "afkeur_registraties" else starts
    )
    monkeypatch.setattr(pce, "geplande_cyclustijden", lambda: {})
    monkeypatch.setattr(pce, "inproductiedatums", lambda: {"100": dt.datetime(2026, 3, 2)})
    monkeypatch.setattr(pce, "invoerdatums", lambda: {})
    monkeypatch.setattr(pce, "inkoop_levertijden", lambda: {})

    per_order = pce.bereken_pce(vrije_dagen=set())
    # sleutel = volledig nummer of het deel vóór de "/" (als stappen per basisnummer worden samengevoegd)
    assert "200/001" not in per_order and "200" not in per_order
    po = per_order.get("100/001") or per_order["100"]
    assert [o["plaats"] for o in po["ops"]] == ["DR004", "WAS001"]
    wassen = po["ops"][1]
    assert wassen["bewerking"] == pytest.approx(wassen["op_machine"])
    assert wassen["op_machine"] > 0
    assert wassen["wacht_voor"] > 0  # 10:00 -> 12:00 wachten vóór het wassen
    assert po["bewerking"] == pytest.approx(60 + wassen["op_machine"])


def test_is_wassen():
    assert pce.is_wassen("WAS001") and pce.is_wassen("was002")
    assert not pce.is_wassen("DR004") and not pce.is_wassen("")


def test_parkeertijd_per_plek():
    # Woensdag 4 maart 2026, tijden in UTC (Nederland UTC+1)
    rijen = [
        # 2 uur op Parkeerplaats wassen, weggehaald
        {"locatie": "GIET-1", "po_nummer": "100/001",
         "bijgewerkt": "2026-03-04T07:00:00+00:00", "weggehaald_op": "2026-03-04T09:00:00+00:00"},
        # staat er nog: tot 'nu' (4 uur later)
        {"locatie": "WAS001-1", "po_nummer": "200/001",
         "bijgewerkt": "2026-03-04T07:00:00+00:00", "weggehaald_op": None},
        # zonder PO-nummer of onbekende plek: telt niet
        {"locatie": "GIET-2", "po_nummer": "", "bijgewerkt": "2026-03-04T07:00:00+00:00"},
        {"locatie": "ONBEKEND", "po_nummer": "300", "bijgewerkt": "2026-03-04T07:00:00+00:00"},
        # vóór 'vanaf': telt niet
        {"locatie": "GIET-3", "po_nummer": "400", "bijgewerkt": "2026-02-01T07:00:00+00:00",
         "weggehaald_op": "2026-02-02T07:00:00+00:00"},
    ]
    nu = dt.datetime(2026, 3, 4, 11, 0, tzinfo=dt.timezone.utc)
    vanaf = dt.datetime(2026, 3, 1, tzinfo=dt.timezone.utc)
    uitkomst = plek_orders.parkeertijd_per_plek(rijen, (), nu=nu, vanaf=vanaf)
    assert len(uitkomst) == 1
    r = uitkomst[0]
    assert r["Plek"] == plek_orders.PARK_WASSEN
    assert r["Plaatsingen"] == 2 and r["Staat er nu"] == 1
    # roostertijd: de pauze wordt over de dag verdeeld, dus iets minder dan klokuren
    assert 0 < r["gem"] < 3 * 60
    assert r["max"] > r["gem"]
