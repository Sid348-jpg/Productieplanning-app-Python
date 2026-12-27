# Rooktests: de pagina's laden zonder fouten met kleine voorbeeldgegevens (nep-database).
import io

import pandas as pd
import streamlit as st
from streamlit.testing.v1 import AppTest

from tests.nep_finance_supabase import NepSupabase
from utils.tarief_excel import MACHINE_KOLOMMEN

VOORRAAD = [
    {"artikelnummer": "F.1001", "omschrijving": "As", "voorraad": 10, "kostprijs": 2.5},
    {"artikelnummer": "P.2002", "omschrijving": "Plaat", "voorraad": 1000, "kostprijs": 0.1},
    {"artikelnummer": "S.3003", "omschrijving": "Schroef", "voorraad": -4, "kostprijs": 1},
]

TARIEVEN = {
    "algemeen": {"rente_procent": 5, "prijs_m2_per_jaar": 80, "stroomprijs_kwh": 0.25,
                 "werkweken_per_jaar": 46,
                 "benutting_procent": 80},
    "personeel": [{"naam": "Medewerker 1", "groep": "A", "salaris_4_weken": 3000,
                   "ploegentoeslag_procent": 10, "vakantiegeld_procent": 8,
                   "werkgeverslasten_procent": 30, "productieve_uren_per_jaar": 1500}],
    "machines": {
        "DR004": {"aanschafprijs": 300000, "restwaarde": 30000, "levensduur_jaren": 10,
                  "vloeroppervlak_m2": 30, "vermogen_kw": 15, "belasting_procent": 60,
                  "onderhoud_per_jaar": 9000, "operator_bezetting": 1},
    },
}

GEPRODUCEERD = [{"bewerkingsplaats": "DR004", "jaarWeek": "2026-45", "uren": 40}]


def _rij(naam, data):
    return {"naam": naam, "data": data, "bijgewerkt": "2026-12-01T10:00:00+00:00"}


def _start(pagina, db, toegang=True):
    st.cache_data.clear()  # geen onthouden gegevens uit een vorige test
    at = AppTest.from_file(f"../paginas/finance_{pagina}.py", default_timeout=30)
    at.session_state["supabase"] = db
    at.session_state["heeft_finance_toegang"] = toegang
    return at.run()


def test_uurtarief_met_gegevens():
    db = NepSupabase({
        "finance_gegevens": [_rij("machine_tarieven", TARIEVEN)],
        "gegevens": [_rij("geproduceerd", GEPRODUCEERD)],
    })
    at = _start("uurtarief", db)
    assert not at.exception
    teksten = [m.value for m in at.metric]
    # DR004: WeekCapa 60 × 46 × 80% = 2208 uur
    assert any("€" in t for t in teksten)
    assert not at.warning
    # Loonkosten groep A: € 59.826 ÷ 1.500 uur = € 39,88 (DR004 is groep A)
    assert any("39,88" in str(df.value.values) for df in at.dataframe)


def test_uurtarief_opslaan():
    db = NepSupabase({"finance_gegevens": [_rij("machine_tarieven", TARIEVEN)]})
    at = _start("uurtarief", db)
    at.button[0].click().run()
    assert not at.exception
    bewaard = db.tabellen["finance_gegevens"][0]["data"]
    assert bewaard["machines"]["DR004"]["aanschafprijs"] == 300000
    assert bewaard["algemeen"]["werkweken_per_jaar"] == 46
    assert bewaard["personeel"][0]["salaris_4_weken"] == 3000
    assert bewaard["personeel"][0]["groep"] == "A"
    assert bewaard["algemeen"]["overhead_methode"] == "procent"


def test_uurtarief_zonder_tabel_geeft_melding():
    at = _start("uurtarief", NepSupabase(ontbreekt=["finance_gegevens"]))
    assert not at.exception
    assert any("finance_gegevens" in w.value for w in at.warning)


def test_voorraadwaarde_uit_productieplanning():
    db = NepSupabase({"gegevens": [_rij("voorraad", VOORRAAD)]})
    at = _start("voorraadwaarde", db)
    assert not at.exception
    assert at.metric[0].value == "€ 125"
    at.multiselect[0].set_value(["F"]).run()
    assert at.metric[0].value == "€ 25"


def test_stilstandkosten_met_voorbeeldgegevens():
    from tests.finance_voorbeeld import voorbeeld_database

    at = _start("stilstandkosten", voorbeeld_database())
    assert not at.exception
    assert at.metric[0].value.startswith("€")
    # Kies een ander tarief: de pagina rekent opnieuw zonder fouten
    at.selectbox[1].set_value("machine_tarief").run()
    assert not at.exception


def test_finance_paginas_zonder_toegang_tonen_niets():
    from tests.finance_voorbeeld import voorbeeld_database

    for pagina in ("uurtarief", "voorraadwaarde", "stilstandkosten"):
        at = _start(pagina, voorbeeld_database(), toegang=False)
        assert not at.exception
        assert any("geen toegang" in e.value for e in at.error)
        assert not at.metric and not at.dataframe


OVERHEAD = {
    "kosten": [
        {"categorie": "IT en software", "post": "ERP", "bedrag_per_jaar": 20000,
         "verdeling": "machine"},
        {"categorie": "Inkoop en magazijn", "post": "Stellingen", "bedrag_per_jaar": 5000,
         "verdeling": "materiaal"},
    ],
    "afdelingen": [{"afdeling": "Kantoor", "bedrag_per_jaar": 30000, "verdeling": "machine"}],
    "medewerkers": [],
    "materiaal_per_jaar": 250000,
}


def test_uurtarief_overhead_tab():
    db = NepSupabase({"finance_gegevens": [
        _rij("machine_tarieven", {**TARIEVEN, "overhead": OVERHEAD})]})
    at = _start("uurtarief", db)
    assert not at.exception
    teksten = [m.value for m in at.metric]
    assert "€ 55.000" in teksten  # totaal
    assert "€ 50.000" in teksten  # machine-uren
    assert "€ 5.000" in teksten  # materiaal
    assert any("2,0%" in c.value for c in at.caption)  # 5.000 ÷ 250.000


def test_uurtarief_overhead_overnemen():
    db = NepSupabase({"finance_gegevens": [
        _rij("machine_tarieven", {**TARIEVEN, "overhead": OVERHEAD})]})
    at = _start("uurtarief", db)
    knop = next(b for b in at.button if "Overnemen" in b.label)
    knop.click().run()
    assert not at.exception
    bewaard = db.tabellen["finance_gegevens"][0]["data"]
    assert bewaard["algemeen"]["overhead_per_jaar"] == 50000
    assert bewaard["overhead"]["kosten"][0]["post"] == "ERP"
    assert bewaard["overhead"]["materiaal_per_jaar"] == 250000
    assert any("overgenomen" in s.value for s in at.success)


def test_uurtarief_ingelezen_excel_opslaan():
    # Een ingelezen Excel (nog niet opgeslagen) staat op de pagina en wordt met Opslaan bewaard
    db = NepSupabase({"finance_gegevens": [_rij("machine_tarieven", TARIEVEN)]})
    st.cache_data.clear()
    at = AppTest.from_file("../paginas/finance_uurtarief.py", default_timeout=30)
    at.session_state["supabase"] = db
    at.session_state["heeft_finance_toegang"] = True
    concept = {**TARIEVEN, "machines": {"DR004": {"aanschafprijs": 250000}}}
    at.session_state["tarief_concept"] = concept
    at.run()
    assert not at.exception
    assert any("Excel ingelezen" in i.value for i in at.info)
    assert any("Excel" in e.label for e in at.expander)
    at.button[0].click().run()
    assert not at.exception
    bewaard = db.tabellen["finance_gegevens"][0]["data"]
    assert bewaard["machines"]["DR004"]["aanschafprijs"] == 250000
    assert "tarief_concept" not in at.session_state


def _upload(prijs):
    """Pagina met een geüploade Excel met alleen de aanschafprijs van DR004."""
    db = NepSupabase({"finance_gegevens": [_rij("machine_tarieven", TARIEVEN)]})
    at = _start("uurtarief", db)
    buffer = io.BytesIO()
    kolom = next(k for v, k, _ in MACHINE_KOLOMMEN if v == "aanschafprijs")
    pd.DataFrame({"Plaats": ["DR004"], kolom: [prijs]}).to_excel(
        buffer, sheet_name="Bewerkingsplaatsen", index=False
    )
    at.file_uploader[0].upload("tarieven.xlsx", buffer.getvalue()).run()
    assert not at.exception
    return at, db


def test_uurtarief_excel_met_alleen_gewijzigde_waarde_vraagt_akkoord():
    at, db = _upload(350000)
    assert not any("Niets nieuws" in i.value for i in at.info)
    assert any("1 waarde(n) die anders zijn" in w.value for w in at.warning)
    # Er is niets aan te vullen, dus alleen de knop om te vervangen
    assert not any("Alleen aanvullen" in b.label for b in at.button)
    next(b for b in at.button if "Akkoord" in b.label).click().run()
    at.button[0].click().run()  # Opslaan
    assert not at.exception
    machines = db.tabellen["finance_gegevens"][0]["data"]["machines"]
    assert machines["DR004"]["aanschafprijs"] == 350000
    assert machines["DR004"]["restwaarde"] == 30000


def test_uurtarief_excel_zonder_wijziging_geeft_niets_nieuws():
    at, _ = _upload(300000)
    assert not at.warning
    assert any("Niets nieuws" in i.value for i in at.info)
    assert not any("Akkoord" in b.label for b in at.button)
