# De app voor de klant (map klantenapp), met verzonnen gegevens en een nep-database. De afscherming zelf
# (Row Level Security) zit in de SQL en wordt hier niet getest.
import base64
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils import klant_toegang

MAP = Path(__file__).resolve().parent.parent / "klantenapp"
sys.path.insert(0, str(MAP))

import klant_scherm as ks  # noqa: E402
from klant_teksten import TALEN, TEKSTEN, kies_taal  # noqa: E402

GOED, EIGEN = "Tijdelijk-12345", "mijn-eigen-wachtwoord"


def order(nummer, status="Gepland", leverdatum="2027-02-01", **extra):
    return {"productienummer": nummer, "artikelnummer": "P.GW10", "project": "Project 1",
            "omschrijving": "Voorbeeld tandwielkast", "aantal": 12, "leverdatum": leverdatum, "status": status,
            "verzonden_op": None, "bijgewerkt": "2027-01-11T13:10:00+00:00", "potmeter": "",
            "tandwielset": "", "hoofdproduct": True, **extra}


def kaart(orders, t):
    return ks.kaarten(orders, orders, t)


class NepInlog:
    def __init__(self, tijdelijk):
        self.wachtwoord, self.tijdelijk, self.sessie = GOED, tijdelijk, None

    def sign_in_with_password(self, gegevens):
        if gegevens != {"email": "x@klant.nl", "password": self.wachtwoord}:
            from supabase import AuthApiError
            raise AuthApiError("Invalid login credentials", 400, "invalid_credentials")
        self.sessie = SimpleNamespace(user=SimpleNamespace(
            id="u1", user_metadata={ks.TIJDELIJK: self.tijdelijk}))
        return self.sessie

    def update_user(self, gegevens):
        self.wachtwoord, self.tijdelijk = gegevens["password"], gegevens["data"][ks.TIJDELIJK]

    def get_session(self):
        return self.sessie

    def sign_out(self, _opties):
        self.sessie = None


def database(tijdelijk=False, actief=True):
    db = NepSupabase({
        "klant_gebruikers": [{"user_id": "u1", "klant": "Voorbeeldklant", "actief": actief,
                              "uitgenodigd_door": "a@voorbeeld.nl"}],
        "klant_orders": [order("900001"), order("900002", "Verzonden", verzonden_op="2027-01-11")],
        "verkopers": [{"email": "a@voorbeeld.nl", "naam": "Verkoper A", "telefoon": "+31 (0)174 000 000"}]})
    db.auth = NepInlog(tijdelijk)
    return db


def open_app(db, sleutel="sb_publishable_nep", taal="nl"):
    at = AppTest.from_file(str(MAP / "app.py"), default_timeout=30)
    at.secrets.update({"KLANT_SUPABASE_URL": "https://klant.invalid", "KLANT_SUPABASE_PUBLISHABLE_KEY": sleutel})
    at.query_params["taal"] = taal
    at.session_state["db"] = db
    return at.run()


def log_in(at, wachtwoord=GOED):
    at.text_input(key="in_email").input(" X@klant.nl")
    at.text_input(key="in_wachtwoord").input(wachtwoord)
    return at.button[-1].click().run()


def blok(at):
    return " ".join(h.proto.body for h in at.get("html"))


def test_teksten_in_alle_talen_gelijk():
    assert TEKSTEN.keys() == TALEN.keys() == {"nl", "en", "de", "fr", "es"}
    for teksten in TEKSTEN.values():
        assert teksten.keys() == TEKSTEN["nl"].keys() and all(teksten.values())
        assert {n for n, tekst in teksten.items() if "{min}" in tekst} == {"kies_uitleg", "te_kort"}
    assert [kies_taal(*x) for x in (("en", "nl-NL"), (None, "nl-BE"), (None, "de-AT"), (None, "fr"),
                                    (None, "es-ES"), (None, "pl-PL"), ("xx", None))] == [
        "en", "nl", "de", "fr", "es", "en", "nl"]
    assert klant_toegang.TIJDELIJK == {ks.TIJDELIJK: True}


def test_geheime_sleutel_wordt_herkend():
    def jwt(rol):
        return "a." + base64.urlsafe_b64encode(json.dumps({"role": rol}).encode()).decode().rstrip("=") + ".b"
    assert [ks.is_geheime_sleutel(s) for s in ("sb_publishable_x", "sb_secret_x", jwt("anon"),
                                               jwt("service_role"))] == [False, True, False, True]


def test_zoeken_filteren_en_volgorde():
    orders = [order("3", "Verzonden", "2027-01-01"), order("2", leverdatum=None),
              order("1", "Gereed", "2027-03-01", project="Kas Noord"), order("4")]
    assert [o["productienummer"] for o in ks.kies_orders(orders, "", ks.ALLE)] == ["4", "1", "2", "3"]
    assert [o["productienummer"] for o in ks.kies_orders(orders, "noord gw10", ks.ALLE)] == ["1"]
    assert [o["productienummer"] for o in ks.kies_orders(orders, "", "Verzonden")] == ["3"]


def test_kaart_toont_tekst_nooit_als_html():
    tekst = kaart([order("1", "Gereed", None, omschrijving="<script>x</script>")], TEKSTEN["en"])
    assert "<script>" not in tekst and "&lt;script&gt;" in tekst
    assert "Not known yet" in tekst and tekst.count("class='aan'") == 3
    assert ks.laatste_wijziging([order("1")]) == "11-01-2027 14:10"


def test_een_kaart_per_project_met_potmeter_en_tws():
    alle = [order("3", artikelnummer="P.MP.1", omschrijving="Montageplaat", leverdatum="2027-01-05",
                  hoofdproduct=False),
            order("1", potmeter="10 kΩ", tandwielset="10,08"), order("2", project="Project 2"),
            order("8", project=""), order("9", project="")]
    t = TEKSTEN["nl"]
    tekst = ks.kaarten(ks.kies_orders(alle, "", ks.ALLE), alle, t)
    assert tekst.count("<article") == 4 and tekst.count("class='ka-lijn'") == 4  # geen balk bij de montageplaat
    assert "Project Project 1</b><span>2 producten" in tekst and "Project Project 2</b><span>1 product<" in tekst
    assert "<dt>Potmeter</dt><dd>10 kΩ</dd>" in tekst and "<dt>Tandwielset</dt><dd>10,08</dd>" in tekst
    assert tekst.count("Potmeter") == 1 and tekst.index("Order 1<") < tekst.index("Order 3<")
    # Gezocht op een product: de klant ziet dat er meer bij het project hoort
    assert "<span>1 / 2 producten" in ks.kaarten(ks.kies_orders(alle, "montageplaat", ks.ALLE), alle, t)


def test_contact():
    vol = ks.contact_html({"email": "a@voorbeeld.nl", "naam": "Verkoper A", "telefoon": "+31 (0)174 000 000"},
                          TEKSTEN["nl"])
    assert "tel:+31174000000" in vol and "mailto:a@voorbeeld.nl" in vol
    assert "a@voorbeeld.nl" in ks.contact_html({"email": "a@voorbeeld.nl"}, TEKSTEN["nl"])
    assert "bij De Gier" in ks.contact_html(None, TEKSTEN["nl"])


def test_inloggen_orders_zoeken_taal_en_uitloggen():
    at = open_app(database())
    log_in(at, "fout")
    assert "Inloggen mislukt" in at.error[0].value and "900001" not in blok(at)
    log_in(at)
    assert not at.exception and "900001" in blok(at) and "Verkoper A" in blok(at)
    at.text_input(key="zoek").input("900002").run()
    assert "900002" in blok(at) and "900001" not in blok(at)
    for taal, titel, verzonden in (("de", "Meine Aufträge", "Versandt am"), ("fr", "Mes commandes", "Expédiée le"),
                                   ("es", "Mis pedidos", "Enviado el"), ("en", "My orders", "Shipped on")):
        at.selectbox(key="taal").set_value(taal).run()
        assert not at.exception and at.title[0].value == titel and verzonden in blok(at)
    at.button(key="uitloggen").click().run()
    assert not at.exception and "90000" not in blok(at) and at.button[-1].label == "Log in"
    assert "gegevens" not in at.session_state


def test_eerst_een_eigen_wachtwoord():
    db = database(tijdelijk=True)
    at = log_in(open_app(db))
    for nieuw, herhaal, melding in (("kort", "kort", "minimaal 8"), (EIGEN, "anders", "niet gelijk"),
                                    (GOED, GOED, "ander wachtwoord")):
        assert "900001" not in blok(at)
        at.text_input(key="ww_nieuw").input(nieuw)
        at.text_input(key="ww_herhaal").input(herhaal)
        at.button[-1].click().run()
        assert melding in at.error[0].value and db.auth.wachtwoord == GOED
    at.text_input(key="ww_nieuw").input(EIGEN)
    at.text_input(key="ww_herhaal").input(EIGEN)
    at.button[-1].click().run()
    assert not at.exception and "900001" in blok(at)
    assert db.auth.wachtwoord == EIGEN and "tijdelijk" not in at.session_state


def test_ingetrokken_ziet_niets():
    at = log_in(open_app(database(actief=False)))
    assert "geen toegang" in at.warning[0].value and "900001" not in blok(at)
    db = database()
    at = log_in(open_app(db))
    db.tabellen["klant_gebruikers"][0]["actief"] = False
    with patch("time.monotonic", return_value=float("inf")):
        at.run()
    assert "geen toegang" in at.warning[0].value and "900001" not in blok(at)


@pytest.mark.parametrize("sleutel", ["sb_secret_nep", ""])
def test_verkeerde_sleutel_app_blijft_dicht(sleutel):
    at = open_app(database(), sleutel=sleutel)
    assert at.error and not at.text_input


def test_tegel_bestanden_kloppen():
    static = MAP / "static"
    manifest = json.loads((static / "manifest.json").read_text(encoding="utf-8"))
    assert {i["purpose"] for i in manifest["icons"]} == {"any", "maskable"}
    apple = (static / "tegel-apple-180.png").read_bytes()
    plaatjes = [((static / i["src"]).read_bytes(), i["sizes"]) for i in manifest["icons"]]
    for inhoud, maat in [*plaatjes, (apple, "180x180")]:
        breedte, hoogte = (int.from_bytes(inhoud[p:p + 4], "big") for p in (16, 20))
        assert f"{breedte}x{hoogte}" == maat
    assert base64.b64encode(apple).decode() in ks.tegel_html(apple)


def test_kleur_op_eigen_regel():
    def kaart(tekst, taal):
        orders = [order("1", "Gereed", None, omschrijving=tekst)]
        return ks.kaarten(orders, orders, TEKSTEN[taal])
    assert ("Motor A<br><span class='ka-ral' style='color:#215F78'>Kleur: RAL 5009 (standaard)</span></div>"
            in kaart("Motor A · RAL 5009", "nl"))
    assert "style='color:#ED6B21'>Colour: RAL 2008</span>" in kaart("Motor A · RAL 2008", "en")
    assert "ka-ral ka-licht" in kaart("Motor A · RAL 9016", "nl")  # wit: donkere achtergrond
    assert "Motor A<br>Kleur: RAL 6005</div>" in kaart("Motor A · RAL 6005", "nl")  # onbekend: gewone tekst
    assert "Kleur" not in kaart("Motor A", "nl")
