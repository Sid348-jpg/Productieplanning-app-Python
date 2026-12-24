from utils.stelling_indeling import (
    NIVEAUS, REKKEN, alle_locaties, bundel_kenmerk, bundel_regels, controleer_bundel, locaties_van, ontleed,
    zoek_locaties,
)
from utils.plattegrond_tekening import bovenaanzicht
from utils.stelling_indeling import bakgroep_van, bakken_van_groep, kaart_naam
from utils.stelling_tekening import bakken_groot, vooraanzicht

# Voorbeeldgegevens (verzonnen)
BUNDEL = {"id": 1, "artikelnummer": "", "omschrijving": "", "materiaalsoort": "C45", "po_nummer": "PO-VB-1",
          "diameter": 60, "lengte": 6000, "aantal": 12}
TWEEDE = {"id": 2, "artikelnummer": "VB-ART", "omschrijving": "", "materiaalsoort": "42CrMo4", "po_nummer": "",
          "diameter": 25, "lengte": 3000, "aantal": 7}
BAKKEN = {"VSA-01-1": [BUNDEL, TWEEDE]}


def test_locatiecodes():
    assert REKKEN["VSA"] == 6 and NIVEAUS == 6
    assert len(locaties_van("VSA")) == 36
    assert len(alle_locaties()) == len(set(alle_locaties()))
    assert ontleed("vsa-02-3") == {"rek": "VSA", "vak": 2, "niveau": 3}
    assert ontleed("VSA-06-6") is not None
    assert ontleed("VSA-07-1") is None
    assert ontleed("VSA-01-7") is None
    assert ontleed("onzin") is None


def test_zoeken_op_soort_diameter_en_locatie():
    assert zoek_locaties(BAKKEN, "c45") == {"VSA-01-1"}
    assert zoek_locaties(BAKKEN, "Ø60") == {"VSA-01-1"}
    assert zoek_locaties(BAKKEN, "60") == {"VSA-01-1"}
    assert zoek_locaties(BAKKEN, "6") == set()
    assert zoek_locaties(BAKKEN, "po-vb") == {"VSA-01-1"}
    assert zoek_locaties(BAKKEN, "crmo") == {"VSA-01-1"}
    assert zoek_locaties(BAKKEN, "vsb-02") == {f"VSB-02-{n}" for n in range(1, NIVEAUS + 1)}
    assert zoek_locaties(BAKKEN, "  ") == set()


def test_bundel_regels_en_controle():
    assert bundel_regels(BUNDEL) == ("Ø60 C45", "12 st · 6 m")
    assert bundel_kenmerk(BUNDEL) == "PO PO-VB-1"
    assert bundel_kenmerk(TWEEDE) == "art. VB-ART"
    assert bundel_regels({"diameter": 25.5, "materiaalsoort": "", "aantal": 3, "lengte": 2500}) == ("Ø25.5", "3 st · 2.5 m")
    assert controleer_bundel("C45", 60, 6000, 12) == []
    assert len(controleer_bundel("", 0, 0, 0)) == 4
    assert controleer_bundel("C45", 60, 7000, 1) == ["Langer dan 6 m past niet in de stelling."]


def test_bovenaanzicht_echte_plattegrond():
    html = bovenaanzicht(BAKKEN)
    assert "<svg" in html and "min-width:1100px" in html
    assert 'data-kies="rek:VSA"' in html and 'data-kies="rek:VSB"' in html
    assert html.index("HEC500D 2") < html.index("H50-3") < html.index("H50-2") < html.index("H50-1")
    assert html.index("Sprint 65-3") < html.index("Sprint 65-1") < html.index("Sprint 50")
    assert html.index("P200") < html.index("P90") < html.index("P60")  # bovenste rij P200, onder P90 en P60
    assert html.index("Star SR38-2") < html.index("Star SR38-1") and html.count("DR0043") >= 2
    # werkende robots bewegen (arm 3x + product): 2 KUKA en 4 UR10
    assert html.count("<animateTransform") == 6 * 4
    assert html.count("UR10 robot (werkt)") == 2 and html.count("UR10 robot (under construction)") == 2
    # banner "under construction": KUKA boven de P90 en de UR10's bij de Star SR38-1 en -2
    assert html.count("UNDER CONSTRUCTION") == 3 and html.count("KUKA robot (under construction)") == 1
    # UR10 boven de SR38-2 en 65-3, onder de SR38-1 en 65-2
    assert html.index("CTX400") < html.index("HEC500D 1") < html.index("breed looppad") < html.index("Ruw gietwerk")
    # de 6 werkende robots zijn klikbaar (storing/onderhoud) en hebben een lampje; de KUKA "later" niet
    from utils.stelling_indeling import ROBOTS
    for naam in ROBOTS:
        assert f'data-kies="machine:{naam}"' in html, naam
    assert "KUKA robot (later)" in html and "machine:KUKA H50-1" not in html and "Halffabricaten" in html and "Gietwerk te wassen" in html
    assert '"rek zoek"' in bovenaanzicht(BAKKEN, {"VSA-01-1"})
    # medewerker met stapelkar loopt over het heftruckpad (1 route, binnen de tekening)
    assert html.count("<animateMotion") == 1 and "Medewerker met stapelkar" in html
    assert html.index("<animateMotion") < html.rindex("</svg>")


def test_route_medewerker_staat_stil_bij_de_plekken():
    from utils.plattegrond_tekening import _route_tijden
    tijden, plekken, duur = _route_tijden([(0, 0), (60, 0), (60, 60)], {0, 2}, snel=60, wacht=1)
    assert duur == 4  # 1 s stil, 2 s lopen, 1 s stil
    assert tijden.split(";") == ["0.0000", "0.2500", "0.5000", "0.7500", "1.0000"]
    assert plekken.split(";") == ["0.0000", "0.0000", "0.5000", "1.0000", "1.0000"]


def test_vooraanzicht_klikbaar_en_tekst_veilig():
    html = vooraanzicht("VSA", {"VSA-01-1": [{"materiaalsoort": "<b>X</b>", "diameter": 40, "lengte": 3000, "aantal": 1}]})
    assert 'data-kies="loc:VSA-01-1"' in html and 'data-kies="loc:VSA-06-6"' in html
    assert "<b>X</b>" not in html and "&lt;b&gt;X&lt;/b&gt;" in html
    assert "1 × 3 m" in html


def test_vooraanzicht_meerdere_bundels_als_cirkels():
    html = vooraanzicht("VSA", BAKKEN)
    assert html.count("<circle") == 12 + 7
    assert "PO PO-VB-1" in html and "art. VB-ART" in html
    veel = vooraanzicht("VSA", {"VSA-01-1": [{**BUNDEL, "aantal": 500}]})
    assert veel.count("<circle") == 40


# ---------- Dashboard: bakken, pallets en klikbare machines ----------
from pathlib import Path  # noqa: E402

from streamlit.testing.v1 import AppTest  # noqa: E402

from tests.nep_supabase import NepSupabase  # noqa: E402
from utils.gebruikers import schone_paginas  # noqa: E402
from utils.stelling_indeling import (  # noqa: E402
    VLOERPLEKKEN, controleer_drager, item_titel, plek_info,
)
from utils.stelling_opslag import per_locatie  # noqa: E402

BAK = {"id": 5, "locatie": "HALF-01", "soort": "bak", "artikelnummer": "VB-HALF", "po_nummer": "PO-VB-9", "aantal": 2}
PALLET = {"id": 6, "locatie": "VSA-01-2", "soort": "pallet", "artikelnummer": "VB-GIET", "po_nummer": "", "aantal": 1}
PAGINA = str(Path(__file__).resolve().parent.parent / "paginas" / "stellingen.py")


def test_plekken_op_de_vloer_en_in_de_stelling():
    assert plek_info("vsa-02-3")["soorten"] == ["materiaal", "bak", "pallet"]
    assert plek_info("HALF-01")["soorten"] == ["bak"]
    assert plek_info("FR001-HUIS")["soorten"] == ["pallet"]
    assert plek_info("GIET-3")["soorten"] == ["pallet"]
    assert plek_info("WAS001-3")["soorten"] == ["bak"]
    assert plek_info("HALF-11") is None and plek_info("onzin") is None
    assert len([c for c in VLOERPLEKKEN if c.startswith("HALF-")]) == 10
    assert set(VLOERPLEKKEN) <= set(alle_locaties())


def test_wasgedeelte_en_gereed_product():
    from utils.plattegrond_tekening import bovenaanzicht
    from utils.stelling_indeling import is_gereed_plek

    assert plek_info("GIET-4")["soorten"] == ["pallet"] and plek_info("GIET-5") is None
    assert plek_info("WAS001-6")["soorten"] == ["bak"] and plek_info("WAS001-7") is None
    assert plek_info("GEREED-8")["soorten"] == ["bak"] and plek_info("GEREED-9") is None
    assert is_gereed_plek("GEREED-1") and not is_gereed_plek("HALF-01")
    svg = bovenaanzicht({})
    assert "heftruckpad" in svg and "Gereed product" in svg
    assert svg.count('data-kies="bakken:GIET"') == 4 and 'data-kies="loc:GIET-4"' not in svg  # pallets: ook de groep
    assert 'data-kies="bakken:RG"' in svg and 'data-kies="loc:RG-' not in svg
    assert svg.count('data-kies="bakken:GEREED"') == 8 and svg.count('data-kies="bakken:WAS001"') == 6


def test_uitbesteed_bakken_met_artikelnummer():
    assert plek_info("SABO-6")["soorten"] == ["bak"] and plek_info("SABO-7") is None
    assert bakgroep_van("ZINK-1") == "ZINK" and len(bakken_van_groep("BODY")) == 6
    bak = {**BAK, "locatie": "SABO-1", "artikelnummer": "F.TW10.01.SL06IH"}
    svg = bovenaanzicht(per_locatie([], [bak], {}))
    assert "Uitbesteed (nu weg)" in svg and svg.count('data-kies="bakken:SABO"') == 6
    assert ">F.TW10</text>" in svg and ">SL06IH</text>" in svg


def test_bak_en_pallet_tekst_en_controle():
    assert item_titel(BAK) == "2 bakken · art. VB-HALF · PO PO-VB-9"
    assert item_titel(PALLET) == "1 pallet · art. VB-GIET"
    assert controleer_drager("VB-HALF", 2) == []
    assert controleer_drager("", 1) and controleer_drager("VB", 0) and controleer_drager("VB", 1.5)


def test_per_locatie_bundels_en_dragers_samen():
    inhoud = per_locatie([{**BUNDEL, "locatie": "VSA-01-2"}], [BAK, PALLET], {"VB-GIET": "Gietdeel"})
    assert [i["soort"] for i in inhoud["VSA-01-2"]] == ["materiaal", "pallet"]
    assert inhoud["VSA-01-2"][1]["omschrijving"] == "Gietdeel"
    assert zoek_locaties(inhoud, "vb-half") == {"HALF-01"}


def test_plattegrond_machines_en_plekken_klikbaar():
    inhoud = per_locatie([], [BAK], {})
    svg = bovenaanzicht(inhoud)
    assert 'data-kies="machine:H50-1"' in svg and 'data-kies="machine:Sprint 65-2"' in svg
    assert 'data-kies="bakken:HALF"' in svg and 'data-kies="bakken:FR001"' in svg  # bak/pallet opent de groep
    assert 'data-kies="bakken:GEREED"' in svg and 'data-kies="bakken:WAS001"' in svg
    assert 'data-kies="loc:HALF-01"' not in svg
    assert "VB-HALF" in svg and "2 bakken" in svg  # gevulde bak met etiket
    voor = vooraanzicht("VSA", per_locatie([], [PALLET], {}))
    assert "VB-GIET" in voor and "1 pallet" in voor


def test_oude_dashboard_wordt_plattegrond():
    assert schone_paginas(["paginas/startscherm.py"]) == ["paginas/stellingen.py"]


def _dashboard(zichtbaar, mag_plaatsen=False):
    db = NepSupabase({"verspaning_bundels": [], "verspaning_dragers": [BAK], "bemet_aanpassingen": []})
    at = AppTest.from_file(PAGINA, default_timeout=60)
    at.session_state["supabase"] = db
    at.session_state["is_beheerder"] = False
    at.session_state["gebruiker"] = "collega@voorbeeld.nl"
    at.session_state["mag_stoppen"] = False
    at.session_state["mag_plaatsen"] = mag_plaatsen
    at.session_state["zichtbare_paginas"] = set(zichtbaar)
    return at.run()


def test_dashboard_laadt_zonder_fouten():
    at = _dashboard({"paginas/stellingen.py"})
    assert not at.exception
    assert not at.warning  # beide tabellen gelezen


def test_machine_knoppen_volgens_rechten():
    from components.order_actie import MACHINE_CODES
    from data.onderhoud import ONDERHOUD_MACHINES
    from utils.stelling_indeling import machine_acties

    namen = {n for _g, _p, n, _s in ONDERHOUD_MACHINES}
    alles = {"paginas/planning.py", "paginas/storingen.py", "paginas/onderhoud.py"}
    assert machine_acties("H50-1", alles, True, MACHINE_CODES, namen) == [
        "starten", "stoppen", "storing", "onderhoud", "wekelijks"]
    assert machine_acties("H50-1", alles, False, MACHINE_CODES, namen) == ["starten", "storing", "onderhoud", "wekelijks"]
    assert machine_acties("H50-1", {"paginas/storingen.py"}, True, MACHINE_CODES, namen) == ["storing", "onderhoud"]
    assert machine_acties("H50-1", set(), True, MACHINE_CODES, namen) == []
    assert "wekelijks" not in machine_acties("Habrama", alles, True, MACHINE_CODES, namen)  # niet op de onderhoudslijst
    for naam in ("Sprint 65-2", "Star SR38-1", "WAS001", "Eisele", "Kasto", "P200"):
        assert "starten" in machine_acties(naam, alles, True, MACHINE_CODES, namen), naam


def test_vanaf_dashboard_storing_en_afvinklijst_open_met_machine():
    """Zoals na een tik op 'Storing melden' / 'Wekelijks onderhoud' in het machinevenster."""
    from components.venster import AFVINKLIJST, STILSTAND_MELDEN

    map_ = Path(__file__).resolve().parent.parent / "paginas"
    db = NepSupabase({"storingen": [], "order_starts": [], "order_verplaatsingen": []})
    at = AppTest.from_file(str(map_ / "storingen.py"), default_timeout=30)
    at.secrets["STORING_MELDERS"] = []
    at.session_state["supabase"] = db
    at.session_state["open_venster"] = {"naam": STILSTAND_MELDEN, "gegevens": {}}
    at.session_state["sm_plaats"] = "DR0042"
    at.session_state["sm_machine"] = "Sprint 65-2"
    at.session_state["sm_soort"] = "Storing"
    at.run()
    assert not at.exception
    assert at.selectbox(key="sm_plaats").value == "DR0042"
    assert at.selectbox(key="sm_machine").value == "Sprint 65-2"

    db = NepSupabase({"onderhoud_controles": [], "onderhoud_verantwoordelijken": [], "storingen": []})
    at = AppTest.from_file(str(map_ / "onderhoud.py"), default_timeout=30)
    at.session_state["supabase"] = db
    at.session_state["open_venster"] = {"naam": AFVINKLIJST, "gegevens": {"machine": "H50-1"}}
    at.run()
    assert not at.exception
    assert any("H50-1" in m.value for m in at.markdown)


def test_lichtgrijze_looppaden_tussen_de_kaarten():
    from utils.plattegrond_tekening import GANG, GANGEN, bovenaanzicht
    html = bovenaanzicht({})
    assert html.count(f'fill="{GANG}"') == len(GANGEN)


def test_bakgroep_groot_leesbaar_en_klikbaar():
    assert bakgroep_van("half-03") == "HALF" and bakgroep_van("GEREED-1") == "GEREED"
    assert bakgroep_van("FR001-DEKSEL") == "FR001" and bakgroep_van("VSA-01-1") is None
    assert bakgroep_van("GIET-2") == "GIET" and bakgroep_van("RG-03-2") == "RG"
    assert bakken_van_groep("FR001") == ["FR001-HUIS", "FR001-DEKSEL"]
    rg_codes = bakken_van_groep("RG", 2)  # alleen de getekende plekken, bovenste rij eerst
    assert rg_codes == ["RG-01-3", "RG-02-3", "RG-01-2", "RG-02-2", "RG-01-1", "RG-02-1"]
    assert [kaart_naam(c) for c in ("HALF-03", "GIET-2", "RG-03-2", "FR001-HUIS")] == ["Bak 3", "Pallet 2", "Pallet 3.2", "Huis"]
    codes = bakken_van_groep("HALF")
    assert codes[0] == "HALF-01" and len(codes) == 10
    inhoud = per_locatie([], [BAK], {"VB-HALF": "Halfdeel"})
    html = bakken_groot(codes, inhoud, gekozen="HALF-02", duur_van=lambda b: "2 u")
    assert html.count('data-kies="loc:HALF-') == 10
    assert "VB-HALF" in html and "Halfdeel" in html and "PO PO-VB-9 · 2 bakken" in html and "staat er 2 u" in html
    assert 'class="bak gekozen"' in html and 'class="bak vol"' in html


def test_robots_alleen_storing_en_onderhoud():
    from components.order_actie import MACHINE_CODES
    from utils.stelling_indeling import ROBOT_INFO, ROBOTS, machine_acties

    alles = {"paginas/planning.py", "paginas/storingen.py", "paginas/onderhoud.py"}
    for naam in ROBOTS:
        assert machine_acties(naam, alles, True, MACHINE_CODES, {naam}) == ["storing", "onderhoud"], naam
        assert machine_acties(naam, {"paginas/planning.py"}, True, MACHINE_CODES, set()) == []
    assert len({code for code, _s, _a in ROBOTS.values()}) == len(ROBOTS) and set(ROBOT_INFO) == {c for c, _s, _a in ROBOTS.values()}
    assert not set(ROBOT_INFO) & set(MACHINE_CODES)  # geen bewerkingsplaats in de planning


def test_robot_lampje():
    from utils.planning_kaarten import BLAUW, robot_lamp
    from utils.status import IN_PRODUCTIE, ONDERHOUD, STORING
    from utils import kaart_stijl as ks

    assert robot_lamp("") == ks.GROEN and robot_lamp(IN_PRODUCTIE) == ks.GROEN
    assert robot_lamp(STORING) == ks.ROOD and robot_lamp(ONDERHOUD) == BLAUW
    assert robot_lamp("", in_aanbouw=True) == ks.GRIJS
    assert robot_lamp(STORING, in_aanbouw=True) == ks.ROOD
    html = bovenaanzicht({}, toestand={"KUKA Eisele": {"lamp": ks.ROOD, "orders": []}})
    assert f'fill="{ks.ROOD}" stroke="#212121"' in html or ks.ROOD in html


def test_robot_plaatje_in_storingen():
    from components import robot_tekening
    for soort in ("KUKA", "UR10"):
        html = robot_tekening.plaatje_img(soort, "#D0323A")
        assert html.startswith("<img") and "base64" in html


def test_dashboard_paneel_op_telefoon(monkeypatch):
    """Op een telefoon opent een tik een paneel in de pagina (geen zwevend venster); Plaatsen heeft een artikelfilter."""
    from components import venster

    monkeypatch.setattr(venster, "op_aanraakscherm", lambda: True)
    db = NepSupabase({"verspaning_bundels": [], "verspaning_dragers": [], "bemet_aanpassingen": []})
    at = AppTest.from_file(PAGINA, default_timeout=60)
    at.session_state["supabase"] = db
    at.session_state["is_beheerder"] = False
    at.session_state["gebruiker"] = "collega@voorbeeld.nl"
    at.session_state["mag_stoppen"] = False
    at.session_state["mag_plaatsen"] = True
    at.session_state["zichtbare_paginas"] = {"paginas/stellingen.py"}
    at.session_state["open_venster"] = {"naam": "dashboard_locatie", "gegevens": {"code": "GEREED-1"}}
    at.run()
    assert not at.exception
    assert any(k.label == "" and k.key == "venster_paneel_sluiten" for k in at.button)
    assert "Locatie" in [m.value for m in at.markdown if m.value.startswith("####")][0]


def test_huis_deksel_vraagt_e_artikel():
    assert controleer_drager("E.HS.KL300", 1, "FR001-HUIS") == []
    assert controleer_drager("e.hs.kl300", 1, "FR004-DEKSEL") == []
    assert controleer_drager("F.HS.KL300", 1, "FR002-HUIS")
    assert controleer_drager("F.HS.KL300", 1, "HALF-01") == []


def test_klaar_voor_p200_blok_met_8_bakplekken():
    from utils.plattegrond_tekening import bovenaanzicht
    assert bakken_van_groep("P200") == [f"P200-{nr}" for nr in range(1, 9)]
    assert plek_info("P200-1")["soorten"] == ["bak"] and plek_info("P200-9") is None
    bak = dict(BAK, locatie="P200-6")
    svg = bovenaanzicht({"P200-6": [bak]})
    assert "Klaar voor P200" in svg and 'data-kies="bakken:P200"' in svg
    assert "rotate(-90" in svg.split("Klaar voor P200, bak 6", 1)[1].split('<g class="plek', 1)[0]  # gedraaide bak
