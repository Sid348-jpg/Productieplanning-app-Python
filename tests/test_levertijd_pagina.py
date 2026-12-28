# Pagina Levertijd berekenen: kaarten, Excel, inlezen, toegang en de pagina zelf.
# Alleen verzonnen orders, normen en bezetting; geen database.
import datetime as dt
import io
from pathlib import Path

import openpyxl
import pytest
from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils import gebruikers, levertijd, levertijd_gegevens
from utils import levertijd_inlezen
from utils import levertijd_kaarten as lk
from utils.levertijd_excel import maak_excel
from utils.menu import PRODUCTIE_MENU, menu_indeling, toewijsbare_paginas

MAP = Path(__file__).resolve().parent.parent
PAGINA = "paginas/levertijd.py"
VANDAAG = dt.date(2027, 1, 11)  # maandag van week 2
WEKEN = [f"2027-{w:02d}" for w in range(2, 28)]


def _invoer(wip_max=None, wip_vertanden_max=None):
    def norm(dagen):
        return {"dagen": dagen, "aantal": 7, "bron": "verzonnen registraties"}

    drukte = {"DR004": [58, 54, 47, 35], "VT003": [66, 60, 57, 46, 31], "WAS001": [8, 8, 7]}
    capaciteit = {"DR004": 60, "VT003": 60, "WAS001": 15}
    return {
        "vandaag": VANDAAG, "vrije_dagen": set(), "weken": WEKEN,
        "capaciteit": {p: dict.fromkeys(WEKEN, float(c)) for p, c in capaciteit.items()},
        "gepland": {p: {w: float(u) for w, u in zip(WEKEN, uren)} for p, uren in drukte.items()},
        "machines": {p: 1 for p in capaciteit},
        "wip_gepland": {w: max(0, 12 - i) for i, w in enumerate(WEKEN)}, "wip_max": wip_max,
        "wip_vertanden_gepland": {WEKEN[0]: 5}, "wip_vertanden_max": wip_vertanden_max,
        "normen": {
            "invoer": norm(1.0), "materiaal": norm(5.0), "einde": norm(2.0),
            "wachten": {("Draaien", "Vertanden"): norm(1.5), ("Vertanden", "Wassen"): norm(1.0)},
            "uitbesteding": {"Harderij": norm(8.0)},
        },
    }


def _machine(plaats, uren):
    return {"soort": "machine", "plaats": plaats, "uren": uren}


def _orders():
    return [
        {"order": "VB-1", "artikel": "VB-2215", "omschrijving": "Tandwiel", "aantal": 1600,
         "gewenst": dt.date(2027, 1, 29), "materiaal_op_voorraad": False,
         "stappen": [_machine("DR004", 34.0), _machine("VT003", 30.0), _machine("WAS001", 3.0)]},
        {"order": "VB-2", "artikel": "<script>alert(1)</script>", "omschrijving": "=1+1", "aantal": 10,
         "gewenst": dt.date(2027, 3, 26), "materiaal_op_voorraad": True, "stappen": [_machine("DR004", 9.0)]},
        {"order": "VB-3", "artikel": "@VB-3", "omschrijving": "Ring", "aantal": 5, "gewenst": None,
         "materiaal_op_voorraad": True,
         "stappen": [{"soort": "uitbesteding", "bewerking": "Verzinken <b>"}]},
    ]


def _uitkomst(orders=None, wip_max=None):
    return levertijd.bereken(_orders() if orders is None else orders, _invoer(wip_max))


# ---------------- Kaarten ----------------
def test_plek_in_de_tijdlijn():
    weken = WEKEN[:8]
    assert lk.plek(VANDAAG, weken) == 0
    assert lk.plek(VANDAAG, weken, eind=True) == 2.5  # 1 van 40 werkdagen
    assert lk.plek(dt.date(2027, 1, 18), weken) == 12.5
    assert lk.plek(dt.date(2027, 1, 17), weken) == 12.5  # zondag = einde van de week
    assert lk.plek(dt.date(2028, 1, 1), weken) == 100


def test_datum_met_jaar_als_die_ver_weg_is():
    assert lk.datum(dt.date(2027, 2, 12), VANDAAG) == "vr 12 feb"
    assert lk.datum(dt.date(2026, 12, 31), VANDAAG) == "do 31 dec 2026"
    assert lk.datum(None) == "-"


def test_voorstel_toont_datum_en_ontsmet_tekst_van_buiten():
    uitkomst = _uitkomst()
    html = lk.voorstel_html(uitkomst)
    order = next(o for o in uitkomst["orders"] if o["order"] == "VB-1")
    assert order["status"] == "ok"
    assert f"<strong>{lk.datum(order['leverdatum'])}</strong>" in html
    assert "later dan gewenst" in html and "Op tijd haalbaar" in html
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert "Verzinken <b>" not in html and "Verzinken &lt;b&gt;" in html
    assert "verzonnen registraties" in html and "<td>7</td>" in html  # aantal waarnemingen en bron
    assert "wk 2 (nu)" in html


def test_onvolledige_order_toont_wat_ontbreekt_en_geen_datum():
    order = next(o for o in _uitkomst()["orders"] if o["order"] == "VB-3")
    assert order["status"] == "onvolledig"
    html = lk.order_html(order, WEKEN[:8], VANDAAG)
    assert "Geen datum" in html and "Gegevens ontbreken" in html
    assert "Dit ontbreekt nog" in html and "uitbesteding" in html
    assert "lt-lever" not in html and "lt-blok" not in html


def test_order_die_niet_past():
    orders = [dict(_orders()[1], stappen=[_machine("DR004", 9000.0)])]
    uitkomst = _uitkomst(orders)
    assert uitkomst["orders"][0]["status"] == "past_niet"
    html = lk.voorstel_html(uitkomst)
    assert uitkomst["orders"][0]["reden"] and uitkomst["orders"][0]["reden"] in html
    assert "Past niet" in html and "Geen datum" in html and "lt-lever" not in html


def test_wip_streep_alleen_met_ingesteld_maximum():
    zonder = lk.wip_html(_uitkomst())
    assert "<u " not in zonder and "Maximum voor de hele hal nog niet" in zonder
    assert "nog niet bepaald" in zonder and "geen grens" in zonder
    met = lk.wip_html(_uitkomst(wip_max=20))
    assert "<u " in met and "Maximum 20" in met and "Maximum voor de hele hal" not in met
    assert "Maximum voor Vertanden nog niet bepaald" in met


def test_bezetting_meldt_te_volle_week_en_toont_nieuwe_uren():
    html = lk.bezetting_html(_uitkomst())
    assert "110%" in html and "Boven 100%" in html  # VT003 week 2: 66 van 60 uur
    assert "DR004 Sprint 65-1" in html and "<em>+" in html


def test_tegels_zonder_en_met_orders():
    leeg = lk.tegels_html(_uitkomst([]))
    assert "nog geen orders ingelezen" in leeg and "maximum nog niet bepaald" in leeg
    vol = lk.tegels_html(_uitkomst())
    assert "1 van 2" in vol and "(1 zonder gewenste datum)" in vol
    assert "boven 90% tot en met week" in vol


# ---------------- Excel en inlezen ----------------
def test_excel_voorstel_zonder_formules():
    uitkomst = _uitkomst()
    boek = openpyxl.load_workbook(io.BytesIO(maak_excel(uitkomst)))
    assert boek.sheetnames == ["Voorstel", "Stappen", "Gebruikte tijden"]
    kop, *regels = [[c for c in rij] for rij in boek["Voorstel"].iter_rows()]
    kolom = [c.value for c in kop].index
    per_order = {r[0].value: r for r in regels}
    omschrijving = per_order["VB-2"][kolom("Omschrijving")]
    assert (omschrijving.value, omschrijving.data_type) == ("=1+1", "s")  # tekst, geen formule
    assert per_order["VB-3"][kolom("Artikel")].data_type == "s"
    lever = next(o["leverdatum"] for o in uitkomst["orders"] if o["order"] == "VB-1")
    assert per_order["VB-1"][kolom("Voorgestelde leverdatum")].value.date() == lever
    # Onvolledig: geen datum en geen wachttijd, wel wat er ontbreekt
    assert per_order["VB-3"][kolom("Voorgestelde leverdatum")].value is None
    assert per_order["VB-3"][kolom("Wachttijd op de vloer (werkdagen)")].value is None
    assert "Verzinken" in per_order["VB-3"][kolom("Ontbreekt")].value
    assert not [c for blad in boek for rij in blad.iter_rows() for c in rij if c.data_type == "f"]


def test_excel_zonder_orders():
    assert openpyxl.load_workbook(io.BytesIO(maak_excel(_uitkomst([]))))["Voorstel"].max_row == 1


KOP = [("Artikelnummer", 20), ("CalculatieNr", 14), ("ProductieNummer", 17), ("Omschrijving", 30),
       ("Bestelhoeveelheid", 19), ("Seriegrootte", 14), ("Gereed", 8), ("Status", 8), ("Datum nodig", 13),
       ("Leverdatum", 12), ("ID", 8), ("OI_THROUGHPUT", 15)]


def _export(*regels, kop=KOP):
    """Verzonnen export met dezelfde opbouw als Bemet: UTF-16, vaste kolombreedtes."""
    tekst = "".join(n.ljust(b) for n, b in kop) + "\r\n"
    tekst += "".join("".join(str(r.get(n, "")).ljust(b) for n, b in kop) + "\r\n" for r in regels)
    return io.BytesIO(b"\xff\xfe" + tekst.encode("utf-16-le"))


REGEL = {"Artikelnummer": "VB.TW.01", "Omschrijving": "Voorbeeld wiel Ø16,5 z12", "Bestelhoeveelheid": "1600,0000",
         "Seriegrootte": "1600,0000", "Gereed": "0,0000", "Datum nodig": "05-02-2027", "ID": "900001",
         "OI_THROUGHPUT": "19"}


def test_inlezen_te_produceren_orders():
    orders = levertijd_inlezen.lees_orders(_export(REGEL, {**REGEL, "ID": "900002", "Datum nodig": ""}))
    assert orders[0] == {
        "order": "900001", "artikel": "VB.TW.01", "omschrijving": "Voorbeeld wiel Ø16,5 z12", "aantal": 1600,
        "bemet_werkdagen": 19, "verspaning": True, "gewenst": dt.date(2027, 2, 5), "materiaal_op_voorraad": None, "stappen": []}
    assert (orders[1]["order"], orders[1]["gewenst"]) == ("900002", None)


@pytest.mark.parametrize("bestand, tekst", [
    (io.BytesIO(b"order;artikel\n1;VB"), "geen export"),
    (io.BytesIO(b"\xff\xfe\x00"), "geen export"),
    (_export(REGEL, kop=[k for k in KOP if k[0] != "Datum nodig"]), "Niet gevonden: Datum nodig"),
    (_export({**REGEL, "ProductieNummer": "12345/001"}), "al een productienummer"),
    (_export(), "geen orders"),
])
def test_verkeerd_bestand_wordt_geweigerd(bestand, tekst):
    with pytest.raises(levertijd_inlezen.FormaatOnbekend, match=tekst):
        levertijd_inlezen.lees_orders(bestand)


def test_ingelezen_order_zonder_route_krijgt_geen_datum():
    order = _uitkomst(levertijd_inlezen.lees_orders(_export(REGEL)))["orders"][0]
    assert order["status"] == "onvolledig" and order["leverdatum"] is None
    assert "Geen machines en uren" in order["ontbreekt"][0]


# ---------------- Toegang ----------------
def test_pagina_staat_direct_na_productieplanning():
    verspaning = PRODUCTIE_MENU["Verspaning"]
    assert verspaning.index(PAGINA) == verspaning.index("paginas/planning.py") + 1
    assert PAGINA in menu_indeling(True, True, True)["Verspaning"]


def test_bestaande_gebruiker_krijgt_de_pagina_niet_vanzelf():
    """Ook wie eerder alle pagina's kreeg, ziet de nieuwe pas als de beheerder hem toewijst."""
    import streamlit as st

    eerder_alles = [p for p in toewijsbare_paginas() if p != PAGINA]
    db = NepSupabase({"gebruikers_toegang": [
        {"email": "oud@voorbeeld.nl", "paginas": eerder_alles, "mag_stoppen": True, "mag_plaatsen": True},
        {"email": "nieuw@voorbeeld.nl", "paginas": [PAGINA], "mag_stoppen": False, "mag_plaatsen": False},
    ]})
    st.session_state["supabase"] = db
    try:
        def menu(email):
            paginas, fout = gebruikers.eigen_paginas(email)
            assert fout is None
            return [b for lijst in menu_indeling(False, False, False, paginas).values() for b in lijst]

        assert PAGINA not in menu("oud@voorbeeld.nl") and "paginas/planning.py" in menu("oud@voorbeeld.nl")
        assert menu("onbekend@voorbeeld.nl") == []
        assert menu("nieuw@voorbeeld.nl") == [PAGINA]
    finally:
        del st.session_state["supabase"]


# ---------------- De pagina ----------------
def _pagina(monkeypatch, beheerder=True, zichtbaar=(), orders=None):
    """De pagina met verzonnen invoer; bewaard = {'wip_max': ...}, 'keren' telt de berekeningen."""
    bewaard = {"wip_max": None, "vertanden": None, "keren": 0}

    def verzamel(vandaag=None):
        bewaard["keren"] += 1
        return _invoer(bewaard["wip_max"], bewaard["vertanden"])

    monkeypatch.setattr(levertijd_gegevens, "verzamel", verzamel)
    monkeypatch.setattr(levertijd_gegevens, "bewaar_wip_max", lambda hal, vertanden: bewaard.update(wip_max=hal, vertanden=vertanden))
    if orders is not None:
        monkeypatch.setattr(levertijd_inlezen, "lees_orders", lambda _bestand: orders)
    at = AppTest.from_file(str(MAP / PAGINA), default_timeout=60)
    at.session_state["is_beheerder"] = beheerder
    at.session_state["zichtbare_paginas"] = set(zichtbaar)
    return at, bewaard


def _html(at):
    return " ".join(h.value for h in at.get("html"))


def _upload_en_bereken(at):
    at.file_uploader(key="lt_bestand").upload("orders.txt", b"verzonnen", "text/plain").run()
    return at.button(key="lt_bereken").click().run()


def test_pagina_zonder_orders_toont_huidige_planning(monkeypatch):
    at, _ = _pagina(monkeypatch)
    at.run()
    assert not at.exception
    assert at.title[0].value == "Levertijd berekenen"
    html = _html(at)
    assert "Machinebezetting nu" in html and "WIP op de vloer" in html
    assert "Voorstel per order" not in html
    assert at.button(key="lt_bereken").disabled
    assert not at.get("download_button")


def test_onbekend_formaat_geeft_nette_melding(monkeypatch):
    at, _ = _pagina(monkeypatch)
    at.run()
    _upload_en_bereken(at)
    assert not at.exception and not at.error
    assert "geen export met te produceren orders" in at.info[0].value
    assert "Machinebezetting nu" in _html(at)


def test_voorstel_blijft_staan_zonder_opnieuw_rekenen(monkeypatch):
    at, bewaard = _pagina(monkeypatch, orders=_orders())
    at.run()
    _upload_en_bereken(at)
    assert not at.exception
    assert "Voorstel per order" in _html(at) and len(at.get("download_button")) == 1
    assert "3 orders gelezen" in " ".join(t.value for t in at.text)
    assert "Er verandert niets in Bemet" in " ".join(c.value for c in at.caption)
    keren = bewaard["keren"]
    at.run()  # zoals na het downloaden
    assert bewaard["keren"] == keren and "Voorstel per order" in _html(at)


def test_orders_buiten_de_verspaning_in_eigen_tab(monkeypatch):
    assert not levertijd_inlezen.is_verspaning("S.VB.1") and not levertijd_inlezen.is_verspaning("F.PM.VB")
    assert levertijd_inlezen.is_verspaning("F.KWL.VB")
    los = {"order": "9", "artikel": "S.VB<b>", "omschrijving": "Set bouten", "aantal": 5, "gewenst": None,
           "verspaning": False, "bemet_werkdagen": 20, "stappen": []}
    at, _ = _pagina(monkeypatch, orders=[*_orders(), los])
    at.run()
    _upload_en_bereken(at)
    assert not at.exception and not at.error
    assert [t.label for t in at.tabs] == ["Voorstel per order (3)", "Niet via verspaning (1)"]
    assert "Set bouten" in _html(at) and "S.VB<b>" not in _html(at) and "20 werkdagen" in _html(at)
    assert "4 orders gelezen" in " ".join(t.value for t in at.text)
    boek = openpyxl.load_workbook(io.BytesIO(maak_excel(_uitkomst(), [los])))
    assert boek["Niet via verspaning"].max_row == 2 and boek["Voorstel"].max_row == 4


def test_wip_opslaan_rekent_opnieuw(monkeypatch):
    at, bewaard = _pagina(monkeypatch, orders=_orders())
    at.run()
    _upload_en_bereken(at)
    assert at.number_input(key="lt_wip_max").value is None
    at.number_input(key="lt_wip_max").set_value(20).run()
    at.number_input(key="lt_wip_vertanden").set_value(8).run()
    at.button(key="lt_wip_opslaan").click().run()
    assert not at.exception
    assert (bewaard["wip_max"], bewaard["vertanden"]) == (20, 8)
    assert "Maximum 8<" in _html(at) and "Maximum 20" in _html(at) and "Voorstel per order" in _html(at)
    assert "opgeslagen" in at.success[0].value


def test_wip_instelling_alleen_voor_de_beheerder(monkeypatch):
    at, _ = _pagina(monkeypatch, beheerder=False, zichtbaar=[PAGINA])
    at.run()
    assert not at.exception and not at.error
    assert "WIP op de vloer" in _html(at)
    assert not at.number_input and "lt_wip_opslaan" not in [b.key for b in at.button]


def test_zonder_toewijzing_blijft_de_pagina_dicht(monkeypatch):
    at, bewaard = _pagina(monkeypatch, beheerder=False, zichtbaar=["paginas/planning.py"])
    at.run()
    assert "geen toegang" in at.error[0].value
    assert not at.title and bewaard["keren"] == 0


def test_fout_bij_ophalen_geeft_melding(monkeypatch):
    at, _ = _pagina(monkeypatch)

    def kapot(vandaag=None):
        raise RuntimeError("geen verbinding")

    monkeypatch.setattr(levertijd_gegevens, "verzamel", kapot)
    at.run()
    assert not at.exception and "geen verbinding" in at.error[0].value


def test_pagina_met_de_echte_gegevensstap_en_nep_database():
    """Alles samen: weekbezetting uit de (nep-)database, en de maximale WIP echt bewaren."""
    week = levertijd_gegevens.weken_vanaf(dt.date.today())[1]
    db = NepSupabase({
        "gegevens": [{"naam": "weekbezetting", "bijgewerkt": "2026-12-01T10:00:00+00:00", "data": [
            {"plaats": "FR001", "week": week, "uren": 25, "productienummer": "VB-1", "artikel": "VB"}]}],
        "order_starts": [], "afkeur_registraties": [], "stilstanden": [],
    })
    at = AppTest.from_file(str(MAP / PAGINA), default_timeout=60)
    at.session_state["supabase"] = db
    at.session_state["gebruiker"] = "beheerder@voorbeeld.nl"
    at.session_state["is_beheerder"] = True
    at.run()
    assert not at.exception and not at.error
    assert "FR001 H50-1" in _html(at) and "Maximum 55" in _html(at)
    at.number_input(key="lt_wip_max").set_value(12).run()
    at.button(key="lt_wip_opslaan").click().run()
    assert not at.exception and "Maximum 12" in _html(at)
    bewaard = [r for r in db.tabellen["gegevens"] if r["naam"] == "levertijd_instellingen"]
    assert bewaard[0]["data"] == [{"wip_max": 12, "wip_vertanden_max": 25}]
