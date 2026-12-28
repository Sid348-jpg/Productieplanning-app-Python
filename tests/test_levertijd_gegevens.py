# Tests voor de gegevens achter "Levertijd berekenen" (utils/levertijd_gegevens.py).
# Alle orders, uren en datums zijn verzonnen; Supabase is nagebootst.
import datetime as dt

import pytest
import streamlit as st

from tests.nep_supabase import NepSupabase
from utils import levertijd, status
from utils import levertijd_gegevens as lg
from utils.pce_route import DRAAIEN, VERTANDEN, WASSEN

WO = dt.date(2027, 3, 3)  # woensdag in week 9
WEKEN = lg.weken_vanaf(WO, 4)  # 2027-09 t/m 2027-12
PLAATSEN = [
    {"plaats": "DR004", "week_capa": 60}, {"plaats": "DR0042", "week_capa": 120},
    {"plaats": "DR003", "week_capa": 60, "reserve": True}, {"plaats": "CONT01", "week_capa": 0},
]


def tijd(dag, uur=0):
    return dt.datetime(2027, 3, dag, uur)


def stil(plaats, start, eind, machines=None, soort="Storing"):
    return {"plaats": plaats, "machines": machines or [plaats], "soort": soort, "start": start, "eind": eind}


def regel(order, plaats, week, uren=10.0, app_status="Gepland"):
    return {"productienummer": order, "plaats": plaats, "week": week, "uren": uren, "app_status": app_status}


def run(order, plaats, start, stop):
    """Een start in Nederlandse wintertijd (UTC+1)."""
    return {"productieordernr": order, "bewerkingsplaats": plaats, "machine": plaats, "buiten_status": False,
            "gestart_op": f"2027-03-{start}+01:00", "gestopt_op": f"2027-03-{stop}+01:00" if stop else None}


# ---------------- Weken en werkdagen ----------------
def test_weken_over_de_jaarwisseling_met_week_53():
    assert lg.weken_vanaf(dt.date(2026, 12, 27), 3) == ["2026-52", "2026-53", "2027-01"]
    assert len(lg.weken_vanaf(WO)) == 26


def test_werkdagen_tussen_datums():
    vrijdag, maandag = dt.date(2027, 3, 5), dt.date(2027, 3, 8)
    assert lg.werkdagen_tussen_datums(vrijdag, vrijdag) == 0
    assert lg.werkdagen_tussen_datums(vrijdag, maandag) == 1
    assert lg.werkdagen_tussen_datums(vrijdag, maandag, {maandag}) == 0


def test_werkdagen_tussen_tijden():
    assert lg.werkdagen_tussen_tijden(tijd(1, 6), tijd(3, 6)) == pytest.approx(2)
    assert lg.werkdagen_tussen_tijden(tijd(5, 23), tijd(8, 5)) == 0  # weekend
    assert lg.werkdagen_tussen_tijden(tijd(1, 6), tijd(3, 6), {dt.date(2027, 3, 2)}) == pytest.approx(1)
    assert lg.werkdagen_tussen_tijden(tijd(3), tijd(1)) == 0
    # Ook een korte dag in de laatste weken van het jaar is één werkdag
    assert lg.werkdagen_tussen_tijden(dt.datetime(2026, 12, 28), dt.datetime(2026, 12, 29)) == pytest.approx(1)


# ---------------- Capaciteit ----------------
def test_capaciteit_huidige_week_vrije_dag_en_zonder_reserve():
    capa = lg.bereken_capaciteit(WEKEN, {dt.date(2027, 3, 8)}, [], WO, PLAATSEN)
    assert set(capa) == {"DR004", "DR0042"}
    assert capa["DR004"] == {"2027-09": 36, "2027-10": 48, "2027-11": 60, "2027-12": 60}


def test_capaciteit_storing_telt_alleen_op_resterende_werkdagen():
    # Stil van maandag t/m donderdag: alleen woensdag en donderdag tellen nog, vrijdag blijft over
    capa = lg.bereken_capaciteit(WEKEN, set(), [stil("DR004", tijd(1), tijd(5))], WO, PLAATSEN)
    assert capa["DR004"]["2027-09"] == pytest.approx(12, abs=0.3)
    # Storing op een vrije dag kost niets extra
    maandag = {dt.date(2027, 3, 8)}
    capa = lg.bereken_capaciteit(WEKEN, maandag, [stil("DR004", tijd(8), tijd(9))], WO, PLAATSEN)
    assert capa["DR004"]["2027-10"] == pytest.approx(48)


def test_capaciteit_een_van_twee_machines_en_melding():
    een = stil("DR0042", tijd(8), tijd(15), ["Sprint 65-2"], "Onderhoud")
    assert lg.bereken_capaciteit(WEKEN, set(), [een], WO, PLAATSEN)["DR0042"]["2027-10"] == pytest.approx(60)
    melding = stil("DR004", tijd(8), tijd(15), soort="Melding")
    assert lg.bereken_capaciteit(WEKEN, set(), [melding], WO, PLAATSEN)["DR004"]["2027-10"] == 60


def test_capaciteit_halve_uren_in_de_laatste_twee_weken_van_het_jaar():
    weken = ["2026-51", "2026-52", "2026-53", "2027-01"]
    capa = lg.bereken_capaciteit(weken, {dt.date(2026, 12, 25)}, [], dt.date(2026, 12, 14), PLAATSEN)
    assert capa["DR004"] == {"2026-51": 60, "2026-52": 24, "2026-53": 30, "2027-01": 60}


# ---------------- Planning ----------------
def test_gepland_achterstand_gereed_en_samengevoegde_plaats():
    regels = lg.open_regels([
        regel("1", "DR004", "2027-02", 5), regel("2", "DR004", "2027-09", 7),
        regel("3", "DR004", "2027-08", 9, status.GEREED), regel("4", "DR004", "2027-10", 9, status.GEREED),
        regel("5", "DR0041", "2027-10", 4), regel("6", "DR004", "2028-50", 3), regel("7", "DR004", "", 3),
        regel("8", "DR004", "2027-10", float("nan")),
    ])
    assert lg.bereken_gepland(regels, WEKEN) == {"DR004": {"2027-09": 12.0}, "DR0042": {"2027-10": 4.0}}


def wip(planning, routes=(), gestart=(), vandaag=WO):
    return list(lg.bereken_wip_gepland(planning, routes, set(gestart), WEKEN, (), vandaag).values())


def test_wip_van_eerste_start_tot_laatste_stap():
    planning = [regel("1", "DR004", "2027-10"), regel("1", "WAS001", "2027-12")]
    assert wip(planning) == [0, 1, 1, 1]
    assert wip(planning, gestart=["1"]) == [1, 1, 1, 1]
    # Draaien al uit de weekbezetting verdwenen: de order is al op de vloer
    route = [{"po": "2/001", "ops": [{"plaats": "DR004", "start": "2027-02-01"}, {"plaats": "VT003", "start": ""}]}]
    assert wip([regel("2/001", "VT003", "2027-11")], route) == [1, 1, 1, 0]


def test_wip_telt_alleen_open_verspaningsorders():
    assert wip([regel("1", "WAS001", "2027-09"), regel("2", "ASS01", "2027-09")], gestart=["1", "2"]) == [0] * 4
    assert wip([regel("1", "DR004", "2027-09", app_status=status.GEREED)], gestart=["1"]) == [0] * 4
    # Twee stappen van dezelfde order (/010 en /020) zijn één order
    assert wip([regel("1/010", "DR004", "2027-09"), regel("1/020", "VT003", "2027-09")]) == [1, 0, 0, 0]


def test_wip_vertanden_telt_tot_en_met_het_vertanden():
    planning = [regel("1", "DR004", "2027-09"), regel("1", "VT003", "2027-10"), regel("1", "WAS001", "2027-12"),
                regel("2", "DR004", "2027-09"), regel("3", "VT005", "2027-09")]  # VT005 is geen groep Vertanden
    tel = list(lg.bereken_wip_gepland(planning, (), set(), WEKEN, (), WO, groep="D").values())
    assert tel == [1, 1, 0, 0] if WEKEN[0] == "2027-09" else sum(tel) == 2


def test_wip_achterstand_in_eerste_week_waarin_gewerkt_wordt():
    planning = [regel("1", "DR004", "2027-03")]
    assert wip(planning) == [1, 0, 0, 0]
    assert wip(planning, vandaag=dt.date(2027, 3, 7)) == [0, 1, 0, 0]  # zondag


# ---------------- Normen ----------------
def test_norm_is_mediaan_of_none():
    assert lg.maak_norm([1, 9, 2], "b") == {"dagen": 2.0, "aantal": 3, "bron": "b"}
    assert lg.maak_norm([], "b") is None


def inkoop(nr, besteld, ontvangen=None):
    return {"productienummer": nr, "inkoop_besteld": besteld, "ontvangen": ontvangen}


def test_norm_invoer_alleen_met_echte_inkoop():
    regels = [inkoop("1", "2027-03-03"), inkoop("2/001", "2027-03-02"), inkoop("3", None), inkoop("4", "2027-03-05")]
    norm = lg.norm_invoer(regels, {"1": tijd(1), "3": tijd(1)}, {"1": dt.datetime(2027, 1, 1), "2": tijd(2)})
    assert (norm["dagen"], norm["aantal"]) == (1.0, 2)  # 1: 2 dagen, 2: 0 dagen; 4 heeft geen startdatum
    assert lg.norm_invoer([], {"1": tijd(1)}, {}) is None


def test_norm_materiaal_alleen_echt_ontvangen():
    regels = [
        inkoop("1", "2027-03-01", "2027-03-03"), inkoop("2", "2027-03-01"),
        inkoop("3", "2027-03-01", "2027-06-01"), inkoop("4", "2027-03-03", "2027-03-01"),
    ]
    norm = lg.norm_materiaal(regels, vandaag=dt.date(2027, 3, 10))
    assert (norm["dagen"], norm["aantal"]) == (2.0, 1)


def test_normen_uitbesteding_vanaf_de_laatste_bewerking():
    def ub(nr, tekst, ontvangen, open_=False):
        return {"productienummer": nr, "omschrijving": tekst, "ontvangen": ontvangen, "open": open_}

    boekingen = {c: {"DR004": {"uren": 5, "eerste": dt.date(2027, 3, 1), "laatste": dt.date(2027, 3, 1)}} for c in "xy"}
    normen = lg.normen_uitbesteding([
        ub("1/001", "Inductie harden", "2027-03-05"), ub("2", "Inductie harden", "2027-03-09"),
        ub("1", "Verzinken", None, True), ub("1", "Verzinken", "2027-05-01"),  # open, en na vandaag
        ub("9", "Inzetharden", "2027-03-05"),  # niet gekoppeld
    ], {"1": "x", "2": "y"}, boekingen, vandaag=dt.date(2027, 4, 1))
    assert normen == {"Inductie harden": {"dagen": 5, "aantal": 2, "bron": lg.BRON_UITBESTEDING}}
    assert lg.normen_uitbesteding([], None, {}) == {}


STARTS = [
    run("1/010", "DR004", "01T06:00", "01T12:00"), run("1/010", "DR004", "01T13:00", "02T06:00"),
    run("1/020", "VT003", "04T06:00", "05T06:00"),
]


def test_wachten_van_laatste_stop_tot_eerste_start():
    normen = lg.normen_wachten(STARTS, {("1", "DR004")})
    assert set(normen) == {(DRAAIEN, VERTANDEN)}
    assert normen[(DRAAIEN, VERTANDEN)] == {"dagen": 2.0, "aantal": 1, "bron": lg.BRON_WACHTEN}


def test_wachten_alleen_als_vorige_klaar_is():
    assert lg.normen_wachten(STARTS, set()) == {}
    loopt = [run("1", "DR004", "01T06:00", None), run("1", "VT003", "04T06:00", None)]
    assert lg.normen_wachten(loopt, {("1", "DR004")}) == {}


def test_wachten_telt_niet_als_er_een_stap_tussen_zat():
    starts = [run("1", "DR004", "01T06:00", "02T06:00"), run("1", "WAS001", "09T06:00", "09T08:00")]
    route = [{"po": "1", "ops": [{"plaats": "DR004", "start": "2027-03-01"}, {"plaats": "VT003", "start": "2027-03-04"},
                                {"plaats": "WAS001", "start": "2027-03-08"}]}]
    assert lg.normen_wachten(starts, {("1", "DR004")}, route) == {}
    assert (DRAAIEN, WASSEN) in lg.normen_wachten(starts, {("1", "DR004")})


def test_wachten_bij_overlap_is_nul():
    starts = [run("1", "DR004", "01T06:00", "03T06:00"), run("1", "VT003", "02T06:00", "04T06:00")]
    assert lg.normen_wachten(starts, {("1", "DR004")})[(DRAAIEN, VERTANDEN)]["dagen"] == 0


def test_wachten_uit_geproduceerde_uren():
    def u(nr, plaats, dag):
        return {"calculatienummer": nr, "bewerkingsplaats": plaats, "datum": f"{dag:02d}-03-2027"}

    normen = lg.normen_wachten_uren([
        u("1", "DR004", 1), u("1", "DR004", 2), u("1", "VT003", 9), u("1", "WAS001", 10),  # 3 t/m 8 maart ertussen
        u("2", "WAS001", 3), u("2", "VT003", 3), u("2", "ASS01", 4), u("", "DR004", 1), u("3", "DR004", 5),
    ], {dt.date(2027, 3, 8)})
    assert set(normen) == {(DRAAIEN, VERTANDEN), (VERTANDEN, WASSEN)}
    assert normen[(DRAAIEN, VERTANDEN)] == {"dagen": 3, "aantal": 1, "bron": lg.BRON_UREN}
    assert (normen[(VERTANDEN, WASSEN)]["dagen"], normen[(VERTANDEN, WASSEN)]["aantal"]) == (0, 2)
    assert lg.normen_wachten_uren(None) == {}


def test_meting_uit_de_app_gaat_voor_op_geproduceerde_uren(nep):
    nep.tabellen["gegevens"].append({"naam": "geproduceerd", "bijgewerkt": "", "data": [
        {"calculatienummer": "1", "bewerkingsplaats": p, "datum": d}
        for p, d in (("DR004", "01-02-2027"), ("VT003", "19-02-2027"), ("WAS001", "22-02-2027"))]})
    wachten = lg.verzamel(WO)["normen"]["wachten"]
    assert wachten[(DRAAIEN, VERTANDEN)]["bron"] == lg.BRON_WACHTEN
    assert wachten[(VERTANDEN, WASSEN)]["bron"] == lg.BRON_UREN


# ---------------- Ophalen (nagebootste database) ----------------
@pytest.fixture
def nep(monkeypatch):
    """Nagebootste database; telt per tabel hoe vaak hij wordt opgehaald."""
    planning = [dict(regel("1", "DR004", "2027-09", 20), artikel="VB1", seriegrootte=10),
                dict(regel("1", "VT003", "2027-10", 8), artikel="VB1", seriegrootte=10)]
    db = NepSupabase({
        "gegevens": [{"naam": "weekbezetting", "data": planning, "bijgewerkt": ""}],
        "order_starts": [dict(s, id=i) for i, s in enumerate(STARTS)],
        "afkeur_registraties": [
            {"id": 1, "productieordernr": "1/010", "bewerkingsplaats": "DR004", "gereed": True}],
        "vrije_dagen": [{"datum": "2027-03-08", "omschrijving": "Verzonnen"}],
        "orderhistorie": [{"productienummer": "9", "inproductiedatum": "2027-03-01", "productie_gereed": "2027-03-20"}],
        "inkoop_levertijden": [inkoop("9", "2027-03-01", "2027-03-02")],
    })
    db.keren = []
    echt = db.table

    def table(naam):
        if naam in db.stuk:
            raise RuntimeError("niet bereikbaar")
        db.keren.append(naam)
        return echt(naam)

    db.stuk = set()
    db.table = table
    monkeypatch.setattr(st, "session_state", type("Sessie", (dict,), {"supabase": db})())
    return db


def test_verzamel_geeft_de_afgesproken_vorm(nep):
    invoer = lg.verzamel(WO)
    assert set(invoer) == {"vandaag", "vrije_dagen", "weken", "capaciteit", "gepland", "machines", "wip_gepland",
                           "wip_max", "wip_vertanden_gepland", "wip_vertanden_max", "normen", "waarschuwingen", "tekort"}
    assert len(invoer["weken"]) == 26 and invoer["vrije_dagen"] == {dt.date(2027, 3, 8)}
    assert invoer["gepland"] == {"VT003": {"2027-10": 8.0}}  # draaien is gereed gemeld
    assert "DR003" not in invoer["capaciteit"] and "CONT01" not in invoer["capaciteit"]
    assert invoer["machines"]["DR0042"] == 2 and invoer["machines"]["DR004"] == 1
    assert list(invoer["wip_gepland"].values())[:3] == [1, 1, 0]
    assert (invoer["wip_max"], invoer["wip_vertanden_max"]) == (55, 25)  # nog niets opgeslagen
    normen = invoer["normen"]
    assert normen["invoer"]["dagen"] == 0 and normen["materiaal"]["dagen"] == 1
    assert normen["wachten"][(DRAAIEN, VERTANDEN)]["aantal"] == 1
    # Geen gegevens = geen norm; 'Productie gereed' is een geplande datum en levert dus geen norm op
    assert normen["einde"]["dagen"] == 1 and normen["uitbesteding"] == {}


def test_verzamel_haalt_elke_tabel_een_keer_op(nep):
    lg.verzamel(WO)
    lg.verzamel(WO)
    for tabel in ("order_starts", "afkeur_registraties", "orderhistorie", "inkoop_levertijden", "uitbesteding",
                  "invoerdatums", "vrije_dagen", "storingen", "order_verplaatsingen"):
        assert nep.keren.count(tabel) == 1, tabel


def test_verzamel_past_op_de_berekening(nep):
    uitkomst = levertijd.bereken([], lg.verzamel(WO))
    assert uitkomst["bezetting"]["VT003"]["2027-10"] == {"capaciteit": 48.0, "gepland": 8.0, "nieuw": 0}


@pytest.mark.parametrize("tabel, norm", [("inkoop_levertijden", "invoer"), ("inkoop_levertijden", "materiaal"),
                                         ("orderhistorie", "invoer")])
def test_bron_niet_bereikbaar_geeft_geen_norm(nep, tabel, norm):
    nep.stuk = {tabel, "uitbesteding"}
    normen = lg.verzamel(WO)["normen"]
    assert normen[norm] is None and normen["uitbesteding"] == {}


def test_fout_bij_ophalen_wordt_niet_onthouden(nep):
    nep.stuk = {"inkoop_levertijden"}
    assert lg.verzamel(WO)["normen"]["materiaal"] is None
    nep.stuk = set()
    assert lg.verzamel(WO)["normen"]["materiaal"]["aantal"] == 1


@pytest.mark.parametrize("tabel, naam", [
    ("storingen", "storingen"), ("afkeur_registraties", "gereed gemelde"), ("vrije_dagen", "vrije dagen")])
def test_ontbrekende_bron_geeft_waarschuwing(nep, tabel, naam):
    assert lg.verzamel(WO)["waarschuwingen"] == []
    status._haal_tabel_uit_supabase.clear()
    lg._vrije_dagen.clear()
    nep.stuk = {tabel}
    waarschuwingen = lg.verzamel(WO)["waarschuwingen"]
    assert len(waarschuwingen) == 1 and naam in waarschuwingen[0]


def test_tekort_alleen_onder_het_minimum():
    def v(artikel, voorraad, minimum):
        return {"artikelnummer": artikel, "voorraad": voorraad, "minimum": minimum}

    rijen = [v("A", 50, 100), v("B", "-20", "100"), v("C", 100, 100), v("D", 0, 0), v("E", None, 10)]
    assert lg.bereken_tekort(rijen) == {"A": 0.5, "B": 1.2}
    assert lg.bereken_tekort(None) == {}


def test_zonder_weekbezetting_geen_lege_planning(nep):
    nep.tabellen["gegevens"] = []
    with pytest.raises(RuntimeError, match="weekbezetting"):
        lg.verzamel(WO)


def test_wip_max_bewaren_en_lezen(nep):
    assert lg.lees_wip_max() == (lg.WIP_MAX_BEGIN, lg.WIP_VERTANDEN_BEGIN)
    lg.bewaar_wip_max(7, 3)
    assert lg.lees_wip_max() == (7, 3)
    lg.bewaar_wip_max(None, None)  # leeg opgeslagen = geen grens, niet terug naar het begingetal
    assert lg.lees_wip_max() == (None, None)
    for fout in (0, -1, 2.5, True, "7"):
        with pytest.raises(ValueError):
            lg.bewaar_wip_max(fout, None)
        with pytest.raises(ValueError):
            lg.bewaar_wip_max(None, fout)


def test_ophalen_in_stukken_van_1000(monkeypatch):
    class Tabel:
        stukken = []

        def select(self, *_):
            return self

        order = select

        def range(self, van, tot):
            self.stukken.append((van, tot))
            self.data = list(range(2300))[van:tot + 1]
            return self

        def execute(self):
            return self

    db = type("Db", (), {"table": lambda self, naam: Tabel()})()
    monkeypatch.setattr(st, "session_state", type("Sessie", (dict,), {"supabase": db})())
    assert lg._haal_stukken("x", "a", "a") == list(range(2300))
    assert Tabel.stukken == [(0, 999), (1000, 1999), (2000, 2999)]
