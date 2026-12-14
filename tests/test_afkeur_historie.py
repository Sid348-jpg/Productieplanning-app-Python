# Tests voor het inlezen van de oude afkeurlijsten (utils/afkeur_historie.py)
# en de importknop op Beheer (components/beheer_afkeurlijsten.py).
# Alleen verzonnen voorbeelddata; nooit de echte database.
import datetime as dt
import io

import openpyxl
import pytest
from streamlit.testing.v1 import AppTest

from data.afkeur_oorzaken import AFKEUR_OORZAKEN
from tests.nep_supabase import NepSupabase
from utils.afkeur_historie import (
    artikel_van,
    bewaar_afkeur_historie,
    datum_van,
    lees_afkeurlijst,
    lijst_uit_bestandsnaam,
    machine_van,
    samenvatting,
)

KOP_DRAAIEN = [
    "artikelnummer ", "Omschrijving", "insteltijd oud (min)", "insteltijd nieuw (min)",
    "cyclustijd oud (sec)", "cyclustijd nieuw (sec)", "aantal geproduceerd ", "afkeur totaal",
    "datum ", "Instellen machine", "Makering (afkeur tijdens productie)", "Ger. Breuk",
    "Persoonlijk fout", "percentage afkeur", "machine", "PRIJS/DEEL", "KOSTEN AFKEUR",
    "Ingevoerd door: ", "Probleem",
]
KOP_FREZEN = [
    "artikelnummer ", "Omschrijving", "insteltijd oud (min)", "insteltijd nieuw (min)",
    "cyclustijd oud (sec)", "cyclustijd nieuw (sec)", "aantal geproduceerd ", "afkeur totaal",
    "datum ", "Instellen machine", "Trilling pakkingsvlak", "Trilling motoraansl.",
    "Ger. Breuk", "Persoonlijk fout", "gietgal", "Grijze plekjes pakkingsvlak",
    "Olieplug vlek", "Deuk gietwerk", "Punt Lekkage", "percentage afkeur", "machine",
    "PRIJS/DEEL", "KOSTEN AFKEUR", "Ingevoerd door:",
]


def _excel(kop, regels, lege_regels_ertussen=0, extra=()):
    """Maakt een afkeurlijst zoals de echte: 6 regels samenvatting, kop op regel 7."""
    boek = openpyxl.Workbook()
    blad = boek.active
    blad.title = "Blad1"
    blad.cell(2, 8, "Totaal geprodueerd")
    for i, naam in enumerate(kop, start=1):
        blad.cell(7, i, naam)
    rij = 8
    for regel in regels:
        for naam, waarde in regel.items():
            blad.cell(rij, kop.index(naam) + 1, waarde)
        rij += 1
    rij += lege_regels_ertussen
    for regel in extra:
        for naam, waarde in regel.items():
            blad.cell(rij, kop.index(naam) + 1, waarde)
        rij += 1
    uit = io.BytesIO()
    boek.save(uit)
    return uit.getvalue()


def _regel(artikel="F.VB10.01.SL01", aantal=100, totaal=0, datum=dt.datetime(2026, 3, 2),
           machine="65-1", **oorzaken):
    regel = {"artikelnummer ": artikel, "aantal geproduceerd ": aantal,
             "afkeur totaal": totaal, "datum ": datum, "machine": machine}
    regel.update(oorzaken)
    return regel


# ---------- Losse omzettingen ----------

def test_lijst_uit_bestandsnaam():
    assert lijst_uit_bestandsnaam("AfkeurLijst_Sprints__CTX.xlsx") == "Sprints/CTX"
    assert lijst_uit_bestandsnaam("AfkeurLijst_EMAG.xlsx") == "EMAG"
    assert lijst_uit_bestandsnaam("Afkeur_Hecs.xlsx") == "Hecs"
    assert lijst_uit_bestandsnaam("AfkeurLijst_Vertandingsmachine.xlsx") == "Vertanding"
    assert lijst_uit_bestandsnaam("iets.xlsx") is None


@pytest.mark.parametrize("tekst, verwacht", [
    ("EMAG", ("DR001", None)), ("emag ", ("DR001", None)),
    ("HEC3", ("FR005", None)), ("HEC-03", ("FR005", None)), ("HEC1", ("FR005", None)),
    ("HEC-01", ("FR005", None)), ("HEC-1(HEC3)", ("FR005", None)),
    ("HEC2", ("FR004", None)), ("HEC-04", ("FR004", None)),
    ("H50-1", ("FR001", None)), ("H50-2 ", ("FR002", None)),
    ("P60", ("VT003", None)), ("p200", ("VT002", None)), ("P90", ("VT004", None)),
    (50, ("DR003", None)), ("50/65-1", ("DR003", None)),
    ("65-1", ("DR004", None)), ("6--1", ("DR004", None)),
    ("65-2", ("DR0042", "Sprint 65-2")), (" 65-3", ("DR0042", "Sprint 65-3")),
    ("65-2/65-3", ("DR0042", None)),
    ("Star 1", ("DR0043", "Star SR38-1")), ("STAR-2", ("DR0043", "Star SR38-2")),
    ("Star", ("DR0043", None)), ("star-1/2", ("DR0043", None)),
    ("ctx", ("DR005", None)),
    (None, (None, None)), ("", (None, None)), ("XYZ", (None, None)),
])
def test_machine_van(tekst, verwacht):
    assert machine_van(tekst) == verwacht


def test_h50_zonder_nummer_volgt_het_artikel():
    assert machine_van("H50", "F.HS.KL300.03.NF11") == ("FR001", None)
    assert machine_van("H50", "F.DL.Gwm45.01") == ("FR001", None)
    assert machine_van("H50", "F.DL30.31.GR03") == ("FR002", None)


def test_artikel_van_herstelt_typfouten():
    assert artikel_van(" F.WW50.06.NF02") == "F.WW50.06.NF02"
    assert artikel_van("F,TWA23.03.SL06") == "F.TWA23.03.SL06"
    assert artikel_van("f.SBK100.S20") == "F.SBK100.S20"
    assert artikel_van("FWW46.03.NF02") == "F.WW46.03.NF02"
    assert artikel_van("F.HS.HKK120.01.GR03") == "F.HS.HKK120.01.GR03"


def test_artikel_van_kent_de_nagekeken_typfouten():
    # Nagekeken door de planner: fout nummer in Excel -> nummer zoals in LM_MAT
    assert artikel_van("H.HS.HKK120.01.GR03") == "F.HS.HKK120.01.GR03"
    assert artikel_van("F.AS28.18.SL6") == "F.AS28.18.SL06"
    assert artikel_van("F.WW51.01.NF2") == "F.WW51.01.NF02"


@pytest.mark.parametrize("waarde, verwacht", [
    (dt.datetime(2026, 4, 8), dt.date(2026, 4, 8)),
    (dt.datetime(2025, 2, 9), dt.date(2026, 2, 9)),
    ("8-4-20216", dt.date(2026, 4, 8)),
    ("24=4-2026", dt.date(2026, 4, 24)),
    ("25-62026", dt.date(2026, 6, 25)),
    ("28-10=2026", dt.date(2026, 10, 28)),
    (dt.datetime(1900, 1, 3), None),
    (None, None),
])
def test_datum_van_zet_alles_in_het_jaar(waarde, verwacht):
    assert datum_van(waarde, 2026)[0] == verwacht


def test_trilling_pakkingsvlak_staat_bij_frezen():
    assert "Trilling pakkingsvlak" in [o["naam"] for o in AFKEUR_OORZAKEN["C"]]


# ---------- Hele lijst inlezen ----------

def test_draaienlijst_inlezen():
    inhoud = _excel(KOP_DRAAIEN, [
        _regel(totaal=5, **{"Instellen machine": 2, "Makering (afkeur tijdens productie)": 3}),
        _regel(artikel=None),  # lege formuleregel
        _regel(artikel="F.VB20.01.SL01", aantal=50, totaal=4, machine="65-2",
               **{"Persoonlijk fout": 4, "Ingevoerd door: ": "Voorbeeldnaam"}),
    ])
    regels, jaar = lees_afkeurlijst(inhoud, "Sprints/CTX", bestandsnaam="voorbeeld.xlsx")
    assert jaar == 2026 and len(regels) == 2
    eerste, tweede = regels
    assert eerste["bewerkingsplaats"] == "DR004" and eerste["machinegroep"] == "Draaien"
    assert eerste["aantal_geproduceerd"] == 100 and eerste["aantal_goed"] == 95
    assert eerste["afkeur_regels"] == [
        {"oorzaak": "Instellen machine", "aantal": 2}, {"oorzaak": "Markering", "aantal": 3},
    ]
    assert eerste["bron_regel"] == 8 and eerste["datum"] == "2026-03-02"
    assert tweede["machine"] == "Sprint 65-2" and tweede["bron_regel"] == 10
    assert tweede["afkeur_regels"] == [{"oorzaak": "Operator fout", "aantal": 4}]
    assert tweede["ingevoerd_door"] == "Voorbeeldnaam"
    assert samenvatting(regels)["afkeur"] == 9


def test_afkeur_zonder_oorzaak_wordt_onbekend():
    inhoud = _excel(KOP_DRAAIEN, [_regel(totaal=7, **{"Instellen machine": 2})])
    regel = lees_afkeurlijst(inhoud, "Sprints/CTX")[0][0]
    assert {"oorzaak": "Onbekend", "aantal": 5} in regel["afkeur_regels"]
    assert regel["totaal_afkeur"] == 7 and "Onbekend" in regel["correcties"]


def test_tekst_niet_gemeten_in_oorzaakcel_wordt_de_oorzaak():
    inhoud = _excel(KOP_DRAAIEN, [
        _regel(totaal=12, machine="P60", **{"Persoonlijk fout": "NIET GEMETEN"}),
    ])
    regel = lees_afkeurlijst(inhoud, "Vertanding")[0][0]
    assert regel["afkeur_regels"] == [{"oorzaak": "Niet gemeten", "aantal": 12}]


def test_meer_oorzaken_dan_totaal_telt_de_oorzaken():
    inhoud = _excel(KOP_DRAAIEN, [_regel(totaal=3, **{"Instellen machine": 1, "Ger. Breuk": 3})])
    regel = lees_afkeurlijst(inhoud, "Sprints/CTX")[0][0]
    assert regel["totaal_afkeur"] == 4


def test_zonder_machine_alleen_de_groep_van_de_lijst():
    inhoud = _excel(KOP_DRAAIEN, [_regel(machine=None)])
    regel = lees_afkeurlijst(inhoud, "EMAG")[0][0]
    assert regel["bewerkingsplaats"] is None and regel["machinegroep"] == "Eisele - Emag"


def test_hecs_zonder_machine_volgt_de_h50_regel():
    inhoud = _excel(KOP_FREZEN, [
        _regel(artikel="F.HS.KL300.03.NF11", machine=None),
        _regel(artikel="F.DL30.31.GR03", machine=None),
    ])
    regels, _ = lees_afkeurlijst(inhoud, "Hecs")
    assert [r["bewerkingsplaats"] for r in regels] == ["FR001", "FR002"]


def test_draaimachine_in_vertandingslijst_telt_bij_draaien():
    inhoud = _excel(KOP_DRAAIEN, [_regel(machine=50)])
    regel = lees_afkeurlijst(inhoud, "Vertanding")[0][0]
    assert regel["bewerkingsplaats"] == "DR003" and regel["machinegroep"] == "Draaien"


def test_regels_na_een_groot_gat_worden_ook_gelezen():
    inhoud = _excel(
        KOP_DRAAIEN, [_regel()], lege_regels_ertussen=700,
        extra=[_regel(artikel="F.VB30.01.SL01", datum=dt.datetime(2025, 9, 10))],
    )
    regels, _ = lees_afkeurlijst(inhoud, "Vertanding")
    assert [r["artikelnummer"] for r in regels] == ["F.VB10.01.SL01", "F.VB30.01.SL01"]
    assert regels[1]["datum"] == "2026-09-10"


def test_frezenlijst_houdt_persoonlijk_fout_en_kent_trilling_pakkingsvlak():
    inhoud = _excel(KOP_FREZEN, [
        _regel(totaal=3, machine="HEC3", **{"Trilling pakkingsvlak": 1, "Persoonlijk fout": 2}),
    ])
    regel = lees_afkeurlijst(inhoud, "Hecs")[0][0]
    assert regel["bewerkingsplaats"] == "FR005" and regel["machinegroep"] == "Frezen"
    assert regel["afkeur_regels"] == [
        {"oorzaak": "Trilling pakkingsvlak", "aantal": 1},
        {"oorzaak": "Persoonlijk fout", "aantal": 2},
    ]


def test_onbekende_oorzaakkolom_geeft_melding():
    kop = KOP_DRAAIEN[:12] + ["Nieuwe oorzaak"] + KOP_DRAAIEN[12:]
    with pytest.raises(ValueError, match="Nieuwe oorzaak"):
        lees_afkeurlijst(_excel(kop, [_regel()]), "Sprints/CTX")


def test_geen_afkeurlijst_geeft_melding():
    boek = openpyxl.Workbook()
    uit = io.BytesIO()
    boek.save(uit)
    with pytest.raises(ValueError, match="geen afkeurlijst"):
        lees_afkeurlijst(uit.getvalue(), "EMAG")


# ---------- Opslaan ----------

def test_opslaan_vervangt_alleen_dezelfde_lijst():
    db = NepSupabase({"afkeur_historie": [
        {"id": 1, "lijst": "EMAG", "artikelnummer": "oud"},
        {"id": 2, "lijst": "Hecs", "artikelnummer": "blijft"},
    ]})
    nieuw = [{"lijst": "EMAG", "artikelnummer": "nieuw1"}, {"lijst": "EMAG", "artikelnummer": "nieuw2"}]
    assert bewaar_afkeur_historie(db, "EMAG", nieuw) == 2
    assert sorted(r["artikelnummer"] for r in db.tabellen["afkeur_historie"]) == [
        "blijft", "nieuw1", "nieuw2",
    ]


# ---------- Het onderdeel op Beheer ----------

def _pagina():
    import streamlit as st

    from components.beheer_afkeurlijsten import afkeurlijsten_importeren

    afkeurlijsten_importeren()
    if st.session_state.get("melding_beheer"):
        st.success(st.session_state["melding_beheer"])


def test_onderdeel_toont_stand_per_lijst():
    at = AppTest.from_function(_pagina, default_timeout=30)
    at.session_state["supabase"] = NepSupabase({"afkeur_historie": [
        {"id": 1, "lijst": "EMAG"}, {"id": 2, "lijst": "EMAG"},
    ]})
    at.run()
    assert not at.exception
    assert any("EMAG 2" in c.value for c in at.caption)


# ---------- Tonen op de Afkeur-pagina ----------

HISTORIE_VOORBEELD = [
    {"lijst": "EMAG", "bron_regel": 8, "artikelnummer": "F.VB10.01.SL01", "datum": "2026-03-02",
     "machinegroep": "Eisele - Emag", "bewerkingsplaats": "DR001", "machine": "DR001",
     "aantal_goed": 95, "totaal_afkeur": 5, "ingevoerd_door": "Voorbeeld",
     "afkeur_regels": [{"oorzaak": "Markering", "aantal": 5}]},
    {"lijst": "EMAG", "bron_regel": 9, "artikelnummer": "F.VB10.01.SL01", "datum": "2026-03-02",
     "machinegroep": "Eisele - Emag", "bewerkingsplaats": None, "machine": None,
     "aantal_goed": 50, "totaal_afkeur": 0, "ingevoerd_door": None, "afkeur_regels": []},
]


def test_historie_als_registraties():
    from utils.afkeur_historie import historie_als_registraties

    eerste, tweede = historie_als_registraties(HISTORIE_VOORBEELD)
    assert eerste["productieordernr"] == "Excel 02-03-2026"
    assert eerste["sleutel"] != tweede["sleutel"]  # zelfde datum, toch twee regels
    assert eerste["machine"] == "DR001" and eerste["operator"] == "Voorbeeld"
    assert tweede["machine"] == "" and tweede["machinegroep"] == "Eisele - Emag"


def _afkeur_pagina(historie):
    from pathlib import Path

    at = AppTest.from_file(
        str(Path(__file__).resolve().parent.parent / "paginas" / "afkeur.py"), default_timeout=30
    )
    at.session_state["supabase"] = NepSupabase({
        "afkeur_registraties": [
            {"id": 1, "productieordernr": "100/001", "artikelnummer": "F.VB20.01.SL01",
             "machine": "DR004", "machinegroep": "Draaien", "aantal_goed": 10,
             "totaal_afkeur": 1, "afkeur_regels": [], "meetrapporten": [], "gereed": True},
        ],
        "afkeur_historie": historie,
        "gegevens": [],
    })
    at.run()
    return at


def _tekst(at):
    return "\n".join(str(e.proto) for e in at.get("html"))


def test_afkeurpagina_zonder_historie_toont_geen_keuze():
    at = _afkeur_pagina([])
    assert not at.exception, at.exception
    assert len(at.radio) == 0
    assert "100/001" in _tekst(at)


def test_afkeurpagina_toont_excel_los_van_de_app():
    at = _afkeur_pagina([dict(r) for r in HISTORIE_VOORBEELD])
    assert not at.exception, at.exception
    assert "100/001" in _tekst(at) and "Excel" not in _tekst(at)
    assert "1 orders" in _tekst(at)

    at.radio(key="afkeur_bron").set_value("Oude afkeurlijsten (Excel)").run()
    assert not at.exception, at.exception
    tekst = _tekst(at)
    assert "Excel 02-03-2026" in tekst and "100/001" not in tekst
    assert "2 regels" in tekst and "5 onderdelen" in tekst


def test_artikel_sleutel_negeert_punten_en_hoofdletters():
    from utils.afkeur_historie import artikel_sleutel

    assert artikel_sleutel("F.VB10.01.SL01") == artikel_sleutel(" f.vb10.01 sl01 ")
    assert artikel_sleutel("F.VB10_01-SL01") == "FVB1001SL01"
    assert artikel_sleutel(None) == ""


def test_kostprijs_per_artikel_vindt_ook_schrijfverschillen():
    from utils.afkeur_historie import artikel_sleutel, kostprijs_per_artikel

    prijzen = kostprijs_per_artikel([
        {"artikelnummer": "F.VB10.01.SL01", "kostprijs": "1.5"},
        {"artikelnummer": "F.VB20.01.SL01", "kostprijs": 0},
        {"artikelnummer": "F.VB20.01.SL01 ", "kostprijs": 2},
        {"artikelnummer": "F.VB30.01.SL01", "kostprijs": "geen"},
    ])
    assert prijzen[artikel_sleutel("f.vb10.01 sl01")] == 1.5
    assert prijzen[artikel_sleutel("F.VB20.01.SL01")] == 2  # 0 telt niet als prijs
    assert artikel_sleutel("F.VB30.01.SL01") not in prijzen


def test_samen_met_app_telt_niets_dubbel():
    from utils.afkeur_historie import samen_met_app

    app = [{"productieordernr": "100/001", "aangemaakt_op": "2026-11-19T08:00:00",
            "totaal_afkeur": 1}]
    historie = [
        {"lijst": "EMAG", "bron_regel": 1, "datum": "2026-11-18", "totaal_afkeur": 2},
        {"lijst": "EMAG", "bron_regel": 2, "datum": "2026-11-19", "totaal_afkeur": 4},
        {"lijst": "EMAG", "bron_regel": 3, "datum": None, "totaal_afkeur": 8},
    ]
    regels, start = samen_met_app(app, historie)
    assert start == "2026-11-19"
    assert sum(r["totaal_afkeur"] for r in regels) == 1 + 2 + 8
    assert regels[0]["sorteer"].startswith("2026-11-19")

    # Zonder app-registraties telt alle Excel mee
    regels, start = samen_met_app([], historie)
    assert start is None and len(regels) == 3


def test_afkeurpagina_toont_app_en_excel_samen():
    at = _afkeur_pagina([dict(r) for r in HISTORIE_VOORBEELD])
    at.radio(key="afkeur_bron").set_value("App en Excel samen").run()
    assert not at.exception, at.exception
    tekst = _tekst(at)
    assert "100/001" in tekst and "Excel 02-03-2026" in tekst
    assert "3 orders/regels" in tekst and "6 onderdelen" in tekst


def test_afkeurpagina_per_artikel_met_meetrapport_in_de_tegel():
    from pathlib import Path

    at = AppTest.from_file(
        str(Path(__file__).resolve().parent.parent / "paginas" / "afkeur.py"), default_timeout=30
    )
    at.session_state["supabase"] = NepSupabase({
        "afkeur_registraties": [
            {"id": 1, "productieordernr": "100/001", "artikelnummer": "F.VB20.01.SL01",
             "machine": "DR004", "aantal_goed": 10, "totaal_afkeur": 1, "afkeur_regels": [],
             "meetrapporten": [{"naam": "rapport.pdf", "pad": "voorbeeld/rapport.pdf"}],
             "gereed": True},
            {"id": 2, "productieordernr": "100/002", "artikelnummer": "F.VB20.01.SL01",
             "machine": "DR001", "aantal_goed": 20, "totaal_afkeur": 0, "afkeur_regels": [],
             "meetrapporten": [], "gereed": False},
            {"id": 3, "productieordernr": "100/003", "artikelnummer": "F.VB30.01.SL01",
             "machine": "DR004", "aantal_goed": 5, "totaal_afkeur": 0, "afkeur_regels": [],
             "meetrapporten": [], "gereed": False},
        ],
        "afkeur_historie": [],
        "gegevens": [],
    })
    at.run()
    assert not at.exception, at.exception
    # Eén uitklapblok per artikel, niet per machine
    assert len(at.expander) == 2
    assert "F.VB20.01.SL01" in at.expander[0].label and "2 orders" in at.expander[0].label
    # Artikelnummer wordt niet meer doorgestreept (ook niet bij een gereedgemelde order)
    assert "ks-tegel gereed" not in _tekst(at)
    # Alleen de order met een meetrapport is aantikbaar; geen aparte keuzelijst meer
    # (nieuwste order eerst: 100/002, dan 100/001 met het rapport)
    assert [k.key for k in at.button] == ["ks_knop_afk_0_1"]
    assert len(at.selectbox) == 2  # alleen de twee filters
