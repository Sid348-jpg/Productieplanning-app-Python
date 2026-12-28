# Klantenapp (utils/klant_orders.py), met verzonnen klanten en nep-databases.
import datetime as dt

import pytest

from tests.nep_supabase import NepSupabase
from utils import assemblage, klant_orders as ko

VANDAAG = dt.date(2027, 1, 4)


def order(nummer, klant="Klant A", artikel="P.GW10", nog=5, gemaakt=0, datum="2027-02-01"):
    return {"productienummer": nummer, "artikelnummer": artikel, "omschrijving": "voorbeeld",
            "klant": klant, "project": "P1", "nog": nog, "gemaakt": gemaakt, "leverdatum": datum}


def klaar(nummer, status, klant="Klant A"):
    return {"productienummer": nummer, "artikelnummer": "P.GW10", "klant": klant, "status": status}


class Proef:
    def __init__(self, *orders, uitgenodigd=("Klant A",)):
        self.planning = NepSupabase({"gegevens": [{"naam": assemblage.NAAM, "data": list(orders)},
                                                  {"naam": assemblage.NAAM_AFGEHANDELD, "data": []}],
                                     "assemblage_status": []})
        self.klant = NepSupabase({ko.KLANTEN: [{"user_id": k, "klant": k, "actief": True}
                                               for k in uitgenodigd]})
        self.draai()

    def draai(self, orders=None, afgehandeld=None, vinkje=None, dag=VANDAAG):
        if orders is not None:
            self.planning.tabellen["gegevens"][0]["data"] = orders
        if afgehandeld is not None:
            self.planning.tabellen["gegevens"][1]["data"] = afgehandeld
        if vinkje:
            self.planning.tabellen["assemblage_status"] = [
                {"productienummer": "1", "artikelnummer": "P.GW10", "status": vinkje}]
        return ko.geef_door(self.planning, self.klant, dag)

    def zichtbaar(self, klant="Klant A"):
        return {r["productienummer"]: r for r in self.klant.tabellen.get(ko.ORDERS, [])
                if r["klant"] == klant and r["zichtbaar"]}

    @property
    def voorstellen(self):
        return [r["leverdatum"] for r in self.klant.tabellen.get(ko.VOORSTELLEN, [])]


def in_project(rij, project, **extra):
    return {**rij, "project": project, **extra}


def test_alleen_uitgenodigde_klanten_en_nooit_de_gier():
    p = Proef(order("1"), order("2", artikel="P.THG40.L1"), order("3", artikel="P.LAK1"),
              order("6", "Klant B"), order("7", "De Gier Voorbeeld"), uitgenodigd=("Klant A", "De Gier Voorbeeld"))
    assert set(p.zichtbaar()) == {"1", "2"}
    assert len(p.klant.tabellen[ko.ORDERS]) == 2
    assert ko.klanten([order("1"), order("6", "Klant B"), order("7", "De Gier X"),
                       order("8", "Klant C", artikel="P.ANDERS")]) == ["Klant A", "Klant B"]


def test_alle_artikelen_van_de_klant():
    ander, arbeid = order("2", artikel="P.MP.1"), order("3", artikel="SP. ARBEID.I")
    klaar_ander = {**klaar("4", "9"), "artikelnummer": "P.PM.1", "project": "P1", "omschrijving": "potmeter",
                   "aantal": 2, "leverdatum": "2027-01-20", "pm_tws": ""}
    p = Proef(order("1"), ander, arbeid, order("L", artikel=LAK), order("5", "Klant B", artikel="P.MP.1"),
              in_project(order("6", artikel="P.MP.1"), ""), in_project(order("7"), ""))
    assert {n: r["hoofdproduct"] for n, r in p.zichtbaar().items()} == {
        "1": True, "2": False, "6": False, "7": True}
    assert p.zichtbaar()["2"]["omschrijving"] == "voorbeeld"  # geen kleur
    # Oude import zonder leverdatum bij gereed: die komt er later alsnog bij
    p.draai(afgehandeld=[{k: v for k, v in klaar_ander.items() if k != "leverdatum"}])
    assert p.zichtbaar()["4"]["leverdatum"] is None
    # Al gereed: hoort er ook bij. Al verzonden voordat het gevolgd werd: niet
    p.draai(afgehandeld=[klaar_ander, {**klaar_ander, "productienummer": "8", "status": "E"}])
    assert set(p.zichtbaar()) == {"1", "2", "4", "6", "7"}
    rij = p.zichtbaar()["4"]
    assert (rij["status"], rij["aantal"], rij["leverdatum"]) == ("Gereed", 2, "2027-01-20")
    assert p.draai() == 0
    # Een artikel in een eigen project, zonder motor, gaat ook mee
    p.draai([order("1"), ander, in_project(order("9", artikel="P.LT1"), "P9")])
    assert p.zichtbaar()["9"]["project"] == "P9"
    # Motor verzonden: de rest blijft gevolgd, en de verkoop keurt ook hier een nieuwe datum goed
    p.draai([order("2", artikel="P.MP.1", datum="2027-03-01")], [klaar("1", "D"), klaar_ander])
    assert p.zichtbaar()["1"]["status"] == "Verzonden" and p.zichtbaar()["2"]["leverdatum"] == "2027-02-01"
    assert p.voorstellen == ["2027-03-01"]


def test_potmeter_en_tandwielset():
    assert [ko.potmeter_en_tws(x) for x in ("TWS.10,08 | 10 kΩ", "TWS 2.81", "5 kΩ", None)] == [
        ("10 kΩ", "10,08"), ("", "2.81"), ("5 kΩ", ""), ("", "")]
    p = Proef({**order("1"), "pm_tws": "TWS 3,75 | 1 kΩ"})
    p.draai([order("9", "Klant B")], [klaar("1", "9")])  # gereed, import zonder potmeter: blijft staan
    assert (p.zichtbaar()["1"]["potmeter"], p.zichtbaar()["1"]["tandwielset"]) == ("1 kΩ", "3,75")


def test_status_tot_en_met_verzonden_en_daarna_weg():
    p = Proef(order("1", nog=3, gemaakt=2))
    assert p.zichtbaar()["1"]["status"] == "Gepland" and p.zichtbaar()["1"]["aantal"] == 5
    p.draai(vinkje="spuiten")
    assert p.zichtbaar()["1"]["status"] == "In productie"
    p.draai(vinkje="klaar")
    assert p.zichtbaar()["1"]["status"] == "Gereed"
    p.draai([order("9", "Klant B")], [klaar("1", "7")])
    assert p.zichtbaar()["1"]["status"] == "Gereed"
    p.draai(afgehandeld=[klaar("1", "D")])
    assert p.zichtbaar()["1"]["status"] == "Verzonden" and p.zichtbaar()["1"]["aantal"] == 5
    p.draai(dag=VANDAAG + dt.timedelta(days=30))
    assert p.zichtbaar()["1"]["verzonden_op"] == "2027-01-04"
    p.draai(dag=VANDAAG + dt.timedelta(days=31))
    assert p.zichtbaar() == {} and len(p.klant.tabellen[ko.ORDERS]) == 1


def test_nieuwe_leverdatum_wacht_op_goedkeuring():
    p = Proef(order("1"))
    p.draai([order("1", datum="2027-03-01")])
    assert p.zichtbaar()["1"]["leverdatum"] == "2027-02-01" and p.voorstellen == ["2027-03-01"]
    p.draai([order("1", datum="2027-02-01")])  # teruggezet in Bemet
    assert p.voorstellen == []


def test_order_naar_andere_klant_verdwijnt_bij_de_eerste():
    p = Proef(order("1"), uitgenodigd=("Klant A", "Klant B"))
    p.draai([order("1", "Klant B", datum="2027-03-01")])
    assert p.zichtbaar() == {} and p.zichtbaar("Klant B")["1"]["leverdatum"] == "2027-03-01"
    assert p.voorstellen == []
    p.draai([order("1", "Klant C")])  # niet uitgenodigd: niemand ziet hem
    assert p.zichtbaar("Klant B") == {} and p.zichtbaar("Klant C") == {}


def test_weg_uit_bemet_verborgen_en_lege_import_doet_niets():
    p = Proef(order("1"))
    with pytest.raises(RuntimeError):
        p.draai([])
    assert set(p.zichtbaar()) == {"1"}
    p.draai([order("2")])
    assert set(p.zichtbaar()) == {"2"}


def test_zonder_wijziging_niets_schrijven():
    p = Proef(order("1"))
    assert p.klant.tabellen[ko.ORDERS] and p.klant.tabellen[ko.ORDERS][0].pop("bijgewerkt")
    assert p.draai() == 0


def test_afgehandelde_regels_uit_de_csv():
    kop = ";".join(assemblage.KOLOMMEN)
    regels = [f"{s};{a};x;{g};01-01-2027;{k};1;{n};01-02-2027;5" for s, a, g, n, k in
              [("7", "P.GW10", 0, "1", "Klant A"), ("D", "P.GW10", 5, "2", "Klant A"),
               ("7", "P.THG40.L", 5, "3", "Klant A"), ("E", "P.ANDERS", 5, "4", "Klant A"),
               ("E", "P.ANDERS", 5, "5", "Klant zonder motor")]]
    uit = assemblage.lees_afgehandeld("\n".join([kop, *regels, kop]))
    assert [(r["productienummer"], r["status"]) for r in uit] == [("2", "D"), ("3", "7"), ("4", "E")]
    assert all({"project", "omschrijving", "aantal"} <= set(r) for r in uit) and uit[0]["aantal"] == 5


LAK = "P.LAK.RAL2008"


def lak_klaar(status="7", **extra):
    return {"productienummer": "L", "artikelnummer": LAK, "klant": "Klant A", "status": status, **extra}


def kleur(p, nummer="1"):
    return p.zichtbaar()[nummer]["omschrijving"].removeprefix("voorbeeld")


def test_lakkleur_bij_de_gw_en_lakregel_weg():
    p = Proef(order("1", nog=3, gemaakt=2), order("L", artikel=LAK))
    assert set(p.zichtbaar()) == {"1"} and kleur(p) == " · RAL 2008"
    assert p.draai() == 0
    p.draai([order("1")])  # lak klaar en uit de export: kleur blijft
    assert kleur(p) == " · RAL 2008"


def test_standaardkleur_alleen_gespoten_gw():
    p = Proef(order("1"), order("2", artikel="P.THG40.L1"), order("3", artikel="P.GXP20"),
              order("4", "Klant B"), order("L", "Klant B", artikel=LAK))
    assert [kleur(p, n) for n in "123"] == [" · RAL 5009", "", ""]


def test_bij_twijfel_geen_kleur():
    assert kleur(Proef(order("1"), order("L", artikel=LAK, nog=2))) == ""
    assert kleur(Proef(order("1"), order("L", artikel=LAK, nog=2),
                       order("M", artikel="P.LAK.RAL9005", nog=3))) == ""


def test_afgehandelde_lak():
    p = Proef(order("1"))
    p.draai(afgehandeld=[lak_klaar(project="P1", aantal=5)])
    assert kleur(p) == " · RAL 2008"
    p.draai(afgehandeld=[lak_klaar("X", project="P1", aantal=5)])  # vervallen
    assert kleur(p) == " · RAL 5009"
    p.draai(afgehandeld=[lak_klaar()])  # oude import, project onbekend
    assert kleur(p) == ""


def test_lakregel_die_al_zichtbaar_was_verdwijnt():
    p = Proef(order("1"), order("L", artikel=LAK))
    p.klant.tabellen[ko.ORDERS].append({**p.zichtbaar()["1"], "productienummer": "L", "artikelnummer": LAK})
    p.draai()
    assert set(p.zichtbaar()) == {"1"} and len(p.klant.tabellen[ko.ORDERS]) == 2
