from data.bewerkingsplaatsen import juiste_plaats, groep_van, omschrijving_van
from utils.status import PLAATS_OMZETTEN


def test_freesmachines_codes_uit_bemet():
    assert omschrijving_van("FR001") == "H50-1"
    assert omschrijving_van("FR002") == "H50-2"
    assert omschrijving_van("FR003") == "H50-3"
    assert omschrijving_van("FR004") == "HEC500D 2"
    assert omschrijving_van("FR005") == "HEC500D 1"
    assert all(groep_van(f"FR00{i}") == "C" for i in range(1, 6))


def test_oude_app_codes_frezen():
    for oud, nieuw in (("FR006", "FR001"), ("FR007", "FR002"), ("FR008", "FR003")):
        assert juiste_plaats(oud) == nieuw
        assert PLAATS_OMZETTEN[oud] == nieuw


def test_overige_gesplitst_in_wassen_afpersen_brootsen():
    from data.bewerkingsplaatsen import GROEP_NAMEN, groepnaam_van
    from utils.overgeslagen import is_verplicht

    assert [GROEP_NAMEN[g] for g in "GHI"] == ["Wassen", "Afpersen", "Brootsen"]
    assert groep_van("WAS001") == groep_van("WAS002") == "G"
    assert groep_van("AFPERS") == "H" and groep_van("BR001") == "I"
    assert groepnaam_van("AFPERS") == "H - Afpersen"
    assert not any(groep_van(p) == "F" for p in ("WAS001", "WAS002", "AFPERS", "BR001"))
    assert all(is_verplicht(p) for p in ("WAS001", "AFPERS", "BR001"))
