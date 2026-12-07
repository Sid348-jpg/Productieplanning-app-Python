# Tests voor Excel op de pagina Machine-uurtarieven (verzonnen voorbeeldcijfers).
import io

import pandas as pd

from utils.tarief_excel import (
    BLAD_ALGEMEEN,
    BLAD_MACHINES,
    BLAD_PERSONEEL,
    excel_bestand,
    lees_excel,
    samenvoegen,
    tekst_waarde,
)

HUIDIG = {
    "algemeen": {"rente_procent": 5, "werkweken_per_jaar": 46, "overhead_methode": "procent"},
    "personeel": [{"naam": "Medewerker 1", "groep": "A", "salaris_4_weken": 3000}],
    "overhead": {
        "kosten": [{"categorie": "IT", "post": "ERP", "bedrag_per_jaar": None,
                    "verdeling": "machine"}],
        "afdelingen": [],
        "medewerkers": [],
        "materiaal_per_jaar": None,
    },
    "machines": {"DR004": {"aanschafprijs": 300000}},
}


def _excel(bladen):
    """Klein Excel-bestand met de gegeven tabbladen (naam -> DataFrame)."""
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as schrijver:
        for naam, df in bladen.items():
            df.to_excel(schrijver, sheet_name=naam, index=False)
    return buffer.getvalue()


def test_download_en_weer_inlezen_geeft_zelfde_gegevens():
    nieuw, meldingen = lees_excel(excel_bestand(HUIDIG))
    assert meldingen == []
    uitkomst, conflicten, toegevoegd = samenvoegen(HUIDIG, nieuw)
    assert conflicten == [] and toegevoegd == 0
    assert uitkomst["personeel"] == HUIDIG["personeel"]
    assert uitkomst["machines"] == HUIDIG["machines"]
    assert uitkomst["algemeen"]["overhead_methode"] == "procent"
    assert uitkomst["algemeen"]["verkooptarief_tonen"] is False


def test_lege_vakjes_vullen_aan_en_wissen_niets():
    nieuw = {
        "algemeen": {"stroomprijs_kwh": 0.25},
        "personeel": [{"naam": "medewerker 1", "productieve_uren_per_jaar": 1500}],
        "overhead": {"kosten": [{"post": "ERP", "bedrag_per_jaar": 20000}]},
        "machines": {"DR004": {"restwaarde": 30000}},
    }
    uitkomst, conflicten, toegevoegd = samenvoegen(HUIDIG, nieuw)
    assert conflicten == [] and toegevoegd == 0
    assert uitkomst["algemeen"]["rente_procent"] == 5
    assert uitkomst["algemeen"]["stroomprijs_kwh"] == 0.25
    # naam herkend zonder hoofdletters; bestaande waarden blijven staan
    assert uitkomst["personeel"][0] == {"naam": "Medewerker 1", "groep": "A",
                                        "salaris_4_weken": 3000,
                                        "productieve_uren_per_jaar": 1500}
    assert uitkomst["overhead"]["kosten"][0]["bedrag_per_jaar"] == 20000
    assert uitkomst["machines"]["DR004"] == {"aanschafprijs": 300000, "restwaarde": 30000}
    # het origineel is niet aangepast
    assert "restwaarde" not in HUIDIG["machines"]["DR004"]


def test_nieuwe_regels_worden_toegevoegd():
    nieuw = {"personeel": [{"naam": "Medewerker 2", "groep": "B"}],
             "machines": {"DR005": {"aanschafprijs": 1000}}}
    uitkomst, conflicten, toegevoegd = samenvoegen(HUIDIG, nieuw)
    assert toegevoegd == 1 and conflicten == []
    assert [p["naam"] for p in uitkomst["personeel"]] == ["Medewerker 1", "Medewerker 2"]
    assert uitkomst["machines"]["DR005"] == {"aanschafprijs": 1000}


def test_andere_waarde_alleen_vervangen_na_akkoord():
    nieuw = {"algemeen": {"rente_procent": 6},
             "machines": {"DR004": {"aanschafprijs": 250000}}}
    uitkomst, conflicten, _ = samenvoegen(HUIDIG, nieuw)
    assert len(conflicten) == 2
    assert conflicten[1] == {"onderdeel": BLAD_MACHINES, "regel": "DR004",
                             "veld": "Aanschafprijs (€)", "nu": 300000, "excel": 250000}
    assert uitkomst["algemeen"]["rente_procent"] == 5
    assert uitkomst["machines"]["DR004"]["aanschafprijs"] == 300000
    vervangen, _, _ = samenvoegen(HUIDIG, nieuw, vervangen=True)
    assert vervangen["algemeen"]["rente_procent"] == 6
    assert vervangen["machines"]["DR004"]["aanschafprijs"] == 250000


def test_inlezen_met_tekst_groepen_en_foute_waarden():
    inhoud = _excel({
        BLAD_ALGEMEEN: pd.DataFrame({
            "Gegeven": ["Rente (%)", "Overhead-methode (procent / bedrag / beide)",
                        "Verkooptarief tonen (ja / nee)", "Iets onbekends"],
            "Waarde": ["5,5", "Beide", "ja", 1],
        }),
        BLAD_PERSONEEL: pd.DataFrame({
            "Naam of personeelsnummer": ["P1", 1234, None],
            "Machinegroep (A-E of leeg)": ["a", "Zonder groep", "B"],
            "Bruto 4-wekensalaris (€)": [3000, "abc", 2000],
        }),
        BLAD_MACHINES: pd.DataFrame({
            "Plaats": ["DR004", "XX999"],
            "Aanschafprijs (€)": [1000, 2000],
        }),
    })
    nieuw, meldingen = lees_excel(inhoud)
    assert nieuw["algemeen"] == {"rente_procent": 5.5, "overhead_methode": "beide",
                                 "verkooptarief_tonen": True}
    assert nieuw["personeel"] == [
        {"naam": "P1", "groep": "A", "salaris_4_weken": 3000.0},
        {"naam": "1234", "groep": ""},
    ]
    assert nieuw["machines"] == {"DR004": {"aanschafprijs": 1000}}
    assert "overhead" not in nieuw  # tabblad ontbreekt: wordt overgeslagen
    tekst = " ".join(meldingen)
    assert "Iets onbekends" in tekst and "abc" in tekst
    assert "geen naam" in tekst and "XX999" in tekst


def test_tekst_waarde():
    assert tekst_waarde(1234.5) == "1.234,50"
    assert tekst_waarde(300000) == "300.000"
    assert tekst_waarde(True) == "ja"
    assert tekst_waarde("materiaal") == "Materiaal"
