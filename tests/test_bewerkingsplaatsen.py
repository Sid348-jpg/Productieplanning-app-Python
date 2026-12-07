from data.bewerkingsplaatsen import juiste_plaats, groep_van
from utils.status import PLAATS_OMZETTEN


def test_fr001_is_h50_1():
    # FR001 is de oude code van H50-1 (FR006)
    assert juiste_plaats("FR001") == "FR006"
    assert groep_van("FR001") == "C"
    assert PLAATS_OMZETTEN["FR001"] == "FR006"
