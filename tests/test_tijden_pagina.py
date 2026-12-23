# Rooktest van de pagina Tijdsanalyse en de teller op het Dashboard (nep-database).
import datetime as dt
from pathlib import Path

from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase

MAP = Path(__file__).resolve().parent.parent
TIJDEN = str(MAP / "paginas" / "tijden.py")
START = str(MAP / "paginas" / "stellingen.py")  # Dashboard (plattegrond)
NU = dt.datetime.now(dt.timezone.utc)


def _reg(dagen_geleden, instel, artikel="VB-1001", plan=60):
    return {
        "productieordernr": "PO-1", "artikelnummer": artikel, "machine": "DR004",
        "bewerkingsplaats": "DR004", "operator": "Operator X", "insteller": "Insteller A",
        "insteltijd_min": instel, "cyclustijd_sec": None, "geplande_insteltijd_min": plan,
        "geplande_cyclustijd_sec": None,
        "aangemaakt_op": (NU - dt.timedelta(days=dagen_geleden)).isoformat(),
    }


def _db():
    return NepSupabase({
        "afkeur_registraties": [
            _reg(1, 90), _reg(100, 60),          # nieuw, +50%: Bemet aanpassen
            _reg(60, 62, artikel="VB-2002"),     # oud, binnen de marge
        ],
        "bemet_aanpassingen": [],
    })


def _pagina(db):
    at = AppTest.from_file(TIJDEN, default_timeout=60)
    at.session_state["supabase"] = db
    at.session_state["is_beheerder"] = True
    at.session_state["gebruiker"] = "beheerder@voorbeeld.nl"
    return at.run()


def test_pagina_per_artikel_met_bemet_signaal_en_aangepast():
    db = _db()
    at = _pagina(db)
    assert not at.exception
    koppen = [k.value for k in at.subheader]
    assert koppen == ["Laatste 3 orders", "Alle artikelnummers"]
    assert [b.label for b in at.button].count("Bekijk historie") == 3  # kaartjes laatste orders
    # Bemet: één openklapkaartje bovenaan
    assert at.expander[0].label == "**Aanpassen in Bemet – 1 artikel**"
    # Kaartjes: 1 voor Bemet aanpassen en 2 artikelen (laatst gemaakt eerst, VB-1001 rood)
    openen = [b.key for b in at.button if b.label == "Openen"]
    assert openen == ["tb_rood_b0", "tb_rood_a0", "tb_groen_a1"]

    at.button(key="tb_rood_b0").click().run()  # venster openen
    at.button(key="venster_instel_VB-1001_DR004").click().run()
    assert not at.exception
    rij = db.tabellen["bemet_aanpassingen"][0]
    assert (rij["artikelnummer"], rij["soort"], rij["oude_tijd"]) == ("VB-1001", "instel", 60)


def test_opgeslagen_aanpassing_is_direct_zichtbaar():
    # De onthouden gegevens moeten na het opslaan meteen opnieuw worden opgehaald
    from utils import tijden_opslag

    db = _db()
    assert tijden_opslag.laad_aanpassingen(db, "cache@voorbeeld.nl") == []
    tijden_opslag.bewaar_aangepast(db, "VB-1001", "DR004", "instel", 60, 75)
    assert len(tijden_opslag.laad_aanpassingen(db, "cache@voorbeeld.nl")) == 1


def test_venster_toont_3_nieuwste_en_rest_uitgeklapt():
    db = NepSupabase({
        "afkeur_registraties": [_reg(d, 61, artikel="VB-3003") for d in (1, 2, 3, 4, 5)],
        "bemet_aanpassingen": [],
    })
    at = _pagina(db)
    at.button(key="tb_groen_a0").click().run()  # venster openen
    assert not at.exception
    assert [e.label for e in at.expander if e.label.startswith("Oudere")] == ["Oudere registraties (2)"]


def test_3_artikelen_zichtbaar_rest_uitklapbaar_en_bij_zoeken_alles():
    db = NepSupabase({
        "afkeur_registraties": [_reg(d, 61, artikel=f"VB-{d}") for d in range(1, 6)],
        "bemet_aanpassingen": [],
    })
    at = _pagina(db)
    assert not at.exception
    assert [e.label for e in at.expander if e.label.startswith("Meer")] == ["Meer artikelen (2)"]
    assert [b.key for b in at.button if b.label == "Openen"] == [f"tb_groen_a{i}" for i in range(5)]
    # Filter gekozen (zoals bij zoeken): alles direct, geen uitklapregel
    at.selectbox[0].set_value("Alles").run()
    assert not at.exception
    assert not [e for e in at.expander if e.label.startswith("Meer")]
    assert len([b for b in at.button if b.label == "Openen"]) == 5


def test_alleen_beheerder():
    at = AppTest.from_file(TIJDEN, default_timeout=30)
    at.session_state["is_beheerder"] = False
    at.run()
    assert at.error[0].value == "Deze pagina is alleen voor de beheerder."


def test_teller_op_dashboard_voor_beheerder():
    at = AppTest.from_file(START, default_timeout=30)
    at.session_state["supabase"] = _db()
    at.session_state["is_beheerder"] = True
    at.session_state["gebruiker"] = "beheerder@voorbeeld.nl"
    at.session_state["mag_stoppen"] = True
    at.run()
    assert not at.exception
    assert "1 artikel: tijden in Bemet aanpassen" in at.button(key="bemet_aanpassen").label


def test_geen_teller_voor_collega():
    at = AppTest.from_file(START, default_timeout=30)
    at.session_state["supabase"] = _db()
    at.session_state["is_beheerder"] = False
    at.session_state["mag_stoppen"] = True
    at.run()
    assert not at.exception
    assert not [b for b in at.button if b.key == "bemet_aanpassen"]


def test_pushmelding_na_registratie(monkeypatch):
    from utils import tijden_opslag

    verstuurd = []
    monkeypatch.delenv("NTFY_UIT", raising=False)
    monkeypatch.setattr(tijden_opslag, "verstuur_melding", lambda _p, titel, tekst, **_k: verstuurd.append(titel))
    geheim = {"NTFY_KANAAL_TIJDEN": "voorbeeld-kanaal-123"}
    # Nieuwste registratie +50%: melding
    assert tijden_opslag.melding_na_registratie(_db(), geheim, "VB-1001", [])
    assert verstuurd == ["Bemet aanpassen: VB-1001 (DR004)"]
    # Binnen de marge: geen melding
    assert not tijden_opslag.melding_na_registratie(_db(), geheim, "VB-2002", [])
    # Zonder kanaal in de secrets: geen melding
    assert not tijden_opslag.melding_na_registratie(_db(), {}, "VB-1001", [])
    assert len(verstuurd) == 1
