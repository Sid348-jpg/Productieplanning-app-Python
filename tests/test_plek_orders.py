# Tests voor utils/plek_orders.py en het bewaren bij weghalen (utils/stelling_opslag.py).
# Verzonnen voorbeeldorders; nooit de echte database.
import datetime as dt
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils import plek_orders

ORDERS = [
    {"ordernummer": "VB-1", "artikelnummer": "VB-A", "omschrijving": "As", "statuscode": "6"},  # vrijgegeven, niet gestart
    {"ordernummer": "VB-2", "artikelnummer": "VB-B", "omschrijving": "", "statuscode": "8"},    # gestart, gestopt
    {"ordernummer": "VB-3", "artikelnummer": "VB-C", "omschrijving": "", "statuscode": "7"},    # loopt nu
    {"ordernummer": "VB-4", "artikelnummer": "VB-D", "omschrijving": "", "statuscode": "5"},    # nog niet vrijgegeven
    {"ordernummer": "VB-5", "artikelnummer": "VB-E", "omschrijving": "", "statuscode": "7"},    # alleen buiten_status
]
STARTS = [
    {"productieordernr": "VB-2", "gestopt_op": "2026-12-01T10:00:00+00:00"},
    {"productieordernr": "VB-3", "gestopt_op": "2026-12-01T10:00:00+00:00"},
    {"productieordernr": "VB-3", "gestopt_op": None},
    {"productieordernr": "VB-5", "gestopt_op": None, "buiten_status": True},
]


def _nummers(orders):
    return [o["ordernummer"] for o in orders]


def test_stelling_alleen_vrijgegeven_en_niet_gestart():
    assert _nummers(plek_orders.orders_voor_stelling(ORDERS, STARTS)) == ["VB-1", "VB-5"]


def test_parkeerplek_vrijgegeven_of_gestart():
    # VB-1 is nog niet gestart maar wel vrijgegeven; VB-4 (status 5) niet
    assert _nummers(plek_orders.orders_parkeerplek(ORDERS, STARTS)) == ["VB-1", "VB-2", "VB-3", "VB-5"]
    gestart = [{"productieordernr": "VB-4", "gestopt_op": None}]
    assert "VB-4" in _nummers(plek_orders.orders_parkeerplek(ORDERS, gestart))


def test_starts_als_dataframe_en_leeg():
    assert _nummers(plek_orders.orders_parkeerplek(ORDERS, pd.DataFrame(STARTS))) == ["VB-1", "VB-2", "VB-3", "VB-5"]
    assert _nummers(plek_orders.orders_voor_stelling(ORDERS, pd.DataFrame())) == ["VB-1", "VB-2", "VB-3", "VB-5"]


def test_order_label():
    assert plek_orders.order_label(ORDERS[0]) == "VB-1 · VB-A – As"
    assert plek_orders.order_label(ORDERS[1]) == "VB-2 · VB-B"


def test_duur_tekst():
    van = "2026-12-01T08:00:00+00:00"
    assert plek_orders.duur_tekst(van, "2026-12-01T08:20:00+00:00") == "20 min"
    assert plek_orders.duur_tekst(van, "2026-12-01T13:05:00Z") == "5 u 5 min"
    assert plek_orders.duur_tekst(van, "2026-12-03T11:00:00+00:00") == "2 d 3 u"
    assert plek_orders.duur_tekst(None, van) == ""


def test_historie_regels_nieuwste_eerst_en_zonder_po_weg():
    nu = dt.datetime(2026, 12, 5, 8, tzinfo=dt.timezone.utc)
    rijen = [
        {"locatie": "VSA-01-1", "po_nummer": "VB-1", "artikelnummer": "VB-A",
         "bijgewerkt": "2026-12-01T08:00:00+00:00", "weggehaald_op": "2026-12-02T08:00:00+00:00",
         "weggehaald_door": "automatisch: gestart op Sprint 65-2"},
        {"locatie": "HALF-01", "po_nummer": "VB-2", "artikelnummer": "VB-B",
         "bijgewerkt": "2026-12-04T08:00:00+00:00", "weggehaald_op": None},
        {"locatie": "RG-01-1", "po_nummer": "", "artikelnummer": "E.R-VB", "bijgewerkt": "2026-12-04T09:00:00+00:00"},
    ]
    regels = plek_orders.historie_regels(rijen, nu)
    assert [r["PO-nummer"] for r in regels] == ["VB-2", "VB-1"]
    assert regels[0]["Stond"] == "1 d 0 u" and regels[0]["Weggehaald"] is None
    assert regels[1]["Stond"] == "1 d 0 u" and regels[1]["Weggehaald door"].startswith("automatisch")


PAGINA = str(Path(__file__).resolve().parent.parent / "paginas" / "stellingen.py")


def _dashboard(db):
    at = AppTest.from_file(PAGINA, default_timeout=60)
    at.session_state["supabase"] = db
    at.session_state["is_beheerder"] = False
    at.session_state["gebruiker"] = "collega@voorbeeld.nl"
    at.session_state["mag_stoppen"] = False
    at.session_state["mag_plaatsen"] = True
    at.session_state["zichtbare_paginas"] = {"paginas/stellingen.py"}
    return at


def test_weggehaald_blijft_bewaard_en_telt_niet_meer_mee():
    weg = {"id": 7, "locatie": "HALF-02", "soort": "bak", "artikelnummer": "VB-B", "po_nummer": "VB-2",
           "aantal": 1, "bijgewerkt": "2026-12-01T08:00:00+00:00", "weggehaald_op": "2026-12-02T08:00:00+00:00"}
    staat = {"id": 8, "locatie": "HALF-01", "soort": "bak", "artikelnummer": "VB-B", "po_nummer": "VB-2",
             "aantal": 1, "bijgewerkt": "2026-12-03T08:00:00+00:00", "weggehaald_op": None}
    db = NepSupabase({"verspaning_bundels": [], "verspaning_dragers": [weg, staat], "bemet_aanpassingen": []})
    at = _dashboard(db).run()
    assert not at.exception
    tabel = at.dataframe  # alleen staande regels in de stelling-tabel (HALF ligt op de vloer, dus geen tabel)
    assert len(tabel) == 0

    # Weghalen: regel blijft bestaan met weggehaald_op en wie
    import streamlit as st
    from utils import stelling_opslag
    st.session_state.supabase = db
    st.session_state.gebruiker = "collega@voorbeeld.nl"
    stelling_opslag.haal_weg({"id": 8, "soort": "bak"})
    rij = next(r for r in db.tabellen["verspaning_dragers"] if r["id"] == 8)
    assert rij["weggehaald_op"] and rij["weggehaald_door"] == "collega@voorbeeld.nl"
    assert len(db.tabellen["verspaning_dragers"]) == 2


def test_wachttijd_per_order_aan_te_zetten():
    rij = {"id": 9, "locatie": "HALF-01", "soort": "bak", "artikelnummer": "VB-B", "po_nummer": "VB-2",
           "aantal": 1, "bijgewerkt": dt.datetime.now(dt.timezone.utc).isoformat(), "weggehaald_op": None}
    db = NepSupabase({"verspaning_bundels": [], "verspaning_dragers": [rij], "bemet_aanpassingen": []})
    at = _dashboard(db).run()
    at.toggle(key="vsp_historie").set_value(True).run()
    assert not at.exception
    assert not at.warning
    assert any("VB-2" in str(df.value.to_dict()) for df in at.dataframe)


# ---------- Plekstatus in de productieplanning ----------

def test_plek_status_per_plek():
    ps = plek_orders
    assert ps.plek_status("VSA-02-3") == ps.MATERIAAL_BINNEN
    assert ps.plek_status("vsb-01-1") == ps.MATERIAAL_BINNEN
    assert ps.plek_status("HALF-04") == ps.PARK_VERTANDEN
    assert ps.plek_status("GIET-2") == ps.PARK_WASSEN
    assert ps.plek_status("WAS001-1") == ps.PARK_WASSEN
    assert ps.plek_status("FR001-HUIS") == ps.GIETWERK_ONBEWERKT
    assert ps.plek_status("FR004-DEKSEL") == ps.GIETWERK_ONBEWERKT
    assert ps.plek_status("GEREED-1") == ps.GEREED_PRODUCT
    assert ps.plek_status("RG-03-2") == ps.RUW_GIETWERK_VOORRAAD
    assert ps.plek_status("ONBEKEND") is None
    assert ps.plek_status("") is None


def test_plek_status_per_order_nieuwste_wint():
    rijen = [
        {"po_nummer": "VB-1", "locatie": "VSA-01-1", "bijgewerkt": "2026-12-01T08:00:00+00:00"},
        {"po_nummer": "VB-1", "locatie": "HALF-01", "bijgewerkt": "2026-12-02T08:00:00+00:00"},
        {"po_nummer": "VB-2", "locatie": "GIET-1", "bijgewerkt": "2026-12-01T08:00:00+00:00"},
        {"po_nummer": "", "locatie": "GIET-2", "bijgewerkt": "2026-12-01T08:00:00+00:00"},
        {"po_nummer": "VB-3", "locatie": "ONBEKEND", "bijgewerkt": "2026-12-01T08:00:00+00:00"},
    ]
    assert plek_orders.plek_status_per_order(rijen) == {
        "VB-1": plek_orders.PARK_VERTANDEN, "VB-2": plek_orders.PARK_WASSEN,
    }


def test_volgende_bewerking_vroegste_startdatum():
    bewerkingen = [
        ("VB-1", "b", "20-12-2026", "2026-51"),
        ("VB-1", "a", "15-12-2026", "2026-51"),
        ("VB-1", "c", "", "2026-50"),
        ("VB-2", "d", "", "2026-52"),
        ("VB-2", "e", "", "2026-51"),
    ]
    assert plek_orders.volgende_bewerking(bewerkingen) == {"VB-1": "a", "VB-2": "e"}


def test_zoek_order_heel_nummer_is_genoeg():
    keuzes = [{"ordernummer": "1001", "artikelnummer": "VB-A"}, {"ordernummer": "11001", "artikelnummer": "VB-B"},
              {"ordernummer": 2002, "artikelnummer": "VB-C"}]
    assert plek_orders.zoek_order(keuzes, " 1001 ") == (keuzes[0], [])  # geen keuze meer nodig
    assert plek_orders.zoek_order(keuzes, "2002")[0] is keuzes[2]
    order, treffers = plek_orders.zoek_order(keuzes, "100")
    assert order is None and treffers == keuzes[:2]
    assert plek_orders.zoek_order(keuzes, "999") == (None, [])
    assert plek_orders.zoek_order(keuzes, "") == (None, [])


def test_weghalen_dat_niet_bewaard_wordt_geeft_een_fout():
    import pytest
    import streamlit as st
    from utils import stelling_opslag
    al_weg = {"id": 5, "locatie": "GEREED-1", "soort": "bak", "artikelnummer": "VB-B", "po_nummer": "VB-3",
              "aantal": 1, "bijgewerkt": "2026-12-01T08:00:00+00:00", "weggehaald_op": "2026-12-02T08:00:00+00:00"}
    db = NepSupabase({"verspaning_bundels": [], "verspaning_dragers": [al_weg]})
    st.session_state.supabase = db
    st.session_state.gebruiker = "collega@voorbeeld.nl"
    with pytest.raises(stelling_opslag.WeghalenMislukt):
        stelling_opslag.haal_weg({"id": 5, "soort": "bak"})
    with pytest.raises(stelling_opslag.WeghalenMislukt):  # regel bestaat niet (geen recht / al weg)
        stelling_opslag.haal_weg({"id": 99, "soort": "bak"})


def test_filter_artikel_op_deel_van_artikel_en_omschrijving():
    keuzes = [
        {"ordernummer": "1", "artikelnummer": "F.TWA38.09.SL05", "omschrijving": "Tandwielas-1"},
        {"ordernummer": "2", "artikelnummer": "F.DL240.01.GR04", "omschrijving": "Deksel as-2"},
    ]
    assert [o["ordernummer"] for o in plek_orders.filter_artikel(keuzes, "f.twa38")] == ["1"]
    assert [o["ordernummer"] for o in plek_orders.filter_artikel(keuzes, "deksel")] == ["2"]
    assert len(plek_orders.filter_artikel(keuzes, "")) == 2
    assert plek_orders.filter_artikel(keuzes, "xyz") == []
