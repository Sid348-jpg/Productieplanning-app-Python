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
