# Rooktest voor de pagina Gereedschap testen (paginas/gereedschap.py):
# proeftest invullen, berekening, benchmark kiezen, opslaan, score in Overzicht.
# Werkt met een nep-database (tests/nep_supabase.py), nooit met de echte Supabase.
from pathlib import Path
from types import SimpleNamespace

from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase, _Antwoord, _Opslag
from utils import gereedschap_overzicht as ov

PAGINA = str(Path(__file__).resolve().parent.parent / "paginas" / "gereedschap.py")


class _OpslagMetUpload(_Opslag):
    def __init__(self):
        self.geupload = []

    def upload(self, pad, inhoud, opties):
        self.geupload.append(pad)
        return {"path": pad}


class _NepAuth:
    def get_user(self):
        return SimpleNamespace(user=SimpleNamespace(email="operator@example.invalid"))


# Voorraad (LM_MAT) met twee F-artikelen en één P-artikel
VOORRAAD = {"naam": "voorraad", "bijgewerkt": "2026-12-01T08:00:00+00:00", "data": [
    {"artikelnummer": "F.1001", "omschrijving": "As 40 mm"},
    {"artikelnummer": "F.1002", "omschrijving": "Tandwiel z=32"},
    {"artikelnummer": "P.5000", "omschrijving": "Plaat"},
]}


class _NepGereedschapDb(NepSupabase):
    """Nep-database met de functie gereedschap_benchmark_instellen
    (zie sql/2026-12-gereedschap-benchmark.sql)."""

    def __init__(self):
        super().__init__({"gereedschap_testen": [], "gereedschap_parameters": [],
                          "leveranciers": [], "gegevens": [VOORRAAD]})
        self.storage = _OpslagMetUpload()
        self.auth = _NepAuth()

    def rpc(self, naam, p):
        assert naam == "gereedschap_benchmark_instellen"
        assert p.get("p_benchmark_id") != p["p_test_id"]
        for rij in self.tabellen["gereedschap_testen"]:
            if str(rij["id"]) == p["p_test_id"]:
                if p.get("p_is_benchmark") is not None:
                    rij["is_benchmark"] = p["p_is_benchmark"]
                if p.get("p_benchmark_wissen"):
                    rij["benchmark_id"] = None
                elif p.get("p_benchmark_id") is not None:
                    rij["benchmark_id"] = int(p["p_benchmark_id"])
        return SimpleNamespace(execute=lambda: _Antwoord(None))


def _start(db):
    # Onthouden tests uit een eerdere test vergeten (cache van laad_tests)
    from utils import gereedschap_opslag as op
    op.laad_tests.clear()
    op.laad_leveranciers.clear()
    op.laad_parameters.clear()
    at = AppTest.from_file(PAGINA, default_timeout=30)
    at.session_state["supabase"] = db
    at.session_state["is_beheerder"] = False  # iedereen mag een benchmark kiezen
    at.run()
    assert not at.exception
    return at


def _vul_draaien_in(at, nr, leverancier, vc, standtijd, prijs):
    at.selectbox(key=f"gt_soort_Draaien_{nr}").set_value("Voordraaien")
    at.selectbox(key=f"gt_leverancier_{nr}").set_value("+ Nieuw...").run()
    at.text_input(key=f"gt_leverancier_nieuw_{nr}").set_value(leverancier)
    at.selectbox(key=f"gt_type_{nr}").set_value("Wisselplaat")
    at.selectbox(key=f"gt_artikel_{nr}").set_value("F.1001")
    at.selectbox(key=f"gt_plaats_{nr}").set_value("Sprint 65-3")
    at.number_input(key=f"gt_serie_{nr}").set_value(500)
    at.number_input(key=f"gt_vc_{nr}").set_value(vc)
    at.number_input(key=f"gt_voeding_f_{nr}").set_value(0.25)
    at.number_input(key=f"gt_snedediepte_ap_{nr}").set_value(2.0)
    at.number_input(key=f"gt_diameter_{nr}").set_value(60.0)
    at.number_input(key=f"gt_snijlengte_{nr}").set_value(100.0)
    at.number_input(key=f"gt_standtijd_{nr}").set_value(standtijd)
    at.number_input(key=f"gt_snijkanten_{nr}").set_value(4)
    at.number_input(key=f"gt_prijs_{nr}").set_value(prijs)
    at.run()
    assert not at.exception


def _uitleg_overzicht(at):
    return " ".join(c.value for c in at.caption)


def _metric(at, label):
    return next(m for m in at.metric if m.label == label)


def _klik_opslaan(at):
    next(b for b in at.button if b.label == "Test opslaan").click().run()
    assert not at.exception
    at.run()  # zoals in de browser: pagina opnieuw met de nieuwe gegevens


def _sla_benchmark_op(at, nr=0):
    _vul_draaien_in(at, nr, "Sandvik", 220.0, 120.0, 12.0)
    at.checkbox(key=f"gt_benchmark_{nr}").check().run()
    _klik_opslaan(at)


def test_benchmark_opslaan_en_vergelijken():
    db = _NepGereedschapDb()
    at = _start(db)

    # 1. Benchmark: huidig gereedschap (door een gewone gebruiker)
    _vul_draaien_in(at, 0, "Sandvik", 220.0, 120.0, 12.0)
    assert _metric(at, "Bewerkingstijd").value == "20,6 sec"
    assert _metric(at, "Spaanvolume Q").value == "110,0 cm³/min"
    assert _metric(at, "Kosten per stuk").value == "0,025 €"
    assert _metric(at, "Prijs per serie").value == "12,50 €"     # 0,025 x 500
    labels = [m.label for m in at.metric]
    assert "Volume per stuk" not in labels and "Totaal volume per snijkant" not in labels
    # Geen Ra en kwaliteit meer in het formulier
    assert not [n for n in at.number_input if "Ra" in n.label]
    assert not [s for s in at.selectbox if s.label == "Kwaliteit"]
    # Materiaal: nieuw invullen
    at.selectbox(key="gt_materiaal_0").set_value("+ Nieuw...").run()
    at.text_input(key="gt_materiaal_nieuw_0").set_value("42CrMo4").run()
    at.checkbox(key="gt_benchmark_0").check().run()
    _klik_opslaan(at)

    testen = db.tabellen["gereedschap_testen"]
    assert len(testen) == 1 and testen[0]["is_benchmark"] is True
    assert testen[0]["benchmark_id"] is None
    assert testen[0]["ingevoerd_door"] == "operator@example.invalid"
    assert testen[0]["artikelnummer"] == "F.1001"
    assert testen[0]["bewerkingsplaats"] == "Sprint 65-3"
    assert testen[0]["materiaal"] == "42CrMo4"
    assert testen[0]["seriegrootte"] == 500
    assert "ruwheid_ra" not in testen[0] and "kwaliteit" not in testen[0]
    assert [l["naam"] for l in db.tabellen["leveranciers"]] == ["Sandvik"]
    assert at.number_input(key="gt_vc_1").value is None  # formulier leeg

    # 2. Proeftest: benchmark kiezen, verschil zien, opslaan met verwijzing
    _vul_draaien_in(at, 1, "Iscar", 250.0, 150.0, 15.0)
    assert not _metric(at, "Bewerkingstijd").delta  # nog niets gekozen
    vergelijk = at.selectbox(key="gt_vergelijk_1")
    assert list(vergelijk.options) == ["Geen benchmark", "Sandvik - Wisselplaat (F.1001, " +
                                       testen[0]["datum"] + ")"]
    vergelijk.set_value(testen[0]).run()
    # 15 / 4 / 150 = 0,025: zelfde kosten per stuk, tijd 12% korter
    assert _metric(at, "Kosten per stuk").delta == "+0% t.o.v. benchmark"
    assert _metric(at, "Bewerkingstijd").delta == "-12% t.o.v. benchmark"
    assert _metric(at, "Prijs per serie").delta == "+0,00 € t.o.v. benchmark"
    _klik_opslaan(at)

    testen = db.tabellen["gereedschap_testen"]
    assert len(testen) == 2
    assert testen[1]["is_benchmark"] is False
    assert testen[1]["benchmark_id"] == testen[0]["id"]

    # 3. Overzicht: score t.o.v. de benchmark (regels voor de AgGrid-tabel)
    regels = {r["leverancier"]: r for r in ov.tabel_regels(testen, testen)}
    proef = regels["Iscar"]
    assert round(proef["score_standtijd"]) == 25      # 150 vs 120 stuks
    assert round(proef["score_kosten"]) == 0
    assert round(proef["score_tijd"]) == -12
    assert round(proef["score_q"]) == 14               # 125 vs 110
    assert proef["vergeleken_met"].startswith("Sandvik")
    assert regels["Sandvik"]["benchmark"] == "✓"
    assert regels["Sandvik"]["vergeleken_met"] == ""
    assert regels["Sandvik"]["score_tijd"] is None

    # 4. Overzicht laadt, met filter op leverancier
    assert "2 van 2 tests" in _uitleg_overzicht(at)
    at.multiselect(key="gt_filter_leverancier").set_value(["Iscar"]).run()
    assert not at.exception
    assert "1 van 2 tests" in _uitleg_overzicht(at)
    assert "1 filter actief" in _uitleg_overzicht(at)
    next(b for b in at.button if b.label == "Wis filters").click().run()
    assert "2 van 2 tests" in _uitleg_overzicht(at)


def test_nieuwe_benchmark_vervangt_die_van_zelfde_artikel_en_soort():
    db = _NepGereedschapDb()
    at = _start(db)
    _sla_benchmark_op(at, 0)
    _vul_draaien_in(at, 1, "Iscar", 250.0, 150.0, 15.0)
    at.checkbox(key="gt_benchmark_1").check().run()
    # Een benchmark zelf wordt niet met een andere benchmark vergeleken
    assert not [s for s in at.selectbox if s.key == "gt_vergelijk_1"]
    _klik_opslaan(at)
    # Zelfde artikel en soort bewerking: maar één benchmark, de nieuwe
    assert [t["is_benchmark"] for t in db.tabellen["gereedschap_testen"]] == [False, True]


def _venster(test_id):
    """Script dat het venster (components/gereedschap_details.py) opent."""
    import streamlit as st
    from components.gereedschap_details import test_details
    from utils import gereedschap_opslag as op

    op.laad_tests.clear()
    tests = op.laad_tests()
    test = next(t for t in tests if t["id"] == test_id)
    test_details(test, tests)


def test_venster_benchmark_instellen():
    db = _NepGereedschapDb()
    at = _start(db)
    # Twee gewone tests, nog geen benchmark
    _vul_draaien_in(at, 0, "Sandvik", 220.0, 120.0, 12.0)
    _klik_opslaan(at)
    _vul_draaien_in(at, 1, "Iscar", 250.0, 150.0, 15.0)
    _klik_opslaan(at)
    sandvik, iscar = db.tabellen["gereedschap_testen"]
    sandvik["parameters"] = {"Koelmiddeldruk": "40"}
    sandvik["fotos"] = ["fotos/a.jpg"]
    sandvik["opmerkingen"] = "Mooie spaan"

    # Venster van Sandvik: alle gegevens, en benchmark aanzetten
    venster = AppTest.from_function(_venster, args=(sandvik["id"],), default_timeout=30)
    venster.session_state["supabase"] = db
    venster.run()
    assert not venster.exception
    tekst = " ".join(m.value for m in venster.markdown)
    for verwacht in ("Koelmiddeldruk", "40", "Snijsnelheid vc (m/min):** 220",
                     "Standtijd per snijkant", "€ 12", "Foto's"):
        assert verwacht in tekst, verwacht
    assert "Mooie spaan" in tekst
    venster.toggle(key=f"gt_det_bm_{sandvik['id']}").set_value(True).run()
    assert not venster.exception
    assert sandvik["is_benchmark"] is True

    # Venster van Iscar: vergelijken met Sandvik, score zichtbaar
    venster = AppTest.from_function(_venster, args=(iscar["id"],), default_timeout=30)
    venster.session_state["supabase"] = db
    venster.run()
    keuze = venster.selectbox(key=f"gt_det_vergelijk_{iscar['id']}")
    assert len(keuze.options) == 2  # geen + Sandvik, niet zichzelf
    keuze.set_value(sandvik).run()
    assert not venster.exception
    assert iscar["benchmark_id"] == sandvik["id"]
    venster.run()
    metrics = {m.label: m for m in venster.metric}
    assert metrics["Tijd"].delta == "-12% t.o.v. benchmark"
    assert metrics["Standtijd"].delta == "+25% t.o.v. benchmark"

    # Weer op "geen benchmark" zetten
    venster.selectbox(key=f"gt_det_vergelijk_{iscar['id']}").select_index(0).run()
    assert iscar["benchmark_id"] is None


def test_opslaan_zonder_leverancier_geeft_melding():
    db = _NepGereedschapDb()
    at = _start(db)
    next(b for b in at.button if b.label == "Test opslaan").click().run()
    assert any("soort bewerking" in e.value for e in at.error)
    at.selectbox(key="gt_soort_Draaien_0").set_value("Nadraaien").run()
    next(b for b in at.button if b.label == "Test opslaan").click().run()
    assert any("leverancier" in e.value for e in at.error)
    assert db.tabellen["gereedschap_testen"] == []


def test_frezen_en_vertanden_laden():
    at = _start(_NepGereedschapDb())
    for bewerking in ("Frezen", "Vertanden"):
        at.selectbox(key="gt_bewerking_0").set_value(bewerking).run()
        assert not at.exception


def test_fotos_uploaden_naar_map_fotos():
    # st.file_uploader is niet te bedienen in AppTest; daarom de uploadfunctie zelf.
    import streamlit as st
    from utils import gereedschap_opslag as op

    db = _NepGereedschapDb()
    st.session_state.supabase = db
    foto = SimpleNamespace(name="Plaat.JPG", type="image/jpeg", getvalue=lambda: b"x")
    zonder_naam = SimpleNamespace(name="camera", type=None, getvalue=lambda: b"y")
    paden = op.upload_fotos([foto, None, zonder_naam])
    assert len(paden) == 2
    assert paden[0].startswith("fotos/") and paden[0].endswith(".jpg")
    assert paden[1].endswith(".jpg")  # camerafoto zonder extensie krijgt .jpg
    assert db.storage.geupload == paden


def test_keuzelijsten_artikel_en_machine():
    at = _start(_NepGereedschapDb())
    artikel = at.selectbox(key="gt_artikel_0")
    # Alleen F-artikelen, met omschrijving
    assert list(artikel.options) == ["F.1001 - As 40 mm", "F.1002 - Tandwiel z=32"]
    machine = at.selectbox(key="gt_plaats_0")
    assert "Sprint 65-3 (DR0042)" in machine.options
    assert "Sprint 65-2 (DR0042)" in machine.options
    assert not [o for o in machine.options if o.startswith("H50")]
    # Bij Frezen de freesmachines
    at.selectbox(key="gt_bewerking_0").set_value("Frezen").run()
    assert "H50-1 (FR001)" in at.selectbox(key="gt_plaats_0").options


def test_grafiek_tabblad():
    db = _NepGereedschapDb()
    at = _start(db)
    assert any("Nog geen benchmark" in i.value for i in at.info)
    _sla_benchmark_op(at, 0)
    assert any("nog geen tests met deze benchmark" in i.value for i in at.info)
    _vul_draaien_in(at, 1, "Iscar", 250.0, 150.0, 15.0)
    at.selectbox(key="gt_vergelijk_1").select_index(1).run()
    _klik_opslaan(at)
    assert not at.exception
    assert at.selectbox(key="gt_grafiek_bm").options[0].endswith("· 1 test")
    koppen = [m.value for m in at.markdown]
    for meting in ("**Standtijd (stuks per snijkant)**", "**Kosten per stuk (€)**",
                   "**Bewerkingstijd (sec)**"):
        assert meting in koppen
    assert len(at.get("vega_lite_chart")) == 3


def test_logo_in_venster_en_overzicht():
    db = _NepGereedschapDb()
    at = _start(db)
    _vul_draaien_in(at, 0, "Sandvik", 220.0, 120.0, 12.0)
    _klik_opslaan(at)
    _vul_draaien_in(at, 1, "Iscar", 250.0, 150.0, 15.0)
    _klik_opslaan(at)
    sandvik, iscar = db.tabellen["gereedschap_testen"]
    # Alleen Sandvik krijgt een logo
    lev = next(l for l in db.tabellen["leveranciers"] if l["naam"] == "Sandvik")
    lev["logo_pad"] = "logos/sandvik.png"
    from utils import gereedschap_opslag as op
    op.laad_leveranciers.clear()

    # Venster: logo bovenaan bij Sandvik, niet bij Iscar
    venster = AppTest.from_function(_venster, args=(sandvik["id"],), default_timeout=30)
    venster.session_state["supabase"] = db
    venster.run()
    assert not venster.exception
    assert len(venster.get("image")) == 1
    venster = AppTest.from_function(_venster, args=(iscar["id"],), default_timeout=30)
    venster.session_state["supabase"] = db
    venster.run()
    assert len(venster.get("image")) == 0

    # Overzicht en formulier laden zonder fout; logo-links per leverancier
    at.run()
    assert not at.exception
    import streamlit as st  # noqa: F401
    links = AppTest.from_function(_logo_links, default_timeout=30)
    links.session_state["supabase"] = db
    links.run()
    assert links.json[0].value == '{"Sandvik": "https://example.invalid/bestand"}'


def _logo_links():
    import json
    import streamlit as st
    from utils import gereedschap_opslag as op
    st.json(json.dumps(op.logo_links()))


def test_snijgegevens_benchmark_in_formulier():
    db = _NepGereedschapDb()
    at = _start(db)
    _sla_benchmark_op(at)            # Sandvik, vc 220
    assert "Kies onderaan een benchmark" in _uitleg_overzicht(at)
    at.selectbox(key="gt_vergelijk_1").select_index(1).run()
    assert not at.exception
    tekst = at.info[0].value
    assert "Sandvik" in tekst and "Snijsnelheid vc (m/min): **220**" in tekst
    assert "Voeding f (mm/omw): **0,250**" in tekst


def test_soort_bewerking_bepaalt_velden_en_opslaan():
    db = _NepGereedschapDb()
    at = _start(db)
    # Draaien: soorten in de keuzelijst
    assert "Insteken" in at.selectbox(key="gt_soort_Draaien_0").options
    at.selectbox(key="gt_soort_Draaien_0").set_value("Insteken").run()
    labels = [n.label for n in at.number_input]
    assert "Insteekdiepte (mm)" in labels and "Steekbreedte (mm)" in labels
    assert "Snijlengte L (mm)" not in labels
    # Frezen: andere soorten
    at.selectbox(key="gt_bewerking_0").set_value("Frezen").run()
    assert at.selectbox(key="gt_soort_Frezen_0").options[-1] == "Draadfrezen"
    at.selectbox(key="gt_soort_Frezen_0").set_value("Boren").run()
    assert "Boordiameter D (mm)" in [n.label for n in at.number_input]
    # Opslaan bewaart de soort
    at.selectbox(key="gt_leverancier_0").set_value("+ Nieuw...").run()
    at.text_input(key="gt_leverancier_nieuw_0").set_value("Gühring")
    at.selectbox(key="gt_type_0").set_value("VHM boor").run()
    _klik_opslaan(at)
    assert db.tabellen["gereedschap_testen"][0]["soort_bewerking"] == "Boren"


def test_meerdere_snedes():
    db = _NepGereedschapDb()
    at = _start(db)
    _vul_draaien_in(at, 0, "Sandvik", 220.0, 120.0, 12.0)
    at.toggle(key="gt_meer_snedes_0").set_value(True).run()
    labels = [n.label for n in at.number_input]
    assert "Snijlengte L (mm)" not in labels and "Snede 1: lengte (mm)" in labels
    at.number_input(key="gt_snede_L_0_0").set_value(100.0)
    at.number_input(key="gt_snede_ap_0_0").set_value(2.0).run()
    # Nieuwe snede krijgt dezelfde waarden; ap aanpassen naar 1
    next(b for b in at.button if b.key == "gt_snede_plus_0").click().run()
    assert at.number_input(key="gt_snede_L_1_0").value == 100.0
    assert at.number_input(key="gt_snede_ap_1_0").value == 2.0
    at.number_input(key="gt_snede_L_1_0").set_value(80.0)
    at.number_input(key="gt_snede_ap_1_0").set_value(1.0).run()
    tekst = " ".join(m.value for m in at.markdown)
    assert "Afgelegde weg: 180,0 mm" in tekst and "60,0 → 54,0 mm" in tekst
    # Derde snede en weer weg
    next(b for b in at.button if b.key == "gt_snede_plus_0").click().run()
    next(b for b in at.button if b.key == "gt_snede_min_0").click().run()
    assert "Snede 3: lengte (mm)" not in [n.label for n in at.number_input]
    _klik_opslaan(at)
    t = db.tabellen["gereedschap_testen"][0]
    assert t["snedes"] == [{"lengte": 100.0, "ap": 2.0}, {"lengte": 80.0, "ap": 1.0}]
    assert t["snijlengte"] == 180.0

    # Venster toont de snedes
    venster = AppTest.from_function(_venster, args=(t["id"],), default_timeout=30)
    venster.session_state["supabase"] = db
    venster.run()
    assert not venster.exception
    tekst = " ".join(m.value for m in venster.markdown)
    assert "Snede 2: L 80 mm, ap 1 mm, D 56 mm" in tekst and "Afgelegde weg: 180 mm" in tekst


def test_spiebaansteken_formulier():
    db = _NepGereedschapDb()
    at = _start(db)
    at.selectbox(key="gt_soort_Draaien_0").set_value("Spiebaansteken").run()
    labels = [n.label for n in at.number_input]
    assert "Ingaand toerental (omw/min)" in labels and "Max. diepte (mm)" in labels
    at.number_input(key="gt_snedediepte_ap_0").set_value(4.0)
    at.number_input(key="gt_toerental_0").set_value(500.0)
    at.number_input(key="gt_voeding_f_0").set_value(0.04).run()
    assert not at.exception
    tekst = " ".join(m.value for m in at.markdown)
    assert "slagen per minuut **1.000**" in tekst and "aantal slagen **200**" in tekst
    assert "**0,020 mm**" in tekst
    assert _metric(at, "Bewerkingstijd").value == "12,0 sec"
    at.selectbox(key="gt_leverancier_0").set_value("+ Nieuw...").run()
    at.text_input(key="gt_leverancier_nieuw_0").set_value("Paul Horn")
    at.selectbox(key="gt_type_0").set_value("Wisselplaat").run()
    _klik_opslaan(at)
    t = db.tabellen["gereedschap_testen"][0]
    assert t["toerental"] == 500.0 and t["soort_bewerking"] == "Spiebaansteken"

    venster = AppTest.from_function(_venster, args=(t["id"],), default_timeout=30)
    venster.session_state["supabase"] = db
    venster.run()
    assert not venster.exception
    tekst = " ".join(m.value for m in venster.markdown)
    assert "Aantal slagen: 200" in tekst and "Slaglengte: 32 mm" in tekst


def test_vertanden_formulier():
    db = _NepGereedschapDb()
    at = _start(db)
    at.selectbox(key="gt_bewerking_0").set_value("Vertanden").run()
    at.selectbox(key="gt_soort_Vertanden_0").set_value("Afwikkelen").run()
    assert "L (mm)" in [n.label for n in at.number_input]
    at.selectbox(key="gt_product_0").set_value("Worm").run()
    assert "Vertandlengte L (mm)" in [n.label for n in at.number_input]
    at.number_input(key="gt_vc_0").set_value(100.0)
    at.number_input(key="gt_voeding_fz_0").set_value(0.1)
    at.number_input(key="gt_aantal_tanden_0").set_value(10)
    at.number_input(key="gt_diameter_0").set_value(63.7)
    at.number_input(key="gt_snijlengte_0").set_value(50.0).run()
    assert not at.exception
    assert _metric(at, "Bewerkingstijd").value == "6,0 sec"
    at.selectbox(key="gt_leverancier_0").set_value("+ Nieuw...").run()
    at.text_input(key="gt_leverancier_nieuw_0").set_value("Gühring")
    at.selectbox(key="gt_type_0").set_value("Wisselplaat").run()
    _klik_opslaan(at)
    t = db.tabellen["gereedschap_testen"][0]
    assert t["vertand_product"] == "Worm" and t["snijlengte"] == 50.0


def test_barcode_wordt_bij_de_test_bewaard_en_vult_later_in():
    db = _NepGereedschapDb()
    at = _start(db)
    at.text_input(key="gt_barcode_getal").set_value("4045 1234").run()  # nieuwe barcode
    assert any("is nieuw" in i.value for i in at.info)
    _vul_draaien_in(at, 0, "Sandvik", 220.0, 120.0, 12.0)
    at.text_input(key="gt_gereedschap_0").set_value("CNMG 120408-PM").run()
    _klik_opslaan(at)
    assert db.tabellen["gereedschap_testen"][0]["barcode"] == "40451234"
    # Zelfde barcode bij een nieuwe test: code, leverancier en type zijn ingevuld
    at.text_input(key="gt_barcode_getal").set_value("40451234").run()
    assert not at.exception
    assert at.text_input(key="gt_gereedschap_1").value == "CNMG 120408-PM"
    assert at.selectbox(key="gt_type_1").value == "Wisselplaat"


def test_overzicht_tegels_per_benchmark_en_aantikken():
    db = _NepGereedschapDb()
    at = _start(db)
    _sla_benchmark_op(at, 0)
    _vul_draaien_in(at, 1, "Iscar", 250.0, 150.0, 15.0)
    at.selectbox(key="gt_vergelijk_1").select_index(1).run()
    _klik_opslaan(at)
    sandvik, iscar = db.tabellen["gereedschap_testen"]
    # Eén kaart voor de vergelijking, met een aanklikbare tegel per test
    knoppen = [b.key for b in at.button if b.key and b.key.startswith("ks_knop_gt_")]
    assert sorted(knoppen) == sorted([f"ks_knop_gt_{sandvik['id']}", f"ks_knop_gt_{iscar['id']}"])
    # Tik op de tegel van Iscar: het venster met alle gegevens opent zonder fout
    at.button(key=f"ks_knop_gt_{iscar['id']}").click().run()
    assert not at.exception


def test_instelblad_kaart_per_benchmark():
    db = _NepGereedschapDb()
    at = _start(db)
    _sla_benchmark_op(at, 0)
    at.selectbox(key="gt_instel_artikel").set_value("F.1001").run()
    assert not at.exception
    teksten = " ".join(h.proto.body for h in at.get("html"))
    assert "Gereedschap" in teksten and "Snijgegevens" in teksten and "Sandvik" in teksten


def test_frezen_snedebreedte_per_snede_en_freesbody():
    db = _NepGereedschapDb()
    at = _start(db)
    at.selectbox(key="gt_bewerking_0").set_value("Frezen").run()
    at.selectbox(key="gt_soort_Frezen_0").set_value("Voorfrezen").run()
    at.selectbox(key="gt_leverancier_0").set_value("+ Nieuw...").run()
    at.text_input(key="gt_leverancier_nieuw_0").set_value("Iscar")
    at.selectbox(key="gt_type_0").set_value("Wisselplaat")
    at.toggle(key="gt_meer_snedes_0").set_value(True).run()
    assert "Snedebreedte ae (mm)" not in [n.label for n in at.number_input]
    for veld, waarde in [("vc", 180.0), ("voeding_fz", 0.1), ("aantal_tanden", 4), ("diameter", 16.0),
                         ("snede_L_0", 200.0), ("snede_ap_0", 3.0), ("snede_ae_0", 8.0),
                         ("serie", 500), ("standtijd", 100.0), ("snijkanten", 4), ("prijs", 12.0),
                         ("platen", 4), ("prijs_body", 350.0)]:
        at.number_input(key=f"gt_{veld}_0").set_value(waarde)
    at.run()
    assert any("prijs én levensduur" in c.value for c in at.caption)
    at.number_input(key="gt_levensduur_body_0").set_value(5000)
    next(b for b in at.button if b.key == "gt_snede_plus_0").click().run()
    assert at.number_input(key="gt_snede_ae_1_0").value == 8.0
    at.number_input(key="gt_snede_ae_1_0").set_value(4.0).run()
    assert not at.exception
    assert _metric(at, "Kosten per stuk").value == "0,190 €"
    assert any("0,120 € + freesbody 0,070 €" in c.value for c in at.caption)
    assert "totale ap" not in " ".join(m.value for m in at.markdown)
    _klik_opslaan(at)
    t = db.tabellen["gereedschap_testen"][0]
    assert t["snedes"] == [{"lengte": 200.0, "ap": 3.0, "ae": 8.0}, {"lengte": 200.0, "ap": 3.0, "ae": 4.0}]
    assert (t["aantal_wisselplaten"], t["prijs_freesbody"], t["levensduur_freesbody"]) == (4, 350.0, 5000)

    # Venster toont en wijzigt de nieuwe gegevens
    venster = AppTest.from_function(_venster, args=(t["id"],), default_timeout=30)
    venster.session_state["supabase"] = db
    venster.run()
    assert not venster.exception
    tekst = " ".join(m.value for m in venster.markdown)
    assert "Snede 2: L 200 mm, ap 3 mm, ae 4 mm" in tekst and "Prijs freesbody:** € 350" in tekst
    venster.number_input(key=f"gt_w_prijs_freesbody_{t['id']}").set_value(400.0)
    next(b for b in venster.button if b.label == "Wijzigingen opslaan").click().run()
    assert not venster.exception
    t = db.tabellen["gereedschap_testen"][0]
    assert t["prijs_freesbody"] == 400.0 and t["snedes"][1]["ae"] == 4.0

    # PDF en instelblad
    from utils import gereedschap_export as ex, gereedschap_instelblad as ib
    assert ex.pdf_rapport(t, [t]).startswith(b"%PDF")
    snij = dict(dict(ib.instelregels(t))["Snijgegevens"])
    assert snij["Snede 2"].endswith("ae 4 mm")
    kopie = ib.kopie_voor_artikel(t, "F.2")
    assert kopie["aantal_wisselplaten"] == 4 and "levensduur_freesbody" not in kopie
