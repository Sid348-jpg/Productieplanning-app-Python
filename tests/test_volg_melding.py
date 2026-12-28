# Orders volgen (utils/volg_melding.py), met voorbeeldgegevens en een nep-database.
from types import SimpleNamespace

from utils import assemblage, volg_melding as vm


class Vraag:
    def __init__(self, db, naam):
        self.db, self.naam, self.filters, self.actie, self.waarden = db, naam, {}, "select", None

    def select(self, *_):
        return self

    def like(self, *_):
        return self

    order = range = like

    def eq(self, veld, waarde):
        self.filters[veld] = waarde
        return self

    def delete(self):
        self.actie = "delete"
        return self

    def update(self, waarden):
        self.actie, self.waarden = "update", waarden
        return self

    def execute(self):
        rijen = self.db[self.naam]
        raak = [r for r in rijen if all(r.get(k) == v for k, v in self.filters.items())]
        if self.actie == "delete":
            self.db[self.naam] = [r for r in rijen if r not in raak]
        elif self.actie == "update":
            for r in raak:
                r.update(self.waarden)
        return SimpleNamespace(data=[dict(r) for r in raak])


class Db(dict):
    def table(self, naam):
        return Vraag(self, naam)


def volg(bron, nummer, laatste=None):
    return {"email": "a@x.nl", "bron": bron, "productienummer": nummer, "artikelnummer": "P.TEST",
            "laatste": laatste}


def maak_db(volgers, orders, starts=(), assemblage_regels=(), vinkjes=()):
    return Db({
        vm.TABEL: list(volgers),
        vm.KANALEN: [{"email": "a@x.nl", "kanaal": "test-kanaal"}],
        "gegevens": [{"naam": "orders", "data": list(orders)},
                     {"naam": assemblage.NAAM, "data": list(assemblage_regels)}],
        "order_starts": [{"productieordernr": s} for s in starts],
        "assemblage_status": list(vinkjes),
        "gebruikers_toegang": [{"email": "a@x.nl", "mag_volgen": True}],
    })


def order(nummer, datum="2027-01-10"):
    return {"ordernummer": nummer, "artikelnummer": "P.TEST", "leverdatum": datum}


def berichten(monkeypatch):
    uit = []
    monkeypatch.setattr(vm, "verstuur_melding", lambda i, titel, tekst, *_: uit.append((titel, tekst)))
    return uit


def test_aanvinken_meldt_niets_daarna_gestart_datum_en_gereed(ntfy_aan, monkeypatch):
    uit = berichten(monkeypatch)
    db = maak_db([volg("verspaning", "100")], [order("100")])
    assert vm.stuur_volg_meldingen(db, {}) == (0, [])
    db["order_starts"] = [{"productieordernr": "100/001"}]
    vm.stuur_volg_meldingen(db, {})
    assert "gestart" in uit[-1][1]
    db["gegevens"][0]["data"] = [order("100", "2027-02-01")]
    vm.stuur_volg_meldingen(db, {})
    assert "10-01-2027 -> 01-02-2027" in uit[-1][1] and "gestart" not in uit[-1][1]
    db["gegevens"][0]["data"] = [order("999")]
    vm.stuur_volg_meldingen(db, {})
    assert "gereed" in uit[-1][1] and db[vm.TABEL] == [] and len(uit) == 3


def test_zonder_vinkje_geen_melding_en_volgen_blijft_staan(ntfy_aan, monkeypatch):
    uit = berichten(monkeypatch)
    db = maak_db([volg("verspaning", "100", {"gestart": False, "leverdatum": "2027-01-10"})], [order("999")])
    db["gebruikers_toegang"] = [{"email": "a@x.nl", "mag_volgen": False}]
    assert vm.stuur_volg_meldingen(db, {}) == (0, [])
    assert not uit and db[vm.TABEL]
    # De beheerder heeft het vinkje niet nodig
    assert vm.stuur_volg_meldingen(db, {"BEHEERDER_EMAIL": "A@x.nl"}) == (1, [])


def test_lege_orderlijst_is_niet_gereed(ntfy_aan, monkeypatch):
    uit = berichten(monkeypatch)
    db = maak_db([volg("verspaning", "100")], [])
    vm.stuur_volg_meldingen(db, {})
    assert not uit and db[vm.TABEL]


def test_assemblage_vinkje_gereed(ntfy_aan, monkeypatch):
    uit = berichten(monkeypatch)
    regel = {"productienummer": "200", "artikelnummer": "P.TEST", "leverdatum": "2027-01-10", "nog": 5,
             "klant": "Voorbeeld BV"}
    db = maak_db([volg("assemblage", "200", {"gestart": True, "leverdatum": "2027-01-10"})], [],
                 assemblage_regels=[regel],
                 vinkjes=[{"productienummer": "200", "artikelnummer": "P.TEST", "status": "klaar"}])
    vm.stuur_volg_meldingen(db, {})
    assert "Assemblage: gereed" in uit[0][1] and db[vm.TABEL] == []


def test_mislukt_versturen_blijft_staan(ntfy_aan, monkeypatch):
    def fout(*_):
        raise RuntimeError("niet verstuurd")

    monkeypatch.setattr(vm, "verstuur_melding", fout)
    db = maak_db([volg("verspaning", "100", {"gestart": False, "leverdatum": "2027-01-10"})], [order("999")])
    assert vm.stuur_volg_meldingen(db, {}) == (0, ["niet verstuurd"])
    assert db[vm.TABEL]


def test_artikelnummer_aantikbaar_in_de_tabel():
    namen = ["Artikelnummer", "Productienr.", "Totaal"]
    rijen = [{"Artikelnummer": "P.TEST", "Productienr.": "200", "Totaal": 1}, {"Artikelnummer": "Totaal"}]
    tabel = assemblage.tabel_html(namen, rijen, 2, gevolgd={("200", "P.TEST")})
    assert tabel.count('data-artikel="0"') == 1 and "🔔" in tabel and "data-artikel=\"1\"" not in tabel
    assert "data-artikel" not in assemblage.tabel_html(namen, rijen, 2)
