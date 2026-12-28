# Tests voor het berekenen van levertijden (utils/levertijd.py).
# Alle orders, uren en tijden zijn verzonnen; geen echte database.
import copy
import datetime as dt
import random

import pytest

from utils.levertijd import bereken, heeft_voorrang

MA = dt.date(2027, 1, 11)  # maandag, week 2


def weken_vanaf(dag, aantal):
    return ["{}-{:02d}".format(*(dag + dt.timedelta(weeks=i)).isocalendar()[:2]) for i in range(aantal)]


def norm(dagen):
    return {"dagen": dagen, "aantal": 5, "bron": "verzonnen"}


def maak_invoer(vandaag=MA, aantal=10, capa=None, gepland=None, **extra):
    weken = weken_vanaf(vandaag, aantal)
    capa = capa or {"DR004": 50, "DR0042": 100, "VT003": 50, "FR002": 50, "WAS001": 50}
    stappen = ("Draaien", "Vertanden", "Frezen", "Wassen")
    return {
        "vandaag": vandaag, "vrije_dagen": set(), "weken": weken,
        "capaciteit": {p: {w: u for w in weken} for p, u in capa.items()},
        "gepland": {p: dict(zip(weken, uren)) for p, uren in (gepland or {}).items()},
        "machines": {"DR0042": 2}, "wip_gepland": {}, "wip_max": None,
        "normen": {
            "invoer": norm(1), "materiaal": norm(4), "einde": norm(1),
            "wachten": {(a, b): norm(1) for a in stappen for b in stappen},
            "uitbesteding": {"Harderij": norm(5)},
        },
        **extra,
    }


def m(plaats, uren):
    return {"soort": "machine", "plaats": plaats, "uren": uren}


HARDEN = {"soort": "uitbesteding", "bewerking": "Harderij"}


def order(nr, *stappen, gewenst=None, voorraad=True):
    return {"order": nr, "artikel": "VB", "omschrijving": "Voorbeeld", "aantal": 10, "gewenst": gewenst,
            "materiaal_op_voorraad": voorraad, "stappen": list(stappen)}


def een(o, invoer):
    return bereken([o], invoer)["orders"][0]


def dagen(uitkomst):
    return [(b["start"], b["eind"]) for b in uitkomst["blokken"]]


def jan(dag):
    return dt.date(2027, 1, dag)


# ---------------- Eén order ----------------
def test_keten_met_materiaal_en_wachttijden():
    u = een(order("1", m("DR004", 20), m("VT003", 10), voorraad=False), maak_invoer())
    assert u["status"] == "ok"
    # 1 dag invoer + 4 dagen materiaal, 2 dagen draaien, 1 wachten, 1 vertanden, 1 einde
    assert dagen(u) == [(jan(12), jan(15)), (jan(18), jan(19)), (jan(21), jan(21))]
    assert [b["soort"] for b in u["blokken"]] == ["materiaal", "machine", "machine"]
    assert (u["materiaal_bestellen"], u["eerste_start"], u["leverdatum"]) == (jan(12), jan(18), jan(22))
    assert u["levertijd_werkdagen"] == 10
    assert u["dagen_later"] is None
    assert (u["wacht_voorstel"], u["wacht_direct"]) == (1, 1)
    assert "wachten tussen Draaien en Vertanden" in [n["wat"] for n in u["gebruikte_normen"]]


def test_materiaal_onbekend_frezen_is_op_voorraad_de_rest_niet():
    frezen = een(order("1", m("FR002", 10), voorraad=None), maak_invoer())
    draaien = een(order("2", m("DR004", 10), voorraad=None), maak_invoer())
    assert frezen["materiaal_bestellen"] is None and frezen["eerste_start"] == MA
    assert draaien["materiaal_bestellen"] == jan(12)
    assert een(order("3", m("FR002", 10), voorraad=False), maak_invoer())["materiaal_bestellen"] == jan(12)


def test_materiaal_nooit_voor_vandaag_besteld():
    u = een(order("1", m("DR004", 10), gewenst=dt.date(2026, 12, 1), voorraad=False), maak_invoer())
    assert u["materiaal_bestellen"] == jan(12)
    assert u["dagen_later"] == (u["leverdatum"] - dt.date(2026, 12, 1)).days > 0


def test_niet_gehele_normen_naar_boven_afgerond():
    invoer = maak_invoer()
    invoer["normen"].update(invoer=norm(0.2), materiaal=norm(1.5), einde=norm(0.4))
    invoer["normen"]["wachten"][("Draaien", "Vertanden")] = norm(1.1)
    u = een(order("1", m("DR004", 10), m("VT003", 10), voorraad=False), invoer)
    assert dagen(u) == [(jan(12), jan(13)), (jan(14), jan(14)), (jan(19), jan(19))]
    assert u["leverdatum"] == jan(20)


def test_uitbesteding_tussen_twee_machines():
    u = een(order("1", m("DR004", 10), HARDEN, m("VT003", 10)), maak_invoer())
    assert dagen(u) == [(jan(11), jan(11)), (jan(12), jan(18)), (jan(19), jan(19))]
    assert u["wacht_voorstel"] == 0  # bij de uitbesteder is geen wachten op de vloer


def test_gewenste_datum_later_dan_nodig_hele_keten_later():
    u = een(order("1", m("DR004", 20), m("VT003", 10), gewenst=dt.date(2027, 2, 12), voorraad=False), maak_invoer())
    assert u["leverdatum"] == dt.date(2027, 2, 12) and u["dagen_later"] == 0
    assert dagen(u)[-1] == (dt.date(2027, 2, 11), dt.date(2027, 2, 11))
    assert dagen(u)[1] == (dt.date(2027, 2, 8), dt.date(2027, 2, 9))
    assert u["materiaal_bestellen"] == dt.date(2027, 2, 2)


def test_gewenste_datum_in_weekend_of_op_vrije_dag():
    o = order("1", m("DR004", 10), gewenst=jan(24))  # zondag
    assert een(o, maak_invoer())["leverdatum"] == jan(22)
    u = een(o, maak_invoer(vrije_dagen={jan(22)}))
    assert (u["leverdatum"], u["dagen_later"]) == (jan(21), 0)


def test_gewenste_datum_na_de_laatste_week():
    u = een(order("1", m("DR004", 10), gewenst=dt.date(2028, 1, 3)), maak_invoer(aantal=3))
    assert u["status"] == "past_niet" and u["leverdatum"] is None and "gewenste datum" in u["reden"]


def test_controle_wordt_overgeslagen():
    met = een(order("1", m("DR004", 10), m("CONT01", 5), m("VT003", 10), m("CONT01", 1)), maak_invoer())
    zonder = een(order("1", m("DR004", 10), m("VT003", 10)), maak_invoer())
    assert met["blokken"] == zonder["blokken"]


def test_stap_met_nul_uur():
    invoer = maak_invoer(gepland={"VT003": [50] * 10})  # vertanden helemaal vol
    uit = bereken([order("1", m("DR004", 10), m("VT003", 0), m("WAS001", 5))], invoer)
    u = uit["orders"][0]
    assert dagen(u) == [(jan(11), jan(11)), (jan(13), jan(13)), (jan(15), jan(15))]
    assert all(v["nieuw"] == 0 for v in uit["bezetting"]["VT003"].values())


def test_oude_plaats_wordt_huidige_plaats():
    u = een(order("1", m("DR0041", 10)), maak_invoer())
    assert u["blokken"][0]["plaats"] == "DR0042"


# ---------------- Capaciteit ----------------
def test_nooit_boven_capaciteit_over_meer_orders():
    invoer = maak_invoer(gepland={"DR004": [30, 45, 20]})
    uit = bereken([order(str(i), m("DR004", 27)) for i in range(4)], invoer)
    weken = uit["weken"]
    nieuw = [uit["bezetting"]["DR004"][w]["nieuw"] for w in weken]
    vrij = [20, 5, 30] + [50] * 7
    assert all(n <= v + 1e-6 for n, v in zip(nieuw, vrij))
    assert nieuw[1:3] == pytest.approx([5, 30])
    assert sum(nieuw) == pytest.approx(108)


def test_te_veel_geplande_uren_schuiven_door():
    invoer = maak_invoer(gepland={"DR004": [120, 10, 0]})  # 70 over -> wk 3 vol, 30 naar wk 4
    uit = bereken([order("1", m("DR004", 20))], invoer)
    assert uit["orders"][0]["eerste_start"] == jan(25)
    assert uit["orders"][0]["blokken"][0]["eind"] == jan(29)
    assert [uit["bezetting"]["DR004"][w]["gepland"] for w in uit["weken"][:3]] == [120, 10, 0]
    assert (uit["kpi"]["knelpunt"], uit["kpi"]["knelpunt_tot_week"]) == ("DR004", "2027-04")


def test_een_order_gebruikt_een_machine_van_de_twee():
    uit = bereken([order("1", m("DR0042", 50)), order("2", m("DR0042", 50))], maak_invoer())
    for u in uit["orders"]:  # 100 u met 2 machines = 10 u per machine per dag; samen in dezelfde week
        assert dagen(u) == [(jan(11), jan(15))]
    assert uit["bezetting"]["DR0042"]["2027-02"]["nieuw"] == pytest.approx(100)


def test_stappen_kloppen_na_naar_achteren_schuiven():
    # Vertanden zit tot en met week 4 vol: draaien start pas kort daarvoor
    invoer = maak_invoer(gepland={"VT003": [50, 50, 50]})
    u = een(order("1", m("DR004", 20), m("VT003", 10)), invoer)
    draaien, vertanden = dagen(u)
    assert vertanden == (dt.date(2027, 2, 1), dt.date(2027, 2, 1))
    assert draaien == (jan(27), jan(28))
    assert u["wacht_voorstel"] == 1 and u["wacht_direct"] == 13


def test_past_niet_binnen_de_weken_en_geen_beslag():
    uit = bereken([order("1", m("DR004", 10), m("VT003", 999))], maak_invoer(aantal=3))
    u = uit["orders"][0]
    assert u["status"] == "past_niet" and u["leverdatum"] is None and u["blokken"] == []
    assert all(v["nieuw"] == 0 for p in uit["bezetting"].values() for v in p.values())
    # Ook het einde (tot gereed) moet passen: precies vol op de laatste dag kan dus niet
    assert een(order("2", m("DR004", 150)), maak_invoer(aantal=3))["status"] == "past_niet"
    assert een(order("3", m("DR004", 140)), maak_invoer(aantal=3))["status"] == "ok"


# ---------------- Kalender ----------------
def test_vrije_dagen_en_weekend_overgeslagen():
    invoer = maak_invoer(vrije_dagen={jan(13)})
    invoer["capaciteit"]["DR004"]["2027-02"] = 40  # al verminderd voor de vrije dag
    uit = bereken([order("1", m("DR004", 50))], invoer)
    assert dagen(uit["orders"][0]) == [(jan(11), jan(18))]
    assert uit["bezetting"]["DR004"]["2027-02"]["nieuw"] == pytest.approx(40)
    assert uit["orders"][0]["leverdatum"] == jan(19)


def test_halverwege_de_week_en_in_het_weekend():
    invoer = maak_invoer(vandaag=jan(14))
    invoer["capaciteit"]["DR004"]["2027-02"] = 20  # nog do en vr
    assert dagen(een(order("1", m("DR004", 30)), invoer)) == [(jan(14), jan(18))]
    zondag = maak_invoer(vandaag=jan(17), gepland={"DR004": [50]})
    # De week is voorbij: de geplande uren schuiven door naar de volgende week
    assert een(order("1", m("DR004", 5)), zondag)["eerste_start"] == jan(25)


def test_jaarwisseling_met_week_53():
    vandaag = dt.date(2026, 12, 28)
    vrij = {dt.date(2027, 1, 1)}
    invoer = maak_invoer(vandaag=vandaag, aantal=4, vrije_dagen=vrij)
    assert invoer["weken"][:2] == ["2026-53", "2027-01"]
    invoer["capaciteit"]["DR004"]["2026-53"] = 40
    uit = bereken([order("1", m("DR004", 60))], invoer)
    assert dagen(uit["orders"][0]) == [(vandaag, jan(5))]
    assert [uit["bezetting"]["DR004"][w]["nieuw"] for w in uit["weken"][:2]] == pytest.approx([40, 20])
    assert [uit["wip"][w]["nieuw"] for w in uit["weken"]] == [1, 1, 0, 0]


# ---------------- Voorrang ----------------
def test_heeft_voorrang():
    assert heeft_voorrang(order("1", m("DR004", 1), m("VT003", 1)))
    assert heeft_voorrang(order("1", m("DR004", 1), HARDEN))
    assert not heeft_voorrang(order("1", m("DR004", 1), m("WAS001", 1), m("CONT01", 1)))
    assert not heeft_voorrang(order("1", m("FR002", 1), m("AFPERS", 1)))


def test_voorrang_krijgt_de_vrije_uren_eerst():
    orders = [
        order("geen datum", m("DR004", 10)),
        order("vroeg", m("DR004", 10), gewenst=jan(11)),
        order("voorrang laat", m("DR004", 10), HARDEN, gewenst=jan(20)),
        order("voorrang vroeg", m("DR004", 10), HARDEN, gewenst=jan(12)),
    ]
    uit = bereken(orders, maak_invoer())["orders"]
    assert [o["order"] for o in uit] == ["voorrang vroeg", "voorrang laat", "vroeg", "geen datum"]
    assert [o["eerste_start"] for o in uit] == [jan(11), jan(12), jan(13), jan(14)]
    assert [o["voorrang"] for o in uit] == [True, True, False, False]


# ---------------- WIP ----------------
def test_wip_maximum_schuift_start_op():
    orders = [order("1", m("DR004", 10)), order("2", m("VT003", 10)), order("3", m("FR002", 10))]
    uit = bereken(orders, maak_invoer(wip_max=1))
    assert [o["eerste_start"] for o in uit["orders"]] == [jan(11), jan(18), jan(25)]
    assert [o["wip_verschoven"] for o in uit["orders"]] == [0, 5, 10]
    assert max(w["nieuw"] for w in uit["wip"].values()) == 1
    vrij = bereken(orders, maak_invoer(wip_max=None))
    assert vrij["wip"]["2027-02"]["nieuw"] == 3 and vrij["kpi"]["wip_hoogste"] == 3


def test_eigen_maximum_voor_vertanden():
    # Twee orders met vertanden na elkaar, een order zonder vertanden wordt niet geraakt
    orders = [order(str(i), m("DR0042", 10), m("VT003", 10)) for i in range(2)] + [order("los", m("FR002", 10))]
    uit = bereken(orders, maak_invoer(wip_vertanden_max=1))
    assert [o["wip_verschoven"] > 0 for o in uit["orders"]] == [False, True, False]
    assert max(w["nieuw"] for w in uit["wip_vertanden"].values()) == 1
    assert uit["wip_vertanden_max"] == 1 and uit["wip"]["2027-02"]["nieuw"] == 2
    vrij = bereken(orders, maak_invoer())
    assert vrij["wip_vertanden"]["2027-02"]["nieuw"] == 2


def test_vertanden_telt_niet_meer_na_het_vertanden():
    uit = bereken([order("1", m("VT003", 10), m("WAS001", 150))], maak_invoer())
    assert sum(w["nieuw"] for w in uit["wip"].values()) > sum(w["nieuw"] for w in uit["wip_vertanden"].values()) == 1


def test_wip_vol_rond_gewenste_datum_start_eerder():
    wip = {"2027-05": 5, "2027-06": 5, "2027-07": 5}
    o = order("1", m("DR004", 10), gewenst=dt.date(2027, 2, 12))
    u = een(o, maak_invoer(wip_gepland=wip, wip_max=5))
    # Weken 5 t/m 7 vol: klaar op vrijdag van week 4, een week vóór de volle weken, en dus op tijd
    assert (u["eerste_start"], u["dagen_later"], u["wip_vol"]) == (jan(29), 0, ["de hele hal"])
    assert u["wip_verschoven"] < 0
    # Eerder is er ook geen plek: dan pas later
    wip.update({"2027-02": 5, "2027-03": 5, "2027-04": 5})
    u = een(o, maak_invoer(wip_gepland=wip, wip_max=5))
    assert u["eerste_start"] == dt.date(2027, 2, 22) and u["wip_verschoven"] > 0 and u["dagen_later"] > 0


def test_volgorde_zonder_of_met_verstreken_datum_op_tekort():
    def o(nr, artikel, gewenst, *stappen):
        return {**order(nr, *(stappen or [m("DR004", 5)]), gewenst=gewenst), "artikel": artikel}

    orders = [o("later", "W", jan(29)), o("leeg", "X", None), o("leeg-tekort", "A", None),
              o("voorbij-tekort", "B", jan(4)), o("voorbij", "Y", jan(5)), o("datum-tekort", "B", jan(28)),
              o("voorrang", "Z", None, m("DR004", 5), m("VT003", 5))]
    uit = bereken(orders, maak_invoer(tekort={"A": 0.2, "B": 0.9}))
    assert [u["order"] for u in uit["orders"]] == [
        "voorrang", "voorbij-tekort", "leeg-tekort", "voorbij", "datum-tekort", "later", "leeg"]


def test_wip_al_boven_maximum_door_lopende_orders():
    wip = dict(zip(weken_vanaf(MA, 10), [7, 6, 5, 4]))
    uit = bereken([order("1", m("DR004", 10))], maak_invoer(wip_gepland=wip, wip_max=5))
    assert uit["orders"][0]["eerste_start"] == dt.date(2027, 2, 1)
    assert (uit["kpi"]["wip_hoogste"], uit["kpi"]["wip_hoogste_week"]) == (7, "2027-02")
    # Nooit plek: past niet, en de berekening stopt gewoon
    vol = dict.fromkeys(weken_vanaf(MA, 10), 9)
    assert een(order("1", m("DR004", 10)), maak_invoer(wip_gepland=vol, wip_max=5))["status"] == "past_niet"
    u = een(order("1", m("DR004", 10)), maak_invoer(wip_max=0))
    assert u["status"] == "past_niet" and "WIP" in u["reden"] and "hele hal" in u["reden"]
    u = een(order("1", m("VT003", 10)), maak_invoer(wip_vertanden_max=0))
    assert "Vertanden" in u["reden"]


def test_wip_telt_uitbesteding_mee():
    uit = bereken([order("1", m("DR004", 10), HARDEN)], maak_invoer())
    assert [uit["wip"][w]["nieuw"] for w in uit["weken"][:3]] == [1, 1, 0]


# ---------------- Ontbrekende gegevens ----------------
@pytest.mark.parametrize("pad, tekst", [
    (("invoer",), "invoer order"),
    (("materiaal",), "materiaal"),
    (("einde",), "einde"),
    (("wachten", ("Draaien", "Vertanden")), "wachten tussen Draaien en Vertanden"),
    (("uitbesteding", "Harderij"), "uitbesteding Harderij"),
])
@pytest.mark.parametrize("leeg", [None, "weg"])
def test_ontbrekende_norm_is_onvolledig(pad, tekst, leeg):
    invoer = maak_invoer()
    doel = invoer["normen"]
    for sleutel in pad[:-1]:
        doel = doel[sleutel]
    if leeg == "weg":
        del doel[pad[-1]]
    else:
        doel[pad[-1]] = None
    uit = bereken([order("1", m("DR004", 10), m("VT003", 10), HARDEN, voorraad=False)], invoer)
    u = uit["orders"][0]
    assert u["status"] == "onvolledig" and u["leverdatum"] is None and u["blokken"] == []
    assert len(u["ontbreekt"]) == 1 and tekst in u["ontbreekt"][0]
    assert all(v["nieuw"] == 0 for p in uit["bezetting"].values() for v in p.values())
    assert all(w["nieuw"] == 0 for w in uit["wip"].values())


def test_onbekende_plaats_uren_of_geen_stappen_is_onvolledig():
    u = een(order("1", m("DR003", 10), m("DR004", None)), maak_invoer())
    assert u["status"] == "onvolledig"
    assert "DR003" in u["ontbreekt"][0] and "uren" in u["ontbreekt"][1]
    assert een(order("2"), maak_invoer())["status"] == "onvolledig"
    assert een(order("3", m("CONT01", 1)), maak_invoer())["status"] == "onvolledig"


def test_norm_die_niet_nodig_is_mag_ontbreken():
    invoer = maak_invoer()
    invoer["normen"].update(invoer=None, materiaal=None, uitbesteding={}, wachten={})
    assert een(order("1", m("DR004", 10)), invoer)["status"] == "ok"


# ---------------- Geheel ----------------
def test_lege_orderlijst():
    uit = bereken([], maak_invoer(gepland={"DR004": [30]}, wip_gepland={"2027-03": 4}))
    assert uit["orders"] == []
    assert uit["bezetting"]["DR004"]["2027-02"] == {"capaciteit": 50, "gepland": 30, "nieuw": 0}
    assert uit["kpi"] == {"op_tijd": 0, "met_datum": 0, "totaal": 0, "knelpunt": None, "knelpunt_tot_week": None,
                          "wacht_voorstel": 0, "wacht_direct": 0, "wip_hoogste": 4, "wip_hoogste_week": "2027-03"}


def test_kpi_op_tijd():
    orders = [order("1", m("DR004", 10), gewenst=jan(20)), order("2", m("VT003", 10), gewenst=jan(11)),
              order("3", m("FR002", 10)), order("4", m("DR003", 10), gewenst=jan(20))]
    kpi = bereken(orders, maak_invoer())["kpi"]
    assert (kpi["op_tijd"], kpi["met_datum"], kpi["totaal"]) == (1, 3, 4)


@pytest.mark.parametrize("seed", range(60))
def test_grenzen_met_willekeurige_orders(seed):
    r = random.Random(seed)
    vandaag = dt.date(2026, 12, 14) + dt.timedelta(days=r.randrange(21))
    plaatsen = ["DR004", "DR0042", "VT003", "FR002", "WAS001"]
    vrij = {vandaag + dt.timedelta(days=r.randrange(60)) for _ in range(6)}
    invoer = maak_invoer(
        vandaag=vandaag, aantal=16, vrije_dagen=vrij,
        gepland={p: [r.uniform(0, 80) for _ in range(6)] for p in plaatsen},
        wip_max=r.choice([None, 2, 4, 6]),
    )
    for p in plaatsen:
        for w in invoer["weken"]:
            invoer["capaciteit"][p][w] *= r.choice([0, 0.5, 1, 1])
    invoer["wip_gepland"] = {w: r.randrange(6) for w in invoer["weken"][:5]}
    invoer["wip_vertanden_max"] = r.choice([None, 1, 2])
    invoer["wip_vertanden_gepland"] = {w: r.randrange(3) for w in invoer["weken"][:3]}
    normen = invoer["normen"]
    for naam in ("invoer", "materiaal", "einde"):
        normen[naam] = norm(round(r.uniform(0, 6), 1))
    normen["wachten"] = {k: norm(round(r.uniform(0, 3), 1)) for k in normen["wachten"]}
    orders = [
        order(str(i), *[HARDEN if r.random() < 0.2 else m(r.choice(plaatsen), r.choice([0, r.uniform(1, 60)]))
                        for _ in range(r.randint(1, 4))],
              gewenst=r.choice([None, vandaag + dt.timedelta(days=r.randrange(-20, 90))]),
              voorraad=r.choice([True, False, None]))
        for i in range(12)
    ]
    voor = copy.deepcopy((orders, invoer))
    uit = bereken(orders, invoer)
    assert (orders, invoer) == voor  # invoer blijft ongewijzigd
    assert bereken(orders, invoer) == uit

    for p, per_week in uit["bezetting"].items():
        over = 0
        for v in per_week.values():
            over += v["gepland"]
            over -= min(over, v["capaciteit"])
            if v["nieuw"]:
                assert v["gepland"] + v["nieuw"] <= v["capaciteit"] + 1e-4
                assert over < 1e-6  # eerst de achterstand weg
        # Alles wat gepland is, staat ook precies één keer in de bezetting
        assert sum(v["nieuw"] for v in per_week.values()) == pytest.approx(
            sum(b["uren"] for o in uit["orders"] for b in o["blokken"] if b["plaats"] == p), abs=1e-3)

    assert any(o["status"] == "ok" for o in uit["orders"])
    tellers = dict.fromkeys(uit["weken"], 0)
    for o in uit["orders"]:
        assert o["status"] in ("ok", "past_niet")
        if o["status"] != "ok":
            continue
        blokken = [b for b in o["blokken"] if b["soort"] != "materiaal"]
        werkdag = [vandaag + dt.timedelta(days=i) for i in range(7 * 16)]
        werkdag = [d for d in werkdag if d.weekday() < 5 and d not in vrij]
        nr = werkdag.index  # geeft een fout als een datum geen werkdag is
        for b in o["blokken"]:
            assert vandaag <= b["start"] <= b["eind"]
            nr(b["start"]), nr(b["eind"])
        for a, b in zip(blokken, blokken[1:]):
            wacht = 0
            if a["soort"] == b["soort"] == "machine":
                wacht = normen["wachten"][(a["stap"], b["stap"])]["dagen"]
            assert nr(b["start"]) - nr(a["eind"]) - 1 >= wacht
        for b in blokken:
            if b["soort"] == "uitbesteding":
                assert nr(b["eind"]) - nr(b["start"]) + 1 == 5
        assert nr(o["leverdatum"]) - nr(blokken[-1]["eind"]) >= normen["einde"]["dagen"]
        if o["materiaal_bestellen"]:
            assert o["materiaal_bestellen"] >= vandaag
            assert nr(o["materiaal_bestellen"]) >= normen["invoer"]["dagen"]
            assert nr(blokken[0]["start"]) - nr(o["materiaal_bestellen"]) >= normen["materiaal"]["dagen"]
        if o["wip_verschoven"] < 0:  # eerder starten mag alleen als de order daarmee op tijd is
            assert o["dagen_later"] == 0
        if o["eerste_start"]:
            van, tot = ("{}-{:02d}".format(*d.isocalendar()[:2]) for d in (o["eerste_start"], blokken[-1]["eind"]))
            for w in uit["weken"]:
                tellers[w] += van <= w <= tot
    assert tellers == {w: v["nieuw"] for w, v in uit["wip"].items()}
    if invoer["wip_vertanden_max"] is not None:
        assert all(not v["nieuw"] or v["gepland"] + v["nieuw"] <= invoer["wip_vertanden_max"]
                   for v in uit["wip_vertanden"].values())
    if invoer["wip_max"] is not None:
        assert all(not v["nieuw"] or v["gepland"] + v["nieuw"] <= invoer["wip_max"] for v in uit["wip"].values())
