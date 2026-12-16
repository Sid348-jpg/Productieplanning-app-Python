# Tests voor het afkeurvenster (components/afkeur_popup.py).
# Werkt met een nep-database (tests/nep_supabase.py), nooit met de echte Supabase.
from streamlit.testing.v1 import AppTest

from components.afkeur_popup import controleer_afkeur_regels
from data.afkeur_oorzaken import AFKEUR_OORZAKEN
from tests.nep_supabase import NepSupabase

OORZAKEN_A = AFKEUR_OORZAKEN["A"]


# ---------- Controle van de afkeurregels ----------

def test_lege_regels_tellen_niet_mee():
    fout, regels = controleer_afkeur_regels([(None, None), (None, 0)], OORZAKEN_A)
    assert fout is None and regels == []


def test_ingevulde_regels_worden_bewaard():
    fout, regels = controleer_afkeur_regels(
        [("Markering", 2), (None, None), ("Meetfout", 1)], OORZAKEN_A
    )
    assert fout is None
    assert regels == [{"oorzaak": "Markering", "aantal": 2}, {"oorzaak": "Meetfout", "aantal": 1}]


def test_aantal_zonder_oorzaak_geeft_melding():
    fout, _ = controleer_afkeur_regels([(None, 3)], OORZAKEN_A)
    assert fout == "Kies bij elke afkeurregel een oorzaak."


def test_oorzaak_zonder_aantal_geeft_melding():
    fout, _ = controleer_afkeur_regels([("Markering", None)], OORZAKEN_A)
    assert "Markering" in fout


def test_instellen_machine_maximaal_3_delen_ook_over_meerdere_regels():
    fout, _ = controleer_afkeur_regels(
        [("Instellen machine", 2), ("Instellen machine", 2)], OORZAKEN_A
    )
    assert fout == "Instellen machine: maximaal 3 delen."


# ---------- Het venster zelf ----------

def _pagina():
    # Zoals paginas/planning.py het venster opent en open houdt
    import streamlit as st

    from components.afkeur_popup import AFKEUR, afkeur_popup, open_afkeur
    from components.venster import venster_van_pagina

    if st.session_state.get("open_afkeur"):
        open_afkeur(**st.session_state.pop("open_afkeur"))
    venster = venster_van_pagina({AFKEUR})
    if venster:
        g = venster[1]
        afkeur_popup(
            g["productieordernr"], g["artikelnummer"],
            bewerkingsplaats=g["bewerkingsplaats"], start_machine=g["machine"],
            start_operator=g["operator"], start_gereed=True,
        )


def _start(db, machine):
    import streamlit as st
    st.cache_data.clear()  # namenlijst van een vorige test vergeten
    at = AppTest.from_function(_pagina, default_timeout=30)
    at.session_state["supabase"] = db
    at.session_state["open_afkeur"] = {
        "productieordernr": "500", "artikelnummer": "ART500", "bewerkingsplaats": machine,
        "machine": machine, "operator": "Jan",
    }
    return at.run()


def _machine_groep_a():
    from components.order_actie import MACHINE_INFO, MACHINE_KEUZES
    return next(m for m in MACHINE_KEUZES if MACHINE_INFO[m]["groep"] == "A")


def test_venster_blijft_open_bij_opnieuw_laden_en_slaat_op():
    db = NepSupabase({"afkeur_registraties": [], "order_starts": [{"operator": "Piet"}]})
    machine = _machine_groep_a()
    at = _start(db, machine)
    assert not at.exception

    at.selectbox(key="ap_controle").set_value("Piet")
    at.number_input(key="ap_goed").set_value(100)
    at.text_input(key="ap_instel").set_value("90")
    at.text_input(key="ap_cyclus").set_value("75")
    at.selectbox(key="ap_insteller").set_value("Piet")
    at.selectbox(key=f"ap_oorzaak_{machine}_0").set_value("Markering")
    at.number_input(key=f"ap_aantal_{machine}_0").set_value(2)

    # Tweede oorzaak toevoegen (verstuurt ook de ingevulde waarden)
    at.button(key="ap_regel_erbij").click().run()

    # Hele pagina opnieuw laden (zoals na het kiezen van een meetrapport op een
    # telefoon): het venster is er nog en niets is kwijt
    at.run()
    assert at.number_input(key="ap_goed").value == 100
    assert at.selectbox(key=f"ap_oorzaak_{machine}_0").value == "Markering"
    at.selectbox(key=f"ap_oorzaak_{machine}_1").set_value("Meetfout")
    at.number_input(key=f"ap_aantal_{machine}_1").set_value(1)

    next(b for b in at.button if b.label == "Opslaan").click().run()
    assert not at.exception
    assert not at.error, [e.proto.body for e in at.error]

    rij = db.tabellen["afkeur_registraties"][0]
    assert rij["afkeur_regels"] == [
        {"oorzaak": "Markering", "aantal": 2}, {"oorzaak": "Meetfout", "aantal": 1}
    ]
    assert rij["insteller"] == "Piet"
    assert rij["totaal_afkeur"] == 3 and rij["aantal_goed"] == 100 and rij["gereed"] is True
    # Na opslaan is het venster dicht
    assert "open_venster" not in at.session_state
    assert at.session_state["planning_scroll"] == machine
    assert len(at.selectbox) == 0


def test_annuleren_sluit_het_venster():
    db = NepSupabase({"afkeur_registraties": [], "order_starts": []})
    at = _start(db, _machine_groep_a())
    next(b for b in at.button if b.label == "Annuleren").click().run()
    assert "open_venster" not in at.session_state
    assert len(at.selectbox) == 0
    assert db.tabellen["afkeur_registraties"] == []


def test_zonder_insteller_niet_opslaan():
    db = NepSupabase({"afkeur_registraties": [], "order_starts": [{"operator": "Piet"}]})
    at = _start(db, _machine_groep_a())
    at.selectbox(key="ap_controle").set_value("Piet")
    at.number_input(key="ap_goed").set_value(100)
    at.text_input(key="ap_instel").set_value("90")
    at.text_input(key="ap_cyclus").set_value("75")
    next(b for b in at.button if b.label == "Opslaan").click().run()
    assert [e.proto.body for e in at.error] == ["Kies wie de machine heeft ingesteld (insteller)."]
    assert db.tabellen["afkeur_registraties"] == []


def test_groep_f_eigen_omschrijving_van_de_afkeur():
    from components.order_actie import MACHINE_INFO, MACHINE_KEUZES

    machine = next(m for m in MACHINE_KEUZES if MACHINE_INFO[m]["groep"] == "F")
    db = NepSupabase({"afkeur_registraties": [], "order_starts": [{"operator": "Piet"}]})
    at = _start(db, machine)
    assert not at.exception
    at.selectbox(key="ap_controle").set_value("Piet")
    at.number_input(key="ap_goed").set_value(50)
    at.text_input(key="ap_instel").set_value("10")
    at.text_input(key="ap_cyclus").set_value("30")
    at.selectbox(key="ap_insteller").set_value("Piet")
    at.text_input(key=f"ap_tekst_{machine}_0").set_value("  kras op pakkingsvlak ")
    at.number_input(key=f"ap_aantal_{machine}_0").set_value(2)
    next(b for b in at.button if b.label == "Opslaan").click().run()
    assert not at.exception and not at.error, [e.proto.body for e in at.error]
    rij = db.tabellen["afkeur_registraties"][0]
    assert rij["afkeur_regels"] == [{"oorzaak": "kras op pakkingsvlak", "aantal": 2}]
    assert rij["machinegroep"] == "Overige"


def test_groep_f_aantal_zonder_omschrijving_geeft_melding():
    fout, _ = controleer_afkeur_regels([("  ", 2)], [])
    assert fout == "Omschrijf bij elke afkeurregel wat er mis was."


# ---------- Wassen: kort venster, cyclustijd uitgerekend ----------

def _pagina_wassen():
    import streamlit as st

    from components.afkeur_popup import AFKEUR, gereed_venster, open_afkeur
    from components.venster import venster_van_pagina

    if st.session_state.get("open_afkeur"):
        open_afkeur(**st.session_state.pop("open_afkeur"))
    venster = venster_van_pagina({AFKEUR})
    if venster:
        g = venster[1]
        gereed_venster(
            g["productieordernr"], g["artikelnummer"],
            bewerkingsplaats=g["bewerkingsplaats"], start_machine=g["machine"],
            start_operator=g["operator"], start_gereed=True,
        )


def test_wassen_vraagt_alleen_aantal_en_operator_en_rekent_cyclustijd_uit():
    import streamlit as st
    st.cache_data.clear()
    runs = [  # verzonnen: 2 runs van samen 50 minuten
        {"productieordernr": "500", "bewerkingsplaats": "WAS001", "operator": "Jan",
         "gestart_op": "2026-03-02T08:00:00+00:00", "gestopt_op": "2026-03-02T08:30:00+00:00"},
        {"productieordernr": "500", "bewerkingsplaats": "WAS001", "operator": "Jan",
         "gestart_op": "2026-03-02T10:00:00+00:00", "gestopt_op": "2026-03-02T10:20:00+00:00"},
    ]
    db = NepSupabase({"afkeur_registraties": [], "order_starts": runs})
    at = AppTest.from_function(_pagina_wassen, default_timeout=30)
    at.session_state["supabase"] = db
    at.session_state["open_afkeur"] = {
        "productieordernr": "500", "artikelnummer": "ART500", "bewerkingsplaats": "WAS001",
        "machine": "WAS001", "operator": "Jan",
    }
    at.run()
    assert not at.exception
    # Geen afkeur, insteltijd, cyclustijd of 1e productcontrole
    sleutels = {w.key for w in list(at.text_input) + list(at.selectbox)}
    assert "ap_instel" not in sleutels and "ap_cyclus" not in sleutels and "ap_controle" not in sleutels

    at.number_input(key="ap_goed").set_value(100)
    next(b for b in at.button if b.label == "Opslaan").click().run()
    assert not at.exception
    assert not at.error, [e.proto.body for e in at.error]

    rij = db.tabellen["afkeur_registraties"][0]
    assert rij["operator"] == "Jan" and rij["aantal_goed"] == 100 and rij["gereed"] is True
    assert rij["totaal_afkeur"] == 0 and rij["insteltijd_min"] == 0  # geen insteltijd
    assert rij["cyclustijd_sec"] == 30.0  # 3000 seconden / 100 stuks


def test_wassen_zonder_aantal_geeft_melding():
    import streamlit as st
    st.cache_data.clear()
    db = NepSupabase({"afkeur_registraties": [], "order_starts": []})
    at = AppTest.from_function(_pagina_wassen, default_timeout=30)
    at.session_state["supabase"] = db
    at.session_state["open_afkeur"] = {
        "productieordernr": "500", "artikelnummer": "ART500", "bewerkingsplaats": "WAS002",
        "machine": "WAS002", "operator": "Jan",
    }
    at.run()
    next(b for b in at.button if b.label == "Opslaan").click().run()
    assert at.error and "aantal" in at.error[0].proto.body
    assert db.tabellen["afkeur_registraties"] == []
