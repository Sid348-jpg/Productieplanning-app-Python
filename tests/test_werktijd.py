# Tests voor utils/werktijd.py: rekenen met het werkrooster.
import datetime as dt

from utils.werktijd import dag_venster, is_dagdienst_week, rooster_minuten, werkdagen_in_minuten

MAANDAG = dt.date(2026, 3, 2)
VRIJDAG = dt.date(2026, 3, 6)
ZATERDAG = dt.date(2026, 3, 7)


def test_netto_minuten_maandag_en_vrijdag():
    # Maandag 06:00-22:45 min 120 min pauze, vrijdag 06:00-22:00 min 120 min pauze
    assert dag_venster(MAANDAG)["netto"] == 885
    assert dag_venster(VRIJDAG)["netto"] == 840


def test_weekend_en_vrije_dag_tellen_niet():
    assert dag_venster(ZATERDAG) is None
    assert dag_venster(MAANDAG, vrije_dagen={MAANDAG}) is None


def test_laatste_weken_van_het_jaar_alleen_dagdienst():
    # 2026 heeft 53 weken; week 52 en 53 zijn dagdienst (38 uur / 5 dagen = 456 min)
    laatste_maandag = dt.date(2026, 12, 28)
    assert is_dagdienst_week(laatste_maandag)
    assert not is_dagdienst_week(MAANDAG)
    assert dag_venster(laatste_maandag)["netto"] == 456


def test_rooster_minuten_hele_werkdag():
    van = dt.datetime.combine(MAANDAG, dt.time(0, 0))
    tot = dt.datetime.combine(MAANDAG, dt.time(23, 59))
    assert round(rooster_minuten(van, tot)) == 885


def test_rooster_minuten_over_weekend_telt_alleen_werktijd():
    van = dt.datetime.combine(VRIJDAG, dt.time(0, 0))
    tot = dt.datetime(2026, 3, 9, 23, 59)  # maandag erna
    assert round(rooster_minuten(van, tot)) == 840 + 885


def test_rooster_minuten_lege_of_omgekeerde_periode():
    moment = dt.datetime(2026, 3, 2, 10, 0)
    assert rooster_minuten(moment, moment) == 0.0
    assert rooster_minuten(moment, moment - dt.timedelta(hours=1)) == 0.0
    assert rooster_minuten(None, moment) == 0.0


def test_werkdagen_in_minuten_slaat_weekend_over():
    # De 1 werkdag vóór maandag is de vrijdag ervoor
    assert werkdagen_in_minuten(dt.date(2026, 3, 9), 1) == 840
