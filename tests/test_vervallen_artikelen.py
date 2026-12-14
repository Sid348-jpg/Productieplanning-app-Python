"""Vervallen artikelen (LM_MAT_VERVALLEN.txt): herkennen, importeren en kostprijs bij afkeur."""
from pathlib import Path

import streamlit as st
from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils.importeren import is_vervallen_lijst, lees_lm_mat

PROJECT = Path(__file__).resolve().parent.parent

# Verzonnen voorbeeld met dezelfde kolommen als LM_MAT
KOP = (
    "Afvalpercentage  Artikel nummer             Artikel Omschrijving          "
    "Verkoopprijs  Voorraad  Reserveringen  Min.Voorr  Kostprijs"
)


def _regel(artikel, kostprijs):
    return (
        f"{'0,00':<17}{artikel:<27}{'Voorbeeld':<30}{'€ 0,00':<14}{'0,00':<10}"
        f"{'0,00':<15}{'0,00':<11}{kostprijs}"
    )


def test_herkennen_aan_de_bestandsnaam():
    assert is_vervallen_lijst("LM_MAT_VERVALLEN.txt")
    assert is_vervallen_lijst("c:/data/lm_mat_vervallen (1).TXT")
    assert not is_vervallen_lijst("LM_MAT.txt")
    assert not is_vervallen_lijst(None)


def test_automatische_import_vervangt_nooit_de_voorraad_door_vervallen():
    import auto_import

    tekst = KOP + "\n" + _regel("F.VB10.01.SL01", "€ 1,5000")
    assert auto_import.herken_soort(tekst, "LM_MAT.txt") == "voorraad"
    assert auto_import.herken_soort(tekst, "LM_MAT_VERVALLEN.txt") == "voorraad_vervallen"
    assert "voorraad_vervallen" in auto_import.IMPORTEURS

    class _Opslag:
        bewaard = []

        def table(self, naam):
            return self

        def upsert(self, rij, **_kw):
            self.bewaard.append(rij)
            return self

        def execute(self):
            return self

    sb = _Opslag()
    auto_import.IMPORTEURS["voorraad_vervallen"](sb, tekst)
    assert [r["naam"] for r in sb.bewaard] == ["voorraad_vervallen"]
    assert sb.bewaard[0]["data"][0]["kostprijs"] == 1.5


def test_vervallenlijst_lezen():
    tekst = KOP + "\n" + _regel("F.VB10.01.SL01", "€ 1,5000")
    (artikel,) = lees_lm_mat(tekst)
    assert artikel["artikelnummer"] == "F.VB10.01.SL01"
    assert artikel["kostprijs"] == 1.5


def _afkeur_pagina(gegevens):
    st.cache_data.clear()  # gegevens van een vorige test vergeten
    at = AppTest.from_file(str(PROJECT / "paginas" / "afkeur.py"), default_timeout=30)
    at.session_state["supabase"] = NepSupabase({
        "afkeur_registraties": [
            {"id": 1, "productieordernr": "100/001", "artikelnummer": "F.VB10.01.SL01",
             "machine": "DR004", "machinegroep": "Draaien", "aantal_goed": 10,
             "totaal_afkeur": 2, "afkeur_regels": [], "meetrapporten": [], "gereed": True},
            {"id": 2, "productieordernr": "100/002", "artikelnummer": "F.VB20.01.SL01",
             "machine": "DR004", "machinegroep": "Draaien", "aantal_goed": 10,
             "totaal_afkeur": 4, "afkeur_regels": [], "meetrapporten": [], "gereed": True},
        ],
        "afkeur_historie": [],
        "gegevens": gegevens,
    })
    at.run()
    return at


def _html(at):
    return "\n".join(str(e.proto) for e in at.get("html"))


def test_afkeur_gebruikt_vervallen_prijs_en_voorraad_gaat_voor():
    at = _afkeur_pagina([
        {"naam": "voorraad", "bijgewerkt": "2026-12-01T00:00:00",
         "data": [{"artikelnummer": "F.VB10.01.SL01", "kostprijs": 1.0}]},
        {"naam": "voorraad_vervallen", "bijgewerkt": "2026-12-01T00:00:00",
         "data": [{"artikelnummer": "F.VB10.01.SL01", "kostprijs": 9.0},
                  {"artikelnummer": "f.vb20.01 sl01", "kostprijs": 2.5}]},
    ])
    assert not at.exception, at.exception
    # 2 x 1,00 (voorraad gaat voor) + 4 x 2,50 (vervallen) = 12,00
    assert "€ 12,00" in _html(at)
    assert not at.warning


def test_afkeur_zonder_vervallenlijst_werkt_zoals_eerst():
    at = _afkeur_pagina([
        {"naam": "voorraad", "bijgewerkt": "2026-12-01T00:00:00",
         "data": [{"artikelnummer": "F.VB10.01.SL01", "kostprijs": 1.0}]},
    ])
    assert not at.exception, at.exception
    assert "€ 2,00" in _html(at)
    assert "F.VB20.01.SL01" in at.warning[0].value



def test_geen_melding_voor_testproduct_zonder_prijs():
    from utils.afkeur_historie import melden_zonder_prijs

    assert not melden_zonder_prijs("F.WW76.01.NF03_GWK_VDL_Tes")
    assert not melden_zonder_prijs("f.ww76.01.nf03 gwk vdl tes")
    assert melden_zonder_prijs("F.VB20.01.SL01")
