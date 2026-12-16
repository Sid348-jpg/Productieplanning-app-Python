# Tests voor de PCE met echte inkoopdatums (utils/pce.py).
# Supabase wordt hier nagebootst: de tests gebruiken nooit de echte database.
import datetime as dt
from types import SimpleNamespace

import pytest

import utils.pce as pce
from utils.werktijd import rooster_minuten

MA_2_MAART = dt.datetime(2026, 3, 2)
DI_3_MAART = dt.datetime(2026, 3, 3)
DO_5_MAART = dt.datetime(2026, 3, 5)
MA_9_MAART_8U = dt.datetime(2026, 3, 9, 8, 0)


class NepTabel:
    """Bootst supabase.table(...).select(...).order(...).range(...).execute() na."""

    def __init__(self, rijen):
        self.rijen = rijen

    def select(self, *_):
        return self

    def order(self, *_):
        return self

    def range(self, van, tot):
        self._stuk = self.rijen[van : tot + 1]
        return self

    def execute(self):
        return SimpleNamespace(data=self._stuk)


class NepSupabase:
    def __init__(self, tabellen):
        self.tabellen = tabellen

    def table(self, naam):
        return NepTabel(self.tabellen.get(naam, []))


@pytest.fixture
def nep_order(monkeypatch):
    """Eén order 100/001 op DR004 (groep A): 1 bewerking op ma 9 maart 08:00-10:00."""
    registraties = [
        {
            "productieordernr": "100/001", "artikelnummer": "ART1", "bewerkingsplaats": "DR004",
            "machine": "DR004", "aantal_goed": 30, "totaal_afkeur": 0,
            "insteltijd_min": 30, "cyclustijd_sec": 60,
        }
    ]
    starts = [
        {
            "productieordernr": "100/001", "artikelnummer": "ART1", "bewerkingsplaats": "DR004",
            "machine": "DR004", "onbemand_uren": 0,
            # UTC; in maart is Nederland UTC+1, dus 08:00-10:00 Nederlandse tijd
            "gestart_op": "2026-03-09T07:00:00+00:00", "gestopt_op": "2026-03-09T09:00:00+00:00",
        }
    ]
    monkeypatch.setattr(
        pce, "haal_alles", lambda tabel, *a, **k: registraties if tabel == "afkeur_registraties" else starts
    )
    monkeypatch.setattr(pce, "geplande_cyclustijden", lambda: {})
    monkeypatch.setattr(pce, "inproductiedatums", lambda: {"100": MA_2_MAART})
    monkeypatch.setattr(pce, "invoerdatums", lambda: {})


def test_inkoop_levertijden_leest_tabel_en_slaat_onvolledige_regels_over(monkeypatch):
    nep = NepSupabase(
        {
            "inkoop_levertijden": [
                {"productienummer": "100/001", "inkoop_besteld": "2026-03-03",
                 "materiaal_klaar": "05-03-2026", "verwacht": "2026-03-05",
                 "ontvangen": None, "leverancier": "Staal BV"},
                # zonder materiaal_klaar: telt niet mee
                {"productienummer": "200", "inkoop_besteld": "2026-03-03", "materiaal_klaar": None},
            ]
        }
    )
    monkeypatch.setattr(pce.st, "session_state", SimpleNamespace(supabase=nep))
    uitkomst = pce.inkoop_levertijden()
    assert list(uitkomst) == ["100"]  # gekoppeld op het deel vóór de "/"
    assert uitkomst["100"]["inkoop_besteld"] == DI_3_MAART
    assert uitkomst["100"]["materiaal_klaar"] == DO_5_MAART
    assert uitkomst["100"]["ontvangen"] is None
    assert uitkomst["100"]["leverancier"] == "Staal BV"


def test_tussen_minuten_nooit_negatief():
    assert pce.tussen_minuten(DO_5_MAART, DI_3_MAART, set()) == 0.0
    assert pce.tussen_minuten(None, DI_3_MAART, set()) == 0.0
    assert pce.tussen_minuten(DI_3_MAART, DO_5_MAART, set()) == rooster_minuten(DI_3_MAART, DO_5_MAART)


def test_pce_met_inkoop_gebruikt_echte_datums(monkeypatch, nep_order):
    inkoop = {"inkoop_besteld": DI_3_MAART, "materiaal_klaar": DO_5_MAART,
              "verwacht": DO_5_MAART, "ontvangen": None, "leverancier": ""}
    monkeypatch.setattr(pce, "inkoop_levertijden", lambda: {"100": inkoop})

    po = pce.bereken_pce(vrije_dagen=set())["100"]

    assert po["voorbereiding_bron"] == "Inkoop"
    assert po["vooraf1"] == pytest.approx(rooster_minuten(MA_2_MAART, DI_3_MAART))  # aanmaken/inkoop
    assert po["vooraf2"] == pytest.approx(rooster_minuten(DI_3_MAART, DO_5_MAART))  # levertijd
    assert po["voorloop"] == pytest.approx(po["vooraf1"] + po["vooraf2"])
    # 1e wachttijd = materiaal klaar -> start 1e bewerking
    assert po["ops"][0]["wacht"] == pytest.approx(rooster_minuten(DO_5_MAART, MA_9_MAART_8U))
    assert po["bewerking"] == pytest.approx(60)  # 30 min instellen + 30 stuks x 1 min
    assert po["doorlooptijd"] == pytest.approx(po["voorloop"] + po["wacht"] + po["op_machine"])


def test_pce_zonder_inkoop_gebruikt_standaard_voorbereiding(monkeypatch, nep_order):
    monkeypatch.setattr(pce, "inkoop_levertijden", lambda: {})

    po = pce.bereken_pce(vrije_dagen=set())["100"]

    assert po["voorbereiding_bron"] == "Standaard"
    assert po["inkoop"] is None
    # Voorbereiding is maximaal de standaardtijd en nooit meer dan de tijd sinds de start
    standaard = pce.werkdagen_in_minuten(MA_9_MAART_8U, pce.VOORLOOP_DAGEN, set())
    sinds_start = rooster_minuten(MA_2_MAART, MA_9_MAART_8U)
    assert po["voorloop"] == pytest.approx(min(standaard, sinds_start))
    assert po["ops"][0]["wacht"] == pytest.approx(sinds_start - po["voorloop"])


def test_inkoopdatums_buiten_de_periode_worden_afgekapt(monkeypatch, nep_order):
    # Besteld vóór de startdatum en materiaal pas klaar ná de 1e bewerking
    inkoop = {"inkoop_besteld": dt.datetime(2026, 2, 20), "materiaal_klaar": dt.datetime(2026, 3, 20),
              "verwacht": None, "ontvangen": None, "leverancier": ""}
    monkeypatch.setattr(pce, "inkoop_levertijden", lambda: {"100": inkoop})

    po = pce.bereken_pce(vrije_dagen=set())["100"]

    assert po["vooraf1"] == 0.0
    assert po["vooraf2"] == pytest.approx(rooster_minuten(MA_2_MAART, MA_9_MAART_8U))
    assert po["ops"][0]["wacht"] == 0.0


def test_stappen_met_hetzelfde_basisnummer_vormen_een_order(monkeypatch):
    """100/010 (DR004) en 100/020 (WAS001) zijn stappen van dezelfde order 100."""
    regel = {"artikelnummer": "ART1", "aantal_goed": 30, "totaal_afkeur": 0,
             "insteltijd_min": 30, "cyclustijd_sec": 60}
    registraties = [
        {**regel, "productieordernr": "100/010", "bewerkingsplaats": "DR004", "machine": "DR004"},
        {**regel, "productieordernr": "100/020", "bewerkingsplaats": "WAS001", "machine": "WAS001"},
    ]
    starts = [
        {"productieordernr": "100/010", "bewerkingsplaats": "DR004", "machine": "DR004",
         "onbemand_uren": 0,
         "gestart_op": "2026-03-09T07:00:00+00:00", "gestopt_op": "2026-03-09T09:00:00+00:00"},
        {"productieordernr": "100/020", "bewerkingsplaats": "WAS001", "machine": "WAS001",
         "onbemand_uren": 0,
         "gestart_op": "2026-03-09T11:00:00+00:00", "gestopt_op": "2026-03-09T12:00:00+00:00"},
    ]
    monkeypatch.setattr(
        pce, "haal_alles", lambda tabel, *a, **k: registraties if tabel == "afkeur_registraties" else starts
    )
    monkeypatch.setattr(pce, "geplande_cyclustijden", lambda: {})
    monkeypatch.setattr(pce, "inproductiedatums", lambda: {"100/010": MA_2_MAART})
    monkeypatch.setattr(pce, "invoerdatums", lambda: {})
    monkeypatch.setattr(pce, "inkoop_levertijden", lambda: {})

    uitkomst = pce.bereken_pce(vrije_dagen=set())

    assert list(uitkomst) == ["100"]
    po = uitkomst["100"]
    assert po["nummers"] == ["100/010", "100/020"]
    assert [o["plaats"] for o in po["ops"]] == ["DR004", "WAS001"]
    assert po["invoerdatum"] == MA_2_MAART  # startdatum via het volledige nummer
    # wachttijd tussen stop DR004 (10:00) en start WAS001 (12:00)
    assert po["ops"][1]["wacht"] == pytest.approx(
        rooster_minuten(dt.datetime(2026, 3, 9, 10), dt.datetime(2026, 3, 9, 12))
    )
    # draaien 30 + 30 x 1 min; wassen = tijd op de wasmachine (de gereedmelding telt niet bij wassen)
    assert po["bewerking"] == pytest.approx(60 + po["ops"][1]["op_machine"])
