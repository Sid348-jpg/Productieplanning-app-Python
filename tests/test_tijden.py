# Tests voor utils/tijden.py: werkelijke tegenover geplande insteltijd en cyclustijd.
from utils.tijden import (
    geplande_tijden,
    kleur_verschil,
    overzicht,
    tijden_regels,
    verschil_procent,
)

WEEKBEZETTING = [
    # cyclustijd in minuten (1,5 min = 90 sec), insteltijd in minuten
    {"productienummer": "100/001", "plaats": "DR004", "insteltijd": 60, "cyclustijd": 1.5},
    {"productienummer": "100/001", "plaats": "DR004", "insteltijd": 60, "cyclustijd": 1.5},
    {"productienummer": "101", "plaats": "DR004", "insteltijd": 0, "cyclustijd": 0},
]


def reg(order, operator, artikel, instel, cyclus, **extra):
    return {
        "productieordernr": order, "bewerkingsplaats": "DR004", "machine": "DR004",
        "operator": operator, "artikelnummer": artikel,
        "insteltijd_min": instel, "cyclustijd_sec": cyclus, **extra,
    }


def test_geplande_tijden_uit_weekbezetting_cyclustijd_naar_seconden():
    gepland = geplande_tijden(WEEKBEZETTING)
    assert gepland[("100", "DR004")] == (60, 90)
    assert gepland[("101", "DR004")] == (None, None)  # 0 = niet ingevuld


def test_verschil_en_kleur():
    assert verschil_procent(66, 60) == 10
    assert verschil_procent(54, 60) == -10
    assert verschil_procent(60, None) is None
    assert kleur_verschil(-10) == "groen"
    assert kleur_verschil(5) == "groen"
    assert kleur_verschil(10) == "oranje"
    assert kleur_verschil(25) == "rood"
    assert kleur_verschil(None) is None


def test_bewaarde_geplande_tijd_gaat_voor_weekbezetting():
    regels = tijden_regels(
        [reg("100", "Jan", "A1", 70, 100, geplande_insteltijd_min=50, geplande_cyclustijd_sec=80)],
        geplande_tijden(WEEKBEZETTING),
    )
    assert (regels[0]["plan_instel"], regels[0]["plan_cyclus"]) == (50, 80)


def test_zonder_bewaarde_tijd_uit_weekbezetting_en_lege_registratie_valt_weg():
    regels = tijden_regels(
        [reg("100", "Jan", "A1", 70, 100), reg("100", "Jan", "A1", None, None)],
        geplande_tijden(WEEKBEZETTING),
    )
    assert len(regels) == 1
    assert (regels[0]["plan_instel"], regels[0]["plan_cyclus"]) == (60, 90)


def test_overzicht_per_insteller_en_artikel():
    gepland = geplande_tijden(WEEKBEZETTING)
    regels = tijden_regels(
        [
            reg("100", "Jan", "A1", 60, 90, insteller="Jan"),
            reg("100", "Kees", "A1", 72, 108, insteller="Jan"),
            reg("100", "Jan", "A1", 54, None, insteller="Piet"),
            reg("102", "Jan", "A2", 30, 45, insteller="Jan"),  # niet in de weekbezetting
        ],
        gepland,
    )
    rijen = {(r["insteller"], r["artikelnummer"]): r for r in overzicht(regels)}
    jan = rijen[("Jan", "A1")]
    assert jan["aantal"] == 2
    assert jan["operators"] == ["Jan", "Kees"]  # ter info: wie de afkeur invulde
    assert jan["instel"] == 66 and jan["plan_instel"] == 60
    assert round(jan["verschil_instel"]) == 10
    assert round(jan["verschil_cyclus"]) == 10
    piet = rijen[("Piet", "A1")]
    assert round(piet["verschil_instel"]) == -10 and piet["cyclus"] is None
    assert rijen[("Jan", "A2")]["verschil_instel"] is None


def test_oude_registratie_zonder_insteller_is_onbekend():
    regels = tijden_regels([reg("100", "Jan", "A1", 60, 90)], {})
    assert regels[0]["insteller"] == "Onbekend"
    assert overzicht(regels)[0]["insteller"] == "Onbekend"


# ---------------- Per artikelnummer en signaal 'Bemet aanpassen' ----------------
from utils.tijden import bemet_signaal, melding_tekst, per_artikel, signalen_per_artikel  # noqa: E402


def regel(datum, instel, plan_instel=60, cyclus=None, plan_cyclus=None, artikel="VB-1", plek="DR004"):
    return {
        "artikelnummer": artikel, "bewerkingsplaats": plek, "datum": datum, "instel": instel, "plan_instel": plan_instel,
        "cyclus": cyclus, "plan_cyclus": plan_cyclus,
    }


def test_per_artikel_laatst_gemaakt_bovenaan_en_regels_nieuw_naar_oud():
    regels = [
        regel("2026-01-05T10:00:00+00:00", 60, artikel="VB-OUD"),
        regel("2026-03-01T10:00:00+00:00", 66, artikel="VB-NIEUW"),
        regel("2026-02-01T10:00:00+00:00", 60, artikel="VB-NIEUW"),
    ]
    uitkomst = per_artikel(regels)
    assert [r["artikelnummer"] for r in uitkomst] == ["VB-NIEUW", "VB-OUD"]
    assert [r["datum"][:10] for r in uitkomst[0]["regels"]] == ["2026-03-01", "2026-02-01"]
    assert uitkomst[0]["aantal"] == 2
    assert uitkomst[0]["verschil_instel"] == 5  # gemiddeld 63 tegen 60


def test_signaal_twee_keer_op_rij_meer_dan_10_procent():
    regels = [regel("2026-03-01", 67), regel("2026-02-01", 68)]  # +11,7% en +13,3%
    signaal = bemet_signaal(regels, "instel")
    assert signaal["gepland"] == 60
    assert signaal["advies"] == 67.5  # middelste van 2 = gemiddelde
    assert bemet_signaal([regel("2026-03-01", 67), regel("2026-02-01", 60)], "instel") is None


def test_signaal_een_keer_meer_dan_25_procent_ook_sneller():
    assert bemet_signaal([regel("2026-03-01", 80)], "instel")["advies"] == 80  # +33%
    assert bemet_signaal([regel("2026-03-01", 40)], "instel")["verschil"] < -25  # sneller telt ook
    assert bemet_signaal([regel("2026-03-01", 74)], "instel") is None  # +23%, maar 1 keer


def test_advies_is_middelste_van_de_laatste_drie():
    regels = [
        regel("2026-04-01", 90), regel("2026-03-01", 70), regel("2026-02-01", 75),
        regel("2026-01-01", 200),  # vierde telt niet mee
    ]
    assert bemet_signaal(regels, "instel")["advies"] == 75


def test_na_aangepast_in_bemet_tellen_alleen_nieuwe_registraties():
    regels = [regel("2026-03-01", 90), regel("2026-02-01", 90)]
    assert bemet_signaal(regels, "instel", aangepast_op="2026-03-15") is None
    aanpassingen = [{"artikelnummer": "VB-1", "soort": "instel", "aangepast_op": "2026-03-15"}]
    assert signalen_per_artikel(regels, aanpassingen) == {}
    # Cyclustijd is niet aangepast: blijft staan
    regels = [regel("2026-03-01", 90, cyclus=60, plan_cyclus=40)]
    assert list(signalen_per_artikel(regels, aanpassingen)[("VB-1", "DR004")]) == ["cyclus"]


def test_elke_werkplek_is_een_eigen_bewerking():
    regels = [regel("2026-03-02", 45, plan_instel=30, plek="FR001"), regel("2026-03-01", 90)]
    assert [(r["bewerkingsplaats"], r["aantal"]) for r in per_artikel(regels)] == [("FR001", 1), ("DR004", 1)]
    signalen = signalen_per_artikel(regels)
    assert signalen[("VB-1", "DR004")]["instel"]["advies"] == 90
    assert signalen[("VB-1", "FR001")]["instel"]["advies"] == 45
    aanpassing = {"artikelnummer": "VB-1", "soort": "instel", "aangepast_op": "2026-03-15"}
    een_plek = dict(aanpassing, bewerkingsplaats="DR004")
    assert list(signalen_per_artikel(regels, [een_plek])) == [("VB-1", "FR001")]
    assert signalen_per_artikel(regels, [aanpassing]) == {}  # oude regel zonder werkplek: alles


def test_zonder_geplande_tijd_geen_signaal():
    assert bemet_signaal([regel("2026-03-01", 90, plan_instel=None)], "instel") is None


def test_melding_tekst():
    titel, tekst = melding_tekst("VB-1", {"instel": {"gepland": 60, "advies": 80, "verschil": 33.3, "aantal": 1}})
    assert titel == "Bemet aanpassen: VB-1"
    assert tekst == "Insteltijd: gepland 60 min, laatste keer +33%. Advies: 80 min."


# ---------- Wassen: cyclustijd = bewerkingstijd / aantal ----------

def test_cyclustijd_wassen_alle_starts_en_stops_samen():
    from utils.tijden import bewerkingstijd_sec, cyclustijd_wassen, is_wassen
    runs = [  # verzonnen voorbeeld
        {"gestart_op": "2026-03-02T08:00:00+00:00", "gestopt_op": "2026-03-02T08:30:00+00:00"},
        {"gestart_op": "2026-03-02T10:00:00+00:00", "gestopt_op": "2026-03-02T10:20:00+00:00"},
        {"gestart_op": "2026-03-02T11:00:00+00:00", "gestopt_op": None},  # loopt nog: telt niet
    ]
    assert bewerkingstijd_sec(runs) == 3000
    assert cyclustijd_wassen(runs, 100) == 30.0
    assert cyclustijd_wassen(runs, 0) is None
    assert cyclustijd_wassen([], 10) is None
    assert is_wassen("WAS001") and is_wassen("was002") and not is_wassen("DR004")
