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
