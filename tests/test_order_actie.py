# Tests voor de starttijd in het venster Order starten/stoppen (components/order_actie.py).
import datetime as dt

from components.order_actie import AMS, starttijd_van


def test_datum_en_tijd_worden_een_tijdstip_in_amsterdam():
    tijd = starttijd_van(dt.date(2026, 11, 30), dt.time(14, 55))
    assert tijd == dt.datetime(2026, 11, 30, 14, 55, tzinfo=AMS)


def test_lege_datum_geeft_none_in_plaats_van_fout():
    assert starttijd_van(None, dt.time(14, 55)) is None


def test_lege_tijd_geeft_none_in_plaats_van_fout():
    assert starttijd_van(dt.date(2026, 11, 30), None) is None
