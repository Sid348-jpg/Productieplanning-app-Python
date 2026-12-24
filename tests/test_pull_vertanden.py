# Tests voor 'Klaar om te vertanden' (pull na draaien): lijst, volgorde, pil en ntfy-herinnering.
# Verzonnen voorbeeldorders; nooit de echte database of echte meldingen.
import datetime as dt
from pathlib import Path

import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from tests.test_prio import VOORRAAD
from utils import plek_orders, planning_kaarten, vertand_melding as vm
from utils.prio import klaar_volgorde
from utils.status import _huidige_week_code

UTC = dt.timezone.utc


def _bak(locatie, po, geplaatst, weg=None):
    return {"id": f"{locatie}{po}", "locatie": locatie, "soort": "bak", "artikelnummer": "VB-ART",
            "po_nummer": po, "aantal": 1, "bijgewerkt": geplaatst.isoformat(), "weggehaald_op": weg}


# ---------- Volgorde ----------
def test_klaar_volgorde_achterstand_eerst_dan_voorraad_dan_start():
    def regel(naam, artikel, achterstand, start):
        return {"naam": naam, "artikel": artikel, "achterstand": achterstand, "start": pd.Timestamp(start)}

    regels = [
        regel("boven", "P.BOVEN", 0, "2026-12-01"),    # geen urgentie
        regel("leeg", "P.LEEG", 0, "2026-12-09"),      # voorraad 0
        regel("onder", "P.ONDER", 0, "2026-12-02"),    # onder minimum
        regel("laat-laat", "P.BOVEN", 4, "2026-12-05"),  # te laat, later
        regel("laat-vroeg", "P.BOVEN", 2, "2026-12-03"),  # te laat, eerder
    ]
    assert [r["naam"] for r in klaar_volgorde(regels, VOORRAAD)] == [
        "laat-vroeg", "laat-laat", "leeg", "onder", "boven"]


def test_klaar_volgorde_zonder_startdatum_achteraan():
    regels = [{"naam": "a", "artikel": "P.BOVEN", "achterstand": 0, "start": pd.NaT},
              {"naam": "b", "artikel": "P.BOVEN", "achterstand": 0, "start": pd.Timestamp("2026-12-01")}]
    assert [r["naam"] for r in klaar_volgorde(regels, [])] == ["b", "a"]


# ---------- Plek sinds ----------
def test_plek_sinds_nieuwste_plaatsing_en_alleen_vertanden():
    rijen = [
        _bak("HALF-01", "PO-1", dt.datetime(2026, 12, 1, 8, tzinfo=UTC)),
        _bak("GEREED-1", "PO-1", dt.datetime(2026, 12, 2, 8, tzinfo=UTC)),  # nieuwer: nu bij gereed
        _bak("HALF-02", "PO-2", dt.datetime(2026, 12, 3, 8, tzinfo=UTC)),
    ]
    assert list(plek_orders.plek_sinds_per_order(rijen)) == ["PO-2"]


# ---------- ntfy ----------
@pytest.mark.usefixtures("ntfy_aan")
def test_melding_en_herinnering_om_de_2_dagen(monkeypatch):
    assert vm.is_vertand_plek("HALF-03") and vm.is_vertand_plek("P200-8") and not vm.is_vertand_plek("GEREED-1")
    titel, tekst = vm.melding_tekst("HALF-02", "VB-ART", "PO-VB-1", 2, "Operator A")
    assert titel == "Klaar om te vertanden: 2 bakken op HALF-02" and "Order PO-VB-1" in tekst
    verstuurd = []
    monkeypatch.setattr(vm, "verstuur_melding", lambda *a, **k: verstuurd.append(a))
    assert vm.stuur_melding({}, "HALF-01", "VB-ART", "PO-VB-1", 1) is False  # geen kanaal
    geheim = {"NTFY_KANAAL_GEREED": "voorbeeld-gereed-123"}  # zelfde kanaal als gereed product
    assert vm.stuur_melding(geheim, "HALF-01", "VB-ART", "PO-VB-1", 1)
    assert verstuurd[-1][0]["kanaal"] == "voorbeeld-gereed-123"

    di_7 = dt.datetime(2026, 12, 15, 7, tzinfo=UTC)  # dinsdag 7:00
    db = NepSupabase({"verspaning_dragers": [
        _bak("HALF-01", "PO-1", di_7 - dt.timedelta(days=2)),     # 2 dagen: herinnering
        _bak("HALF-02", "PO-2", di_7 - dt.timedelta(days=1)),     # 1 dag: nog niet
        _bak("HALF-03", "PO-3", di_7 - dt.timedelta(days=2), weg=di_7.isoformat()),  # weggehaald
        _bak("GEREED-1", "PO-4", di_7 - dt.timedelta(days=4)),    # andere plek
        _bak("P200-1", "PO-5", di_7 - dt.timedelta(days=2)),      # klaar voor P200: ook herinnering
    ]})
    assert vm.stuur_herinnering(db, geheim, di_7) == 2
    titel, tekst = verstuurd[-1][1], verstuurd[-1][2]
    assert titel.startswith("Herinnering: 2 bakken") and "P200-1" in tekst and "HALF-01" in tekst and "HALF-02" not in tekst
    aantal = len(verstuurd)
    assert vm.stuur_herinnering(db, geheim, di_7.replace(hour=16)) == 0  # buiten werktijd
    assert vm.stuur_herinnering(db, {}, di_7) == 0  # geen kanaal
    assert len(verstuurd) == aantal


def test_herinnering_dag_weekend_gaat_niet_verloren():
    di, ma = dt.datetime(2026, 12, 15, 7, tzinfo=UTC), dt.datetime(2026, 12, 14, 7, tzinfo=UTC)
    assert [vm.herinnering_dag(d, di) for d in range(0, 6)] == [False, False, True, False, True, False]
    # op maandag tellen zaterdag en zondag mee: bak van vrijdag staat er 3 dagen (zondag was dag 2)
    assert vm.herinnering_dag(3, ma) and vm.herinnering_dag(4, ma) and not vm.herinnering_dag(1, ma)


# ---------- Planningspagina ----------
def test_planning_toont_klaar_om_te_vertanden(monkeypatch):
    tegels = []
    echte_tegel = planning_kaarten.order_tegel

    def nep_tegel(regel, weken, huidige):
        html = echte_tegel(regel, weken, huidige)
        tegels.append((regel, html))
        return html

    monkeypatch.setattr(planning_kaarten, "order_tegel", nep_tegel)
    st.cache_data.clear()

    def regel(nr, plaats, artikel, start, week=None):
        return {"productienummer": nr, "plaats": plaats, "artikel": artikel, "omschrijving": "As",
                "week": week or _huidige_week_code(), "uren": 2, "startVolgend": start, "startTheoretisch": start}

    week = [
        regel("400", "VT002", "P.BOVEN", "05-12-2026"),                   # materiaal ligt klaar
        regel("401", "VT003", "P.LEEG", "09-12-2026"),                    # klaar, voorraad 0
        regel("402", "VT002", "P.BOVEN", "03-12-2026", week="2020-01"),   # klaar en te laat: eerst
        regel("403", "VT004", "P.BOVEN", "01-12-2026"),                   # materiaal ligt niet klaar
    ]
    nu = dt.datetime.now(UTC)
    pagina = str(Path(__file__).resolve().parent.parent / "paginas" / "planning.py")
    at = AppTest.from_file(pagina, default_timeout=60)
    at.session_state["supabase"] = NepSupabase({
        "gegevens": [
            {"naam": "weekbezetting", "data": week, "bijgewerkt": "2026-12-01T00:00:00+00:00"},
            {"naam": "voorraad", "data": VOORRAAD, "bijgewerkt": "2026-12-01T00:00:00+00:00"},
        ],
        "order_starts": [], "afkeur_registraties": [], "storingen": [],
        "verspaning_dragers": [_bak("HALF-01", "400", nu - dt.timedelta(days=2, hours=3)),
                               _bak("HALF-02", "401", nu - dt.timedelta(hours=5)),
                               _bak("HALF-03", "402", nu - dt.timedelta(days=1))],
        "verspaning_bundels": [],
    })
    at.session_state["is_beheerder"] = False
    at.run()
    assert not at.exception, at.exception
    klaar = [r["productienr"] for r, _ in tegels]
    assert "403" in klaar
    # de lijst bovenaan: te laat eerst, dan voorraad 0, dan de rest; daarna de gewone machinekaarten
    assert klaar[:3] == ["402", "401", "400"]
    pil = {r["productienr"]: r["status_tekst"] for r, _ in tegels}
    assert pil["400"].startswith("Materiaal ligt klaar · 2 d") and pil["401"].startswith("Materiaal ligt klaar · 5 u")
    assert pil["403"] == ""  # materiaal ligt niet klaar: geen pil
    assert len([b for b in at.button if b.key.startswith("ks_knop_klaar_")]) == 3
    st.cache_data.clear()
