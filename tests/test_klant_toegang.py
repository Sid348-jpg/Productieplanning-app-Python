# Klanten uitnodigen, leverdatums goedkeuren en de pushmelding (utils/klant_toegang.py, paginas/klanten.py),
# met verzonnen klanten en nep-databases.
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils import assemblage, klant_toegang as kt
from utils.klant_orders import KLANTEN, ORDERS, VOORSTELLEN
from utils.menu import menu_indeling, toewijsbare_paginas

BAAS, VER_A, VER_B = "baas@voorbeeld.nl", "a@voorbeeld.nl", "b@voorbeeld.nl"
NAMEN = ["Klant A", "Klant B"]
GEHEIM = {"BEHEERDER_EMAIL": BAAS}


class NepAccounts:
    def __init__(self):
        self.wachtwoorden, self.gegevens = {}, {}

    def create_user(self, gegevens):
        self.wachtwoorden[gegevens["email"]] = gegevens["password"]
        self.gegevens[gegevens["email"]] = gegevens["user_metadata"]
        return SimpleNamespace(user=SimpleNamespace(id=gegevens["email"]))

    def update_user_by_id(self, uid, gegevens):
        self.wachtwoorden[uid] = gegevens["password"]
        self.gegevens[uid] = gegevens["user_metadata"]

    def delete_user(self, uid):
        del self.wachtwoorden[uid]


def database(**tabellen):
    db = NepSupabase(tabellen)
    db.auth = SimpleNamespace(admin=NepAccounts())
    return db


def koppeling(email, klant, door, actief=True):
    return {"user_id": email, "email": email, "klant": klant, "actief": actief, "uitgenodigd_door": door}


def gevuld():
    """Klant A hoort bij verkoper A, klant B bij verkoper B; voor allebei wacht een leverdatum."""
    return database(**{
        KLANTEN: [koppeling("x@klant.nl", "Klant A", VER_A), koppeling("y@klant.nl", "Klant B", VER_B)],
        ORDERS: [{"productienummer": n, "artikelnummer": "P.GW10", "klant": k, "project": "", "omschrijving": "",
                  "leverdatum": "2027-02-01", "zichtbaar": True} for n, k in (("1", "Klant A"), ("2", "Klant B"))],
        VOORSTELLEN: [{"productienummer": n, "artikelnummer": "P.GW10", "leverdatum": "2027-03-01",
                       "gemeld": False} for n in ("1", "2")]})


def nodig_uit(db, email, klant, door, alles=False):
    return kt.nodig_uit(db, email, klant, door, alles, BAAS, NAMEN)


def test_uitnodigen_maakt_account_en_koppeling():
    db = database()
    wachtwoord = nodig_uit(db, " X@Klant.nl ", "Klant A", VER_A)
    assert len(wachtwoord) >= 20 and db.auth.admin.wachtwoorden == {"x@klant.nl": wachtwoord}
    rij = db.tabellen[KLANTEN][0]
    assert (rij["email"], rij["klant"], rij["uitgenodigd_door"]) == ("x@klant.nl", "Klant A", VER_A)
    assert wachtwoord not in str(db.tabellen)
    for email, klant in (("x@klant.nl", "Klant A"), ("geen-adres", "Klant A"), ("z@klant.nl", "Onbekend")):
        with pytest.raises(kt.NietToegestaan):
            nodig_uit(db, email, klant, VER_A)
    assert len(db.auth.admin.wachtwoorden) == 1


def test_een_verkoper_per_klant_maar_de_beheerder_mag_altijd():
    db = database()
    nodig_uit(db, "baas@klant.nl", "Klant A", BAAS, alles=True)
    nodig_uit(db, "x@klant.nl", "Klant A", VER_A)  # uitnodiging van de beheerder telt niet als verkoper
    nodig_uit(db, "x2@klant.nl", "Klant A", VER_A)
    with pytest.raises(kt.NietToegestaan, match="andere verkoper"):
        nodig_uit(db, "z@klant.nl", "Klant A", VER_B)
    nodig_uit(db, "z@klant.nl", "Klant A", BAAS, alles=True)


def test_intrekken_en_opnieuw_uitnodigen():
    db = database()
    eerste = nodig_uit(db, "x@klant.nl", "Klant A", VER_A)
    with pytest.raises(kt.NietToegestaan):
        kt.trek_in(db, "x@klant.nl", VER_B, False)
    kt.trek_in(db, "x@klant.nl", VER_A, False)
    db.auth.admin.gegevens["x@klant.nl"] = {"tijdelijk_wachtwoord": False}  # klant had een eigen wachtwoord
    assert db.tabellen[KLANTEN][0]["actief"] is False
    tweede = nodig_uit(db, "x@klant.nl", "Klant B", VER_B)
    assert tweede != eerste and db.auth.admin.wachtwoorden["x@klant.nl"] == tweede
    assert db.auth.admin.gegevens["x@klant.nl"] == {"tijdelijk_wachtwoord": True}
    assert len(db.tabellen[KLANTEN]) == 1 and db.tabellen[KLANTEN][0]["klant"] == "Klant B"


def test_koppeling_mislukt_dan_ook_geen_account():
    db = database()
    echt = db.table

    def tabel(naam):
        vraag = echt(naam)
        vraag.insert = lambda _rij: (_ for _ in ()).throw(RuntimeError("kapot"))
        return vraag

    db.table = tabel
    with pytest.raises(RuntimeError):
        nodig_uit(db, "x@klant.nl", "Klant A", VER_A)
    assert db.auth.admin.wachtwoorden == {}


def test_verkoop_ziet_alleen_de_eigen_klanten():
    rijen = gevuld().tabellen[KLANTEN]
    assert kt.mijn_klanten(rijen, VER_A.upper(), False) == {"Klant A"}
    assert kt.mijn_klanten(rijen, BAAS, True) == {"Klant A", "Klant B"}


def test_contactgegevens():
    db = database()
    assert kt.laad_contact(db, VER_A) is None
    for naam, telefoon in (("", "+31 174 000 000"), ("Verkoper A", "bel mij"), ("Verkoper A", "123")):
        with pytest.raises(kt.NietToegestaan):
            kt.bewaar_contact(db, VER_A, naam, telefoon)
    kt.bewaar_contact(db, VER_A.upper(), " Verkoper  A ", "+31 174 000 000")
    kt.bewaar_contact(db, VER_A, "Verkoper A", "+31 174 000 001")
    assert kt.laad_contact(db, VER_A) == {**kt.laad_contact(db, VER_A), "naam": "Verkoper A",
                                          "telefoon": "+31 174 000 001"}
    assert len(db.tabellen[kt.VERKOPERS]) == 1 and kt.laad_contact(db, VER_B) is None


def test_goedkeuren():
    db = gevuld()
    een, twee = kt.laad_voorstellen(db)
    with pytest.raises(kt.NietToegestaan):
        kt.keur_goed(db, twee, VER_A, False)
    kt.keur_goed(db, een, VER_A, False)
    assert [o["leverdatum"] for o in db.tabellen[ORDERS]] == ["2027-03-01", "2027-02-01"]
    assert [v["productienummer"] for v in db.tabellen[VOORSTELLEN]] == ["2"]
    # Intussen is er een andere datum geimporteerd: niet goedkeuren wat niet op het scherm stond
    db.tabellen[VOORSTELLEN][0]["leverdatum"] = "2027-04-01"
    with pytest.raises(kt.NietToegestaan, match="intussen"):
        kt.keur_goed(db, twee, BAAS, True)
    assert db.tabellen[ORDERS][1]["leverdatum"] == "2027-02-01" and len(db.tabellen[VOORSTELLEN]) == 1


def planning(mag=(VER_A, VER_B)):
    return NepSupabase({
        "gebruikers_toegang": [{"email": e, "mag_klanten": e in mag} for e in (VER_A, VER_B)],
        "volg_kanalen": [{"email": e, "kanaal": f"kanaal-{e[0]}"} for e in (BAAS, VER_A, VER_B)]})


def test_melding_een_keer_en_alleen_over_eigen_klanten(ntfy_aan):
    db, gestuurd = gevuld(), []
    with patch.object(kt, "verstuur_melding", lambda inst, titel, tekst, *_: gestuurd.append((inst["kanaal"], tekst))):
        assert kt.stuur_voorstel_meldingen(planning(), db, GEHEIM) == (2, [])
        assert kt.stuur_voorstel_meldingen(planning(), db, GEHEIM) == (0, [])
    assert [k for k, _ in gestuurd] == ["kanaal-a", "kanaal-b"]
    assert "Klant A" in gestuurd[0][1] and "Klant B" not in gestuurd[0][1]
    assert "01-02-2027 -> 01-03-2027" in gestuurd[0][1]


def test_melding_zonder_vinkje_niet_en_mislukt_later_opnieuw(ntfy_aan):
    db = gevuld()
    with patch.object(kt, "verstuur_melding", side_effect=RuntimeError("geen internet")):
        assert kt.stuur_voorstel_meldingen(planning(mag=(VER_A,)), db, GEHEIM) == (0, ["geen internet"])
    assert not any(v["gemeld"] for v in db.tabellen[VOORSTELLEN])
    with patch.object(kt, "verstuur_melding"):
        assert kt.stuur_voorstel_meldingen(planning(mag=(VER_A,)), db, GEHEIM) == (1, [])
    assert [v["gemeld"] for v in db.tabellen[VOORSTELLEN]] == [True, False]


def test_menu_alleen_met_vinkje():
    assert "Verkoop" in menu_indeling(True, False)
    assert "Verkoop" not in menu_indeling(False, True, True, ["paginas/klanten.py"])
    assert menu_indeling(False, False, False, [], True) == {"Verkoop": ["paginas/klanten.py"]}
    assert "paginas/klanten.py" not in toewijsbare_paginas()


def open_pagina(db, wie=VER_A, mag=True):
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "paginas" / "klanten.py"),
                           default_timeout=30)
    at.secrets.update({"KLANT_SUPABASE_URL": "https://klant.invalid", "KLANT_SUPABASE_SERVICE_KEY": "nep",
                       "SUPABASE_URL": "https://planning.invalid", "BEHEERDER_EMAIL": BAAS})
    order = {"productienummer": "1", "artikelnummer": "P.GW10", "omschrijving": "", "klant": "Klant A", "nog": 1}
    at.session_state["supabase"] = NepSupabase({
        "gegevens": [{"naam": assemblage.NAAM, "data": [order], "bijgewerkt": "2027-01-01"}], "volg_kanalen": []})
    for naam, waarde in {"gebruiker": wie, "is_beheerder": wie == BAAS, "mag_klanten": mag}.items():
        at.session_state[naam] = waarde
    return at


@pytest.fixture
def klantendb():
    import streamlit as st
    db = gevuld()
    st.cache_resource.clear()
    with patch("supabase.create_client", return_value=db):
        yield db
    st.cache_resource.clear()


def knoppen(at, begin):
    return [b for b in at.button if (b.key or "").startswith(begin)]


def test_pagina_goedkeuren_uitnodigen_en_intrekken(klantendb):
    at = open_pagina(klantendb).run()
    assert not at.exception and len(knoppen(at, "kl_goed_")) == 1 and len(knoppen(at, "kl_weg_")) == 1
    knoppen(at, "kl_goed_")[0].click().run()
    assert "goedgekeurd: 01-03-2027" in at.success[0].value and not knoppen(at, "kl_goed_")

    veld = {t.label: t for t in at.text_input}
    veld["Naam"].input("Verkoper A")
    veld["Telefoonnummer"].input("+31 174 000 000")
    next(b for b in at.button if b.label == "Opslaan").click().run()
    assert "Contactgegevens opgeslagen" in at.success[0].value and not at.info
    assert klantendb.tabellen[kt.VERKOPERS][0]["email"] == VER_A

    at.selectbox[0].select("Klant A")
    next(t for t in at.text_input if t.label.startswith("E-mail")).input("nieuw@klant.nl")
    next(b for b in at.button if b.label == "Uitnodigen").click().run()
    assert not at.exception and "nieuw@klant.nl" in at.success[0].value
    assert at.code[0].value == klantendb.auth.admin.wachtwoorden["nieuw@klant.nl"]
    assert at.session_state["supabase"].tabellen["volg_kanalen"][0]["email"] == VER_A
    next(b for b in knoppen(at, "kl_verberg")).click().run()
    assert not at.success

    knoppen(at, "kl_weg_x@")[0].click().run()
    assert "geen toegang meer" in at.success[0].value
    assert klantendb.tabellen[KLANTEN][0]["actief"] is False


def test_pagina_dicht_zonder_vinkje_en_beheerder_ziet_alles(klantendb):
    at = open_pagina(klantendb, mag=False).run()
    assert "alleen voor de beheerder" in at.error[0].value and not at.button
    at = open_pagina(klantendb, wie=BAAS).run()
    assert not at.exception and len(knoppen(at, "kl_goed_")) == 2 and len(knoppen(at, "kl_weg_")) == 2
