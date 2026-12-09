# Rooktest: gereedschap boeken (iedereen) en kosten per order (alleen met toegang).
# Nep-database, nooit de echte Supabase; alle bedragen zijn verzonnen.
from pathlib import Path
from types import SimpleNamespace

from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils import gereedschap_kosten_opslag as op

MAP = Path(__file__).resolve().parent.parent / "paginas"
ORDERS = {"naam": "orders", "bijgewerkt": "2026-12-01T08:00:00+00:00", "data": [
    {"ordernummer": "100", "artikelnummer": "F.1001", "omschrijving": "As", "productiestatus": "50 van 100"},
]}


class _Auth:
    def get_user(self):
        return SimpleNamespace(user=SimpleNamespace(email="operator@example.invalid"))


def _db():
    db = NepSupabase({
        "gegevens": [ORDERS],
        "gereedschap_artikelen": [{"code": "A", "omschrijving": "Frees"}],
        "gereedschap_boekingen": [],
        "gereedschap_prijzen": [{"code": "A", "prijs": 10}],
        "order_starts": [{"id": 1, "productieordernr": "100", "bewerkingsplaats": "DR0042",
                          "machine": "Sprint 65-3", "gestart_op": "2026-12-02T08:00:00+00:00",
                          "gestopt_op": None, "operator": "Piet", "artikelnummer": "F.1001"}],
    })
    db.auth = _Auth()
    return db


def _start(pagina, db, **sessie):
    op.wis_cache()
    from utils.status import _haal_tabel_uit_supabase
    _haal_tabel_uit_supabase.clear()
    at = AppTest.from_file(str(MAP / pagina), default_timeout=30)
    at.session_state["supabase"] = db
    for k, v in sessie.items():
        at.session_state[k] = v
    at.run()
    assert not at.exception
    return at


def _kies(at, order):
    """Order kiezen via het zoekvak ('Order staat niet in de lijst')."""
    at.toggle(key="gb_alle_orders").set_value(True).run()
    at.selectbox(key="gb_order").set_value(order).run()


def test_boeken_en_kosten_per_order():
    db = _db()
    at = _start("gereedschap_boeken.py", db)
    _kies(at, "100")
    at.selectbox(key="gb_code").set_value("A")
    at.number_input(key="gb_aantal").set_value(3)
    at.run()
    at.button(key="gb_boeken").click().run()
    assert not at.exception
    boeking = db.tabellen["gereedschap_boekingen"][0]
    assert (boeking["ordernummer"], boeking["code"], boeking["aantal"]) == ("100", "A", 3)
    # De machine waar de order nu draait is al gekozen
    assert (boeking["bewerkingsplaats"], boeking["machine"]) == ("DR0042", "Sprint 65-3")
    assert boeking["geboekt_door"] == "operator@example.invalid"

    # Kostenpagina: 3 × 10 = 30 voor 50 gereed stuks -> 0,60 per stuk
    kosten = _start("gereedschap_kosten.py", db, heeft_kosten_toegang=True)
    assert kosten.metric[0].value == "€ 30"
    assert "0.6" in kosten.dataframe[0].value.to_csv()


def test_boeken_nieuw_gereedschap_komt_in_de_lijst():
    db = _db()
    at = _start("gereedschap_boeken.py", db)
    _kies(at, "100")
    at.selectbox(key="gb_code").set_value("+ Nieuw gereedschap...").run()
    at.text_input(key="gb_nieuwe_code").set_value("B")
    at.text_input(key="gb_nieuwe_omschrijving").set_value("Boor")
    at.button(key="gb_boeken").click().run()
    assert not at.exception
    assert {a["code"] for a in db.tabellen["gereedschap_artikelen"]} == {"A", "B"}
    assert db.tabellen["gereedschap_boekingen"][0]["code"] == "B"


def test_kostenpagina_zonder_toegang_toont_niets():
    at = _start("gereedschap_kosten.py", _db(), heeft_kosten_toegang=False)
    assert at.error and not at.metric


def test_boeken_zonder_machine_geeft_waarschuwing():
    db = _db()
    db.tabellen["order_starts"] = []  # order is nog niet gestart: geen standaard machine
    at = _start("gereedschap_boeken.py", db)
    _kies(at, "100")
    at.selectbox(key="gb_code").set_value("A")
    at.button(key="gb_boeken").click().run()
    assert at.warning and not db.tabellen["gereedschap_boekingen"]


def test_kostenpagina_overzicht_per_machine_en_waarschuwing():
    db = _db()
    db.tabellen["gereedschap_boekingen"] = [
        {"id": "b1", "ordernummer": "100", "code": "A", "aantal": 2, "bewerkingsplaats": "DR0042",
         "machine": "Sprint 65-3", "geboekt_door": "x@example.invalid",
         "geboekt_op": "2026-12-03T08:00:00+00:00"},
    ]
    # Order 300 is later gestart, maar zonder boeking: ‼️
    db.tabellen["order_starts"].append({
        "id": 2, "productieordernr": "300", "bewerkingsplaats": "FR001", "machine": "FR001",
        "gestart_op": "2026-12-04T08:00:00+00:00", "gestopt_op": None, "artikelnummer": "F.2"})
    at = _start("gereedschap_kosten.py", db, heeft_kosten_toegang=True)
    assert any("nog geen gereedschap geboekt" in e.value for e in at.error)  # ‼️ wordt het pictogram
    at.radio(key="gk_indeling").set_value("Machinegroep").run()
    assert not at.exception
    assert any("A - Draaien" in d.value.to_csv() for d in at.dataframe)


def _plaat_db():
    db = _db()
    db.tabellen["gereedschap_artikelen"].append(
        {"code": "WP", "omschrijving": "Wisselplaat", "is_wisselplaat": True, "snijkanten_per_plaat": 4})
    db.tabellen["gereedschap_prijzen"].append({"code": "WP", "prijs": 5})
    return db


def test_wisselplaat_vraagt_platen_en_snijkanten():
    db = _plaat_db()
    at = _start("gereedschap_boeken.py", db)
    _kies(at, "100")
    at.selectbox(key="gb_code").set_value("WP").run()
    assert at.number_input(key="gb_aantal").label == "Platen in totaal"
    at.number_input(key="gb_aantal").set_value(3)
    at.run()
    # Zonder snijkanten: waarschuwing, niets geboekt
    at.button(key="gb_boeken").click().run()
    assert at.warning and not db.tabellen["gereedschap_boekingen"]
    # Meer snijkanten dan 3 platen x 4 kunnen hebben: ook een waarschuwing
    at.number_input(key="gb_snijkanten").set_value(13).run()
    at.button(key="gb_boeken").click().run()
    assert not db.tabellen["gereedschap_boekingen"]
    at.number_input(key="gb_snijkanten").set_value(8).run()
    at.button(key="gb_boeken").click().run()
    boeking = db.tabellen["gereedschap_boekingen"][0]
    assert (boeking["aantal"], boeking["snijkanten_gebruikt"]) == (3, 8)


def test_gewoon_gereedschap_vraagt_geen_snijkanten():
    at = _start("gereedschap_boeken.py", _plaat_db())
    _kies(at, "100")
    at.selectbox(key="gb_code").set_value("A").run()
    assert at.number_input(key="gb_aantal").label == "Aantal"
    assert not any(n.key == "gb_snijkanten" for n in at.number_input)


def test_nieuwe_wisselplaat_aanmaken():
    db = _db()
    at = _start("gereedschap_boeken.py", db)
    _kies(at, "100")
    at.selectbox(key="gb_code").set_value("+ Nieuw gereedschap...").run()
    at.text_input(key="gb_nieuwe_code").set_value("NP")
    at.checkbox(key="gb_nieuw_plaat").check().run()
    at.number_input(key="gb_nieuw_kanten").set_value(2)
    at.number_input(key="gb_snijkanten").set_value(1)
    at.run()
    at.button(key="gb_boeken").click().run()
    nieuw = next(a for a in db.tabellen["gereedschap_artikelen"] if a["code"] == "NP")
    assert nieuw["is_wisselplaat"] is True and nieuw["snijkanten_per_plaat"] == 2
    assert db.tabellen["gereedschap_boekingen"][0]["snijkanten_gebruikt"] == 1


WEEKBEZETTING = {"naam": "weekbezetting", "bijgewerkt": "2026-12-01T08:00:00+00:00", "data": [
    {"productienummer": "100", "artikel": "F.1001", "omschrijving": "As", "plaats": "DR0042",
     "week": "2026-50", "uren": 5, "startVolgend": "10-12-2026"},
    {"productienummer": "101", "artikel": "F.1002", "omschrijving": "Tandwiel", "plaats": "DR0042",
     "week": "2026-50", "uren": 3, "startVolgend": "11-12-2026"},
]}


def test_vanaf_het_dashboard_tabel_met_filters_van_die_machine():
    db = _db()
    db.tabellen["gegevens"].append(WEEKBEZETTING)
    at = _start("gereedschap_boeken.py", db,
                gb_start={"plaats": "DR0042", "machine": "Sprint 65-3"})
    # Filters staan op de machine van het Dashboard, en er is een tabel (geen zoekvak)
    assert at.selectbox(key="gb_plaats").value == "DR0042"
    assert at.selectbox(key="gb_groep").value.startswith("A")
    assert not any(s.key == "gb_order" for s in at.selectbox)
    assert any("Tik op het artikelnummer" in c.value for c in at.caption)
    # Order staat niet in de lijst: zoekvak met alle orders
    at.toggle(key="gb_alle_orders").set_value(True).run()
    assert at.selectbox(key="gb_order").options


def test_vanaf_het_dashboard_order_aangetikt():
    db = _db()
    at = _start("gereedschap_boeken.py", db,
                gb_start={"plaats": "DR0042", "machine": "Sprint 65-3", "order": "100"})
    assert "F.1001" in at.subheader[0].value
    # De machine van het Dashboard staat al gekozen
    assert at.selectbox(key="gb_machine_100").value == ("DR0042", "Sprint 65-3")
    at.selectbox(key="gb_code").set_value("A").run()
    at.button(key="gb_boeken").click().run()
    assert not at.exception
    assert db.tabellen["gereedschap_boekingen"][0]["ordernummer"] == "100"
    # Terug naar de tabel
    at.button(key="gb_andere").click().run()
    assert not at.exception
    assert not any(b.key == "gb_boeken" for b in at.button)


def test_nageslepen_boeken():
    db = _db()
    at = _start("gereedschap_boeken.py", db)
    _kies(at, "100")
    at.selectbox(key="gb_code").set_value("A").run()
    at.segmented_control(key="gb_soort").set_value("Nageslepen").run()
    at.button(key="gb_boeken").click().run()
    assert not at.exception
    assert db.tabellen["gereedschap_boekingen"][0]["nageslepen"] is True


def test_prijslijst_zoeken_en_import_blijft_zichtbaar():
    db = _db()
    db.tabellen["gereedschap_artikelen"].append({"code": "B", "omschrijving": "Boor"})
    at = _start("gereedschap_kosten.py", db, heeft_kosten_toegang=True, is_beheerder=True)
    assert any("2 gereedschappen" in c.value for c in at.caption)
    at.text_input(key="gk_zoek").set_value("boor").run()
    assert not at.exception
    tabel = next(d for d in at.dataframe if "Prijs nageslepen" in d.value.columns).value
    assert list(tabel["Code"]) == ["B"]
    assert tabel["Prijs per stuk"].dtype == float
    # Geen resultaat: melding, en het importeren staat er nog steeds
    at.text_input(key="gk_zoek").set_value("bestaat niet").run()
    assert any("Geen gereedschap gevonden" in i.value for i in at.info)
    assert any("importeren" in s.value for s in at.subheader)
