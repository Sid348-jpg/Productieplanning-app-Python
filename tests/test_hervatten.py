# Tests voor utils/hervatten.py en de verplaatsingen/gereedmeldingen in utils/status.py.
import datetime as dt

from utils.hervatten import hervat_starttijd, run_machine, te_hervatten
from utils.status import gereed_regels_van, verplaatsing_kaart, verplaatste_plaats


def run(id_, order, plaats, start, stop="2026-11-30T10:00:00+00:00", machine=None):
    return {
        "id": id_,
        "productieordernr": order,
        "bewerkingsplaats": plaats,
        "machine": machine,
        "gestart_op": start,
        "gestopt_op": stop,
    }


# ---------- Welke orders hervatten ----------

def test_gestopte_run_kan_hervat_worden():
    gestopt = [run(1, "100", "DR004", "2026-11-30T08:00:00+00:00")]
    assert [r["id"] for r in te_hervatten(gestopt, gestopt, [])] == [1]


def test_gereed_gemelde_bewerking_valt_af():
    gestopt = [run(1, "100", "DR004", "2026-11-30T08:00:00+00:00")]
    gereed = [{"productieordernr": "100/001", "bewerkingsplaats": "dr004"}]
    assert te_hervatten(gestopt, gestopt, gereed) == []


def test_al_opnieuw_gestart_valt_af():
    gestopt = [run(1, "100", "DR004", "2026-11-30T08:00:00+00:00")]
    later = run(2, "100", "DR004", "2026-11-30T11:00:00+00:00", stop="2026-11-30T12:00:00+00:00")
    assert te_hervatten(gestopt, gestopt + [later], []) == []


def test_loopt_nu_weer_valt_af():
    gestopt = [run(1, "100", "DR004", "2026-11-30T08:00:00+00:00")]
    open_run = run(2, "100", "DR004", "2026-11-29T08:00:00+00:00", stop=None)
    assert te_hervatten(gestopt, gestopt + [open_run], []) == []


def test_andere_bewerking_van_dezelfde_order_telt_niet():
    gestopt = [run(1, "100", "DR004", "2026-11-30T08:00:00+00:00")]
    elders = run(2, "100", "FR003", "2026-11-30T11:00:00+00:00", stop=None)
    assert [r["id"] for r in te_hervatten(gestopt, gestopt + [elders], [])] == [1]


def test_starttijd_hervatten():
    nu = dt.datetime(2026, 11, 30, 14, 0)
    eind = dt.datetime(2026, 11, 30, 12, 0)
    assert hervat_starttijd(eind, nu) == eind
    assert hervat_starttijd(None, nu) == nu
    assert hervat_starttijd(nu + dt.timedelta(hours=1), nu) == nu


def test_machine_van_run():
    assert run_machine(run(1, "100", "DR0042", "x", machine="Sprint 65-2")) == "Sprint 65-2"
    assert run_machine(run(1, "100", "DR004", "x", machine="")) == "DR004"


# ---------- Verplaatsen in de planning ----------

def test_verplaatste_order_hangt_onder_nieuwe_plaats():
    kaart = verplaatsing_kaart([("100", "DR004", "DR005")])
    assert verplaatste_plaats("100/001", "DR004", kaart) == "DR005"
    # Andere order of andere plaats blijft staan
    assert verplaatste_plaats("101", "DR004", kaart) == "DR004"
    assert verplaatste_plaats("100", "FR003", kaart) == "FR003"


def test_verplaatsing_volgt_een_keten():
    kaart = verplaatsing_kaart([("100", "DR004", "DR005"), ("100", "DR005", "DR006")])
    assert verplaatste_plaats("100", "DR004", kaart) == "DR006"


def test_verplaatsing_met_samengevoegde_plaats():
    # DR0041 is samengevoegd met DR0042
    kaart = verplaatsing_kaart([("100", "DR0042", "DR004")])
    assert verplaatste_plaats("100", "DR0041", kaart) == "DR004"


def test_heen_en_terug_geeft_geen_eindeloze_lus():
    kaart = verplaatsing_kaart([("100", "DR004", "DR005"), ("100", "DR005", "DR004")])
    assert verplaatste_plaats("100", "DR004", kaart) in {"DR004", "DR005"}


# ---------- Gereedmelding verwijderen ----------

def test_gereed_regels_van_een_bewerking():
    regels = [
        {"id": 1, "productieordernr": "100", "bewerkingsplaats": "DR004", "gereed": True},
        {"id": 2, "productieordernr": "100", "bewerkingsplaats": "DR004", "gereed": False},
        {"id": 3, "productieordernr": "100", "bewerkingsplaats": "FR003", "gereed": True},
        {"id": 4, "productieordernr": "100/001", "bewerkingsplaats": "dr004 ", "gereed": True},
    ]
    assert [r["id"] for r in gereed_regels_van(regels, "100", "DR004")] == [1, 4]


# ---------- Status in de planning na verplaatsen / gereed verwijderen ----------

def _nep_status(monkeypatch, tabellen):
    import pandas as pd

    import utils.status as status

    planning = [
        {"productienummer": "100", "plaats": "DR004", "week": "2026-49", "uren": 5},
        {"productienummer": "101", "plaats": "DR004", "week": "2026-49", "uren": 3},
    ]
    monkeypatch.setattr(status, "laad_gegevens", lambda naam: (planning, None))
    monkeypatch.setattr(
        status, "_haal_tabel", lambda naam: pd.DataFrame(tabellen.get(naam, []))
    )
    return status.status_per_bewerking()


def test_verplaatst_en_hervat_staat_in_productie_onder_nieuwe_machine(monkeypatch):
    uitkomst = _nep_status(
        monkeypatch,
        {
            "order_verplaatsingen": [
                {"id": 1, "productieordernr": "100", "van_plaats": "DR004", "naar_plaats": "DR005"}
            ],
            "order_starts": [
                run(1, "100", "DR004", "2026-11-30T08:00:00+00:00", machine="DR004"),
                run(2, "100", "DR005", "2026-11-30T12:00:00+00:00", stop=None, machine="DR005"),
            ],
        },
    )
    rij = uitkomst[uitkomst["productienummer"] == "100"].iloc[0]
    assert rij["plaats"] == "DR005"
    assert rij["app_status"] == "🟢 In productie"
    assert uitkomst[uitkomst["productienummer"] == "101"].iloc[0]["plaats"] == "DR004"


def test_zonder_gereedmelding_terug_naar_gestopt_of_gepland(monkeypatch):
    starts = [run(1, "100", "DR004", "2026-11-30T08:00:00+00:00")]
    gereed = [{"productieordernr": "100", "bewerkingsplaats": "DR004", "gereed": True}]
    met = _nep_status(monkeypatch, {"order_starts": starts, "afkeur_registraties": gereed})
    assert set(met["app_status"]) == {"✅ Order Gereed", "🟣 Gepland"}
    zonder = _nep_status(monkeypatch, {"order_starts": starts, "afkeur_registraties": []})
    per_order = dict(zip(zonder["productienummer"], zonder["app_status"]))
    assert per_order == {"100": "🟠 Gestopt", "101": "🟣 Gepland"}


def test_runs_buiten_status_tellen_niet_mee(monkeypatch):
    # Gereedmelding verwijderd met keuze "terug naar Gepland"
    starts = [dict(run(1, "100", "DR004", "2026-11-30T08:00:00+00:00"), buiten_status=True)]
    uitkomst = _nep_status(monkeypatch, {"order_starts": starts})
    per_order = dict(zip(uitkomst["productienummer"], uitkomst["app_status"]))
    assert per_order["100"] == "🟣 Gepland"


def test_runs_van_een_bewerking():
    from utils.status import runs_van

    runs = [
        run(2, "100", "DR004", "2026-11-30T10:00:00+00:00"),
        run(1, "100/001", "dr004", "2026-11-30T08:00:00+00:00"),
        run(3, "100", "FR003", "2026-11-30T09:00:00+00:00"),
    ]
    assert [r["id"] for r in runs_van(runs, "100", "DR004")] == [1, 2]


# ---------- Plekstatus (plattegrond) op de volgende bewerking ----------

def test_plekstatus_op_volgende_niet_gestarte_bewerking(monkeypatch):
    import pandas as pd

    import utils.status as status

    planning = [
        {"productienummer": "200", "plaats": "FR001", "week": "2026-50", "startVolgend": "07-12-2026", "uren": 4},
        {"productienummer": "200", "plaats": "WAS001", "week": "2026-51", "startVolgend": "14-12-2026", "uren": 1},
        {"productienummer": "200", "plaats": "VT002", "week": "2026-51", "startVolgend": "16-12-2026", "uren": 2},
        {"productienummer": "201", "plaats": "DR004", "week": "2026-51", "startVolgend": "14-12-2026", "uren": 2},
    ]
    starts = [run(1, "200", "FR001", "2026-12-07T08:00:00+00:00", stop=None, machine="FR001")]
    plekken = [
        {"po_nummer": "200", "locatie": "GIET-1", "bijgewerkt": "2026-12-08T08:00:00+00:00"},
        {"po_nummer": "201", "locatie": "VSA-01-1", "bijgewerkt": "2026-12-08T08:00:00+00:00"},
    ]
    monkeypatch.setattr(status, "laad_gegevens", lambda naam: (planning, None))
    monkeypatch.setattr(status, "_haal_tabel", lambda naam: pd.DataFrame({"order_starts": starts}.get(naam, [])))
    monkeypatch.setattr(status, "_plaatsingen", lambda: plekken)
    uitkomst = status.status_per_bewerking()
    tekst = dict(zip(zip(uitkomst["productienummer"], uitkomst["plaats"]), uitkomst["app_status_tekst"]))
    # Lopende bewerking houdt In productie; de volgende (WAS001) krijgt de plekstatus, VT002 niet
    assert tekst[("200", "FR001")] == "🟢 In productie"
    assert tekst[("200", "WAS001")] == "Parkeerplaats wassen"
    assert tekst[("200", "VT002")] == status.GEPLAND
    assert tekst[("201", "DR004")] == "Materiaal binnen"
    # app_status zelf blijft Gepland (tellen en filteren blijven gelijk)
    assert set(uitkomst[uitkomst["plaats"] == "WAS001"]["app_status"]) == {status.GEPLAND}
