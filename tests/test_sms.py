# Sms'jes via CM.com (utils/sms.py) en de korte sms-teksten naast de mail
# (overgeslagen stappen en wekelijks onderhoud). Er wordt nooit echt een sms verstuurd:
# het versturen naar CM.com wordt nagebootst.
import datetime as dt
import io
import json
import urllib.error

import pytest

from tests.nep_supabase import NepSupabase
from utils import onderhoud_mail, sms
from utils.mail import sms_tekst as sms_overgeslagen
from utils.onderhoud import sms_tekst as sms_onderhoud
from utils.sms import passend, sms_instellingen, sms_tekens, telefoonnummer, verstuur_sms

VANDAAG = dt.date(2026, 12, 4)
NEP = {"CM_PRODUCTTOKEN": "nep-token", "SMS_ONTVANGERS_ONDERHOUD": ["06 12345678"]}


def test_telefoonnummer():
    assert telefoonnummer("06-12 34 56 78") == "0031612345678"
    assert telefoonnummer("+31 6 12345678") == "0031612345678"
    assert telefoonnummer("0032 470 123456") == "0032470123456"
    assert telefoonnummer("geen nummer") == ""
    assert telefoonnummer("") == ""


def test_instellingen():
    assert sms_instellingen({}, "SMS_ONTVANGERS_ONDERHOUD") is None
    assert sms_instellingen({"CM_PRODUCTTOKEN": "x"}, "SMS_ONTVANGERS_ONDERHOUD") is None
    inst = sms_instellingen(dict(NEP, SMS_AFZENDER="De Gier Drive Systems!"), "SMS_ONTVANGERS_ONDERHOUD")
    assert inst == {"token": "nep-token", "afzender": "De Gier Dri", "ontvangers": ["0031612345678"]}
    assert sms_instellingen(NEP, "SMS_ONTVANGERS_ONDERHOUD")["afzender"] == "DeGier"
    # los nummer als tekst mag ook
    assert sms_instellingen({"CM_PRODUCTTOKEN": "x", "S": "0612345678"}, "S")["ontvangers"] == ["0031612345678"]


def test_altijd_een_sms():
    assert sms_tekens("Procesefficiëntie – €5") == "Procesefficientie - EUR5"
    lang = passend("BEGIN ", "x" * 500, " EIND")
    assert len(lang) == 160 and lang.startswith("BEGIN ") and lang.endswith("... EIND")
    assert passend("kort", " midden", " eind") == "kort midden eind"


def test_tekst_overgeslagen():
    b = {"nr": "900002", "plaats": "WAS001", "sinds": dt.datetime(2026, 3, 5)}
    assert sms_overgeslagen([b]).startswith("Productieplanning: 1 overgeslagen stap. Order 900002: WAS001.")
    tekst = sms_overgeslagen([b, dict(b, nr="900003")] * 20)
    assert "40 overgeslagen stappen" in tekst and "O.a. order 900002" in tekst and len(tekst) <= 160


def test_tekst_onderhoud():
    rood = sms_onderhoud({"status": "rood", "machine": "P60", "toelichting": "lekt olie " * 40})
    assert rood.startswith("ROOD: P60 staat stil") and "Monteur ingezet" in rood and len(rood) <= 160
    oranje = sms_onderhoud({"status": "oranje", "machine": "P90", "toelichting": "lamp kapot"})
    assert oranje.startswith("ORANJE: P90") and "lamp kapot" in oranje


class _Antwoord(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def test_verstuur_sms_bericht_voor_cm(monkeypatch):
    gezien = {}

    def nep_urlopen(verzoek, timeout):
        gezien["adres"] = verzoek.full_url
        gezien["bericht"] = json.loads(verzoek.data)
        return _Antwoord(b'{"details": "Created 1 message(s)", "errorCode": 0}')

    monkeypatch.setattr(sms.urllib.request, "urlopen", nep_urlopen)
    verstuur_sms(sms_instellingen(NEP, "SMS_ONTVANGERS_ONDERHOUD"), "Test ë " + "x" * 300)
    msg = gezien["bericht"]["messages"]
    assert gezien["adres"] == sms.CM_ADRES
    assert msg["authentication"]["producttoken"] == "nep-token"
    assert msg["msg"][0]["to"] == [{"number": "0031612345678"}]
    assert msg["msg"][0]["from"] == "DeGier"
    assert len(msg["msg"][0]["body"]["content"]) == 160


def test_verstuur_sms_fout(monkeypatch):
    def nep_urlopen(verzoek, timeout):
        raise urllib.error.HTTPError(
            verzoek.full_url, 400, "Bad Request", {},
            io.BytesIO(b'{"details": "No account found for the given authentication", "errorCode": 101}'),
        )

    monkeypatch.setattr(sms.urllib.request, "urlopen", nep_urlopen)
    with pytest.raises(RuntimeError, match="No account found"):
        verstuur_sms(sms_instellingen(NEP, "SMS_ONTVANGERS_ONDERHOUD"), "test")


def _db():
    return NepSupabase({
        "onderhoud_controles": [
            {"id": 3, "machine": "P90", "status": "rood", "ingevuld_op": "2026-12-02T08:00:00+00:00",
             "laatste_mail_op": "2026-12-03"},
        ],
        "storingen": [],
    })


def test_onderhoud_alleen_sms(monkeypatch):
    sms_verstuurd, mail_verstuurd = [], []
    monkeypatch.setattr(onderhoud_mail, "verstuur_sms", lambda _i, tekst: sms_verstuurd.append(tekst))
    monkeypatch.setattr(onderhoud_mail, "verstuur", lambda *_a: mail_verstuurd.append(1))
    db = _db()
    assert onderhoud_mail.dagelijkse_herinneringen(db, NEP, VANDAAG) == (1, [])
    assert mail_verstuurd == [] and sms_verstuurd[0].startswith("ROOD: P90")
    # dezelfde dag geen tweede sms
    assert onderhoud_mail.dagelijkse_herinneringen(db, NEP, VANDAAG) == (0, [])


def test_onderhoud_mail_lukt_sms_niet(monkeypatch):
    def kapot(*_a):
        raise RuntimeError("CM.com niet bereikbaar")

    monkeypatch.setattr(onderhoud_mail, "verstuur", lambda *_a: None)
    monkeypatch.setattr(onderhoud_mail, "verstuur_sms", kapot)
    instellingen = dict(NEP, SMTP_SERVER="smtp.voorbeeld.nl", SMTP_GEBRUIKER="a@voorbeeld.nl",
                        SMTP_WACHTWOORD="nep", ONDERHOUD_MAIL_ONTVANGERS=["b@voorbeeld.nl"])
    db = _db()
    aantal, fouten = onderhoud_mail.dagelijkse_herinneringen(db, instellingen, VANDAAG)
    # mail is aangekomen: telt als gemeld, de datum blijft staan (geen dubbele mail)
    assert aantal == 1 and fouten == ["P90: sms: CM.com niet bereikbaar"]
    assert db.tabellen["onderhoud_controles"][0]["laatste_mail_op"] == VANDAAG.isoformat()


def test_onderhoud_alles_mislukt_dan_opnieuw(monkeypatch):
    def kapot(*_a):
        raise RuntimeError("weg")

    monkeypatch.setattr(onderhoud_mail, "verstuur_sms", kapot)
    db = _db()
    aantal, fouten = onderhoud_mail.dagelijkse_herinneringen(db, NEP, VANDAAG)
    assert aantal == 0 and fouten == ["P90: sms: weg"]
    # datum teruggezet: de volgende keer wordt het opnieuw geprobeerd
    assert db.tabellen["onderhoud_controles"][0]["laatste_mail_op"] == "2026-12-03"
