# Wekelijks onderhoud: rekenregels (utils/onderhoud.py), melding (utils/onderhoud_melding.py)
# en een rooktest van de pagina. Alles met voorbeelddata, nooit de echte database.
from datetime import date
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from data.onderhoud import ONDERHOUD_MACHINES, punten_van
from tests.nep_supabase import NepSupabase
from utils import onderhoud_melding
from utils.onderhoud import (
    controleer_invulling,
    laatste_controle,
    machine_kleur,
    melding_tekst,
    oranje_melding_nodig,
    rood_herinnering_nodig,
    week_code,
)

PAGINA = str(Path(__file__).resolve().parent.parent / "paginas" / "onderhoud.py")
PUNTEN = punten_van("frezen")
ALLES = {p[0] for p in PUNTEN}
VANDAAG = date(2026, 12, 4)


def test_week_code():
    assert week_code(date(2026, 12, 4)) == "2026-W49"
    assert week_code(date(2027, 1, 1)) == "2026-W53"


def test_machinelijst_uniek_en_met_nieuwe_punten():
    namen = [m[2] for m in ONDERHOUD_MACHINES]
    assert len(namen) == len(set(namen)) == 18
    sleutels = {p[0] for p in punten_van("draaien")}
    assert {"ladekast", "handgereedschap", "koelvloeistof", "hydrauliek"} <= sleutels


def test_sprints_hebben_spanen_linkerdeur():
    for sprint in ("Sprint 50", "Sprint 65-1", "Sprint 65-2", "Sprint 65-3"):
        assert "spanen_linkerdeur" in {p[0] for p in punten_van("draaien", sprint)}
    assert "spanen_linkerdeur" not in {p[0] for p in punten_van("draaien", "CTX400")}
    lekkage = next(p for p in punten_van("frezen") if p[0] == "lekkages")
    assert "perslucht" in lekkage[2]


def test_invulling_alles_goed():
    assert controleer_invulling(PUNTEN, ALLES, 6.5, 80, "groen", "", "Jan") is None


def test_invulling_waarden_verplicht():
    assert "koelvloeistof" in controleer_invulling(PUNTEN, ALLES, 0, 80, "groen", "", "Jan")
    assert "koelvloeistof" in controleer_invulling(PUNTEN, ALLES, 16, 80, "groen", "", "Jan")
    assert "hydrauliek" in controleer_invulling(PUNTEN, ALLES, 6.5, 0, "groen", "", "Jan")
    assert controleer_invulling(PUNTEN, ALLES, 15, 100, "groen", "", "Jan") is None


def test_groen_alleen_als_alles_afgevinkt():
    fout = controleer_invulling(PUNTEN, ALLES - {"ladekast"}, 6.5, 80, "groen", "", "Jan")
    assert "Ladekast" in fout
    # oranje mag met open punten, maar dan met uitleg
    assert controleer_invulling(PUNTEN, ALLES - {"ladekast"}, 6.5, 80, "oranje", "", "Jan")
    assert controleer_invulling(PUNTEN, ALLES - {"ladekast"}, 6.5, 80, "oranje", "la klemt", "Jan") is None


def test_kleur_laatste_controle_en_opgeloste_storing():
    controles = [
        {"id": 1, "machine": "P60", "status": "oranje", "ingevuld_op": "2026-11-27T08:00:00+00:00"},
        {"id": 2, "machine": "P60", "status": "rood", "storing_id": 9, "ingevuld_op": "2026-12-04T08:00:00+00:00"},
    ]
    laatste = laatste_controle(controles, "P60")
    assert laatste["id"] == 2
    assert machine_kleur(laatste, {"9": {"status": "Open"}}) == "rood"
    assert machine_kleur(laatste, {"9": {"status": "Opgelost"}}) == "groen"
    assert machine_kleur(None, {}) is None


def test_melding_regels():
    rood = {"status": "rood", "storing_id": 9}
    assert rood_herinnering_nodig(rood, {}, VANDAAG)
    assert not rood_herinnering_nodig(dict(rood, laatste_mail_op="2026-12-04"), {}, VANDAAG)
    assert rood_herinnering_nodig(dict(rood, laatste_mail_op="2026-12-03"), {}, VANDAAG)
    assert not rood_herinnering_nodig(dict(rood, monteur_ingezet_op="x"), {}, VANDAAG)
    assert not rood_herinnering_nodig(rood, {"9": {"status": "In behandeling"}}, VANDAAG)
    assert oranje_melding_nodig({"status": "oranje"})
    assert not oranje_melding_nodig({"status": "oranje", "laatste_mail_op": "2026-12-01"})
    titel, tekst, prio, labels = melding_tekst({"status": "rood", "machine": "P60", "toelichting": "lekt"})
    assert titel.startswith("ROOD") and "Monteur ingezet" in tekst and "lekt" in tekst
    assert prio == 5 and labels == ["rotating_light"]
    assert melding_tekst({"status": "oranje", "machine": "P90"})[2:] == (3, ["warning"])


@pytest.mark.usefixtures("ntfy_aan")
def test_dagelijkse_herinnering_alleen_laatste_rode_controle(monkeypatch):
    verstuurd = []
    monkeypatch.setattr(onderhoud_melding, "verstuur_melding", lambda _i, titel, *_a: verstuurd.append(titel))
    db = NepSupabase({
        "onderhoud_controles": [
            # P60: rood, maar daarna groen -> geen melding
            {"id": 1, "machine": "P60", "status": "rood", "ingevuld_op": "2026-12-01T08:00:00+00:00"},
            {"id": 2, "machine": "P60", "status": "groen", "ingevuld_op": "2026-12-02T08:00:00+00:00"},
            # P90: rood, geen monteur -> melding
            {"id": 3, "machine": "P90", "status": "rood", "ingevuld_op": "2026-12-02T08:00:00+00:00",
             "laatste_mail_op": "2026-12-03"},
        ],
        "storingen": [],
    })
    instellingen = {"NTFY_KANAAL_ONDERHOUD": "voorbeeld-kanaal-123"}
    aantal, fouten = onderhoud_melding.dagelijkse_herinneringen(db, instellingen, VANDAAG)
    assert (aantal, fouten) == (1, [])
    assert verstuurd == ["ROOD: P90 staat stil, monteur nodig"]
    # zonder kanaal gebeurt er niets
    assert onderhoud_melding.dagelijkse_herinneringen(db, {}, VANDAAG) == (0, [])


def _start(db):
    at = AppTest.from_file(PAGINA, default_timeout=30)
    at.session_state["supabase"] = db
    return at.run()


def test_pagina_afvinklijst_en_monteur_ingezet():
    db = NepSupabase({
        "onderhoud_controles": [
            {"id": 5, "week": "2026-W49", "bewerkingsplaats": "VT003", "machine": "P60", "status": "rood",
             "toelichting": "Hydrauliek lekt", "ingevuld_door": "Jan", "storing_id": 9, "fotos": [],
             "ingevuld_op": "2026-12-04T07:00:00+00:00"},
        ],
        "onderhoud_verantwoordelijken": [{"machine": "P60", "verantwoordelijke": "Jan"}],
        "storingen": [{"id": 9, "status": "Open"}],
    })
    at = _start(db)
    assert not at.exception
    assert any("Aandacht nodig (1)" in s.value for s in at.subheader)

    # Klik op een machine: de afvinklijst opent (Sprint: met spanen linkerdeur).
    # Zonder hydrauliekniveau kan niet worden opgeslagen; daarna wel.
    at.button(key="mk_geen_Sprint_50").click().run()
    assert not at.exception
    assert at.checkbox(key="wo_p_ladekast") and at.checkbox(key="wo_p_spanen_linkerdeur")
    for box in at.checkbox:
        box.check()
    at.number_input(key="wo_koel").set_value(6.5)
    at.radio(key="wo_status").set_value("groen")
    at.text_input(key="wo_door").set_value("Piet")
    at.button(key="wo_opslaan").click().run()
    assert any("hydrauliek" in e.value for e in at.error)
    assert len(db.tabellen["onderhoud_controles"]) == 1  # niets opgeslagen
    at.number_input(key="wo_hydr").set_value(80)
    at.button(key="wo_opslaan").click().run()
    assert not at.exception
    nieuw = db.tabellen["onderhoud_controles"][-1]
    assert (nieuw["machine"], nieuw["status"], nieuw["koelvloeistof_procent"], nieuw["hydrauliek_procent"]) == (
        "Sprint 50", "groen", 6.5, 80)
    assert "spanen_linkerdeur" in nieuw["afgevinkt"]

    # Monteur ingezet bij de rode machine
    at = _start(db)
    at.text_input(key="mi_naam_5").set_value("Kees")
    at.button(key="mi_knop_5").click().run()
    assert not at.exception
    assert ("onderhoud_monteur_ingezet", {"p_controle": 5, "p_naam": "Kees"}) in db.aanroepen
