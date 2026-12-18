# Pushmelding via ntfy (utils/ntfy.py): overgeslagen stappen en wekelijks onderhoud. Er wordt nooit echt een melding verstuurd: ntfy wordt nagebootst.
import datetime as dt
import io
import json
import urllib.error

import pytest

from tests.nep_supabase import NepSupabase
from utils import ntfy, onderhoud_melding
from utils.overgeslagen_melding import melding_tekst as melding_overgeslagen
from utils.ntfy import ntfy_instellingen, verstuur_melding
from utils.onderhoud import melding_tekst as melding_onderhoud

# Echt versturen blijft geblokkeerd (zie tests/conftest.py, ntfy_aan).
pytestmark = pytest.mark.usefixtures("ntfy_aan")

VANDAAG = dt.date(2026, 12, 4)
NEP = {"NTFY_KANAAL_ONDERHOUD": "voorbeeld-kanaal-123"}


class _Antwoord(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def test_instellingen():
    assert ntfy_instellingen({}, "NTFY_KANAAL_ONDERHOUD") is None
    assert ntfy_instellingen({"NTFY_KANAAL_ONDERHOUD": "geen geldige/naam"}, "NTFY_KANAAL_ONDERHOUD") is None
    inst = ntfy_instellingen(dict(NEP, APP_URL="https://app.voorbeeld.nl"), "NTFY_KANAAL_ONDERHOUD")
    assert inst == {"server": "https://ntfy.sh", "kanaal": "voorbeeld-kanaal-123", "token": "",
                    "app_url": "https://app.voorbeeld.nl"}
    eigen = ntfy_instellingen(dict(NEP, NTFY_SERVER="https://ntfy.voorbeeld.nl/", NTFY_TOKEN="nep"),
                              "NTFY_KANAAL_ONDERHOUD")
    assert eigen["server"] == "https://ntfy.voorbeeld.nl" and eigen["token"] == "nep"


def test_teksten():
    b = {"nr": "900002", "plaats": "WAS001", "operator": "Operator B"}
    titel, tekst = melding_overgeslagen([b] * 20)
    assert titel == "20 overgeslagen stappen"
    assert tekst.startswith("Order 900002: WAS001 (Operator B)") and "en nog 5" in tekst
    titel, tekst, prio, labels = melding_onderhoud({"status": "rood", "machine": "P60", "toelichting": "lekt"})
    assert titel.startswith("ROOD: P60") and "lekt" in tekst and prio == 5 and labels == ["rotating_light"]
    assert melding_onderhoud({"status": "oranje", "machine": "P90"})[2] == 3


def test_verstuur_melding(monkeypatch):
    gezien = {}

    def nep_urlopen(verzoek, timeout):
        gezien["adres"] = verzoek.full_url
        gezien["koppen"] = dict(verzoek.header_items())
        gezien["bericht"] = json.loads(verzoek.data)
        return _Antwoord(b'{"id": "x"}')

    monkeypatch.setattr(ntfy.urllib.request, "urlopen", nep_urlopen)
    inst = ntfy_instellingen(dict(NEP, APP_URL="https://app.voorbeeld.nl", NTFY_TOKEN="nep"),
                             "NTFY_KANAAL_ONDERHOUD")
    verstuur_melding(inst, "ROOD: P60", "Procesefficiëntie " + "x" * 5000, 5, ["rotating_light"])
    b = gezien["bericht"]
    assert gezien["adres"] == "https://ntfy.sh/"
    assert gezien["koppen"]["Authorization"] == "Bearer nep"
    assert b["topic"] == "voorbeeld-kanaal-123" and b["title"] == "ROOD: P60"
    assert b["priority"] == 5 and b["tags"] == ["rotating_light"] and b["click"] == "https://app.voorbeeld.nl"
    assert b["message"].startswith("Procesefficiëntie") and len(b["message"]) == ntfy.MAX_TEKENS


def test_verstuur_melding_fout(monkeypatch):
    def nep_urlopen(verzoek, timeout):
        raise urllib.error.HTTPError(verzoek.full_url, 429, "Too Many Requests", {},
                                     io.BytesIO(b'{"error": "limit reached"}'))

    monkeypatch.setattr(ntfy.urllib.request, "urlopen", nep_urlopen)
    with pytest.raises(RuntimeError, match="limit reached"):
        verstuur_melding(ntfy_instellingen(NEP, "NTFY_KANAAL_ONDERHOUD"), "t", "x")


def test_onderhoud_alleen_pushmelding(monkeypatch):
    gestuurd = []
    monkeypatch.setattr(onderhoud_melding, "verstuur_melding", lambda _i, titel, *_a: gestuurd.append(titel))
    db = NepSupabase({
        "onderhoud_controles": [
            {"id": 3, "machine": "P90", "status": "rood", "ingevuld_op": "2026-12-02T08:00:00+00:00",
             "laatste_mail_op": "2026-12-03"},
        ],
        "storingen": [],
    })
    assert onderhoud_melding.melding_ingesteld(NEP)
    assert onderhoud_melding.dagelijkse_herinneringen(db, NEP, VANDAAG) == (1, [])
    assert gestuurd == ["ROOD: P90 staat stil, monteur nodig"]
    # dezelfde dag geen tweede melding
    assert onderhoud_melding.dagelijkse_herinneringen(db, NEP, VANDAAG) == (0, [])


def test_ntfy_uit_stuurt_niets(monkeypatch):
    """Met NTFY_UIT=1 (tests en snelheidstest) zijn er geen instellingen, dus geen melding."""
    monkeypatch.setenv("NTFY_UIT", "1")
    assert ntfy_instellingen(NEP, "NTFY_KANAAL_ONDERHOUD") is None


def test_melding_gereed_product(monkeypatch):
    from utils import gereed_melding

    titel, tekst = gereed_melding.melding_tekst("GEREED-2", "VB-ART", "PO-VB-1", 3, "Operator A")
    assert titel == "Gereed product te controleren: 3 bakken op GEREED-2"
    assert "Order PO-VB-1" in tekst and "Artikel VB-ART" in tekst and "waskwaliteit" in tekst
    assert gereed_melding.melding_tekst("GEREED-1", "VB-ART", "", 1)[0].endswith("1 bak op GEREED-1")
    # zonder kanaal: geen melding
    assert gereed_melding.stuur_melding({}, "GEREED-1", "VB-ART", "", 1) is False
    verstuurd = []
    monkeypatch.setattr(gereed_melding, "verstuur_melding", lambda *a, **k: verstuurd.append(a))
    assert gereed_melding.stuur_melding({"NTFY_KANAAL_GEREED": "voorbeeld-gereed-123"}, "GEREED-1", "VB-ART",
                                        "PO-VB-1", 2)
    assert verstuurd[0][0]["kanaal"] == "voorbeeld-gereed-123" and "GEREED-1" in verstuurd[0][1]


def _bak(locatie, geplaatst, weg=None):
    return {"id": locatie, "locatie": locatie, "soort": "bak", "artikelnummer": "VB-ART", "po_nummer": "PO-VB-1",
            "aantal": 1, "bijgewerkt": geplaatst.isoformat(), "weggehaald_op": weg}


def test_herinnering_gereed_product(monkeypatch):
    from utils import gereed_melding as gm

    utc = dt.timezone.utc
    ma_9 = dt.datetime(2026, 12, 14, 9, 0, tzinfo=utc)  # maandag 9:00
    db = NepSupabase({"verspaning_dragers": [
        _bak("GEREED-1", ma_9 - dt.timedelta(hours=3)),       # staat 3 uur: herinnering
        _bak("GEREED-2", ma_9 - dt.timedelta(minutes=30)),    # staat een half uur: nog niet
        _bak("GEREED-3", ma_9 - dt.timedelta(hours=5), weg=ma_9.isoformat()),  # al weggehaald
        _bak("WAS001-1", ma_9 - dt.timedelta(hours=5)),       # andere plek
    ]})
    geheim = {"NTFY_KANAAL_GEREED": "voorbeeld-gereed-123"}
    verstuurd = []
    monkeypatch.setattr(gm, "verstuur_melding", lambda *a, **k: verstuurd.append(a))

    assert gm.stuur_herinnering(db, geheim, ma_9) == 1
    titel, tekst = verstuurd[-1][1], verstuurd[-1][2]
    assert titel.startswith("Herinnering: 1 bak") and "GEREED-1" in tekst and "GEREED-2" not in tekst
    assert "staat er 3 u 0 min" in tekst

    # om 7 uur: ochtendoverzicht met alle bakken die er nog staan, langst staande eerst
    ma_7 = ma_9.replace(hour=7)
    assert gm.stuur_herinnering(db, geheim, ma_7) == 2
    assert verstuurd[-1][1].startswith("Ochtendoverzicht gereed product: 2 bakken")
    assert verstuurd[-1][2].index("GEREED-1") < verstuurd[-1][2].index("GEREED-2")

    # buiten werktijd (16:00, weekend) of zonder kanaal: niets
    aantal = len(verstuurd)
    assert gm.stuur_herinnering(db, geheim, ma_9.replace(hour=16)) == 0
    assert gm.stuur_herinnering(db, geheim, ma_9 - dt.timedelta(days=1)) == 0  # zondag
    assert gm.stuur_herinnering(db, {}, ma_9) == 0
    assert len(verstuurd) == aantal

    # niemand lang genoeg: geen melding
    leeg = NepSupabase({"verspaning_dragers": [_bak("GEREED-2", ma_9 - dt.timedelta(minutes=30))]})
    assert gm.stuur_herinnering(leeg, geheim, ma_9) == 0 and len(verstuurd) == aantal


def test_afwijking_bak_op_gereed_maar_order_eind_gereed_in_bemet(monkeypatch):
    from utils import gereed_melding as gm

    utc = dt.timezone.utc
    ma_9 = dt.datetime(2026, 12, 14, 9, 0, tzinfo=utc)
    nu_staat = _bak("GEREED-1", ma_9 - dt.timedelta(minutes=30))  # order PO-VB-1 niet meer open: afwijking
    open_bak = dict(_bak("GEREED-2", ma_9 - dt.timedelta(minutes=30)), po_nummer="PO-VB-2")
    weg = _bak("GEREED-3", ma_9 - dt.timedelta(hours=5), weg=ma_9.isoformat())
    geheim = {"NTFY_KANAAL_GEREED": "voorbeeld-gereed-123"}
    verstuurd = []
    monkeypatch.setattr(gm, "verstuur_melding", lambda *a, **k: verstuurd.append(a))

    db = NepSupabase({"verspaning_dragers": [nu_staat, open_bak, weg],
                      "gegevens": [{"naam": "orders", "data": [{"ordernummer": "PO-VB-2"}]}]})
    # nog geen 2 uur: geen gewone herinnering, wel de afwijkingsmelding (alleen GEREED-1)
    assert gm.stuur_herinnering(db, geheim, ma_9) == 1
    titel, tekst = verstuurd[-1][1], verstuurd[-1][2]
    assert "eind gereedgemeld in Bemet" in titel and "GEREED-1" in tekst and "GEREED-2" not in tekst
    assert "niet op de juiste manier" in tekst and verstuurd[-1][3] == gm.HOOG

    # orders niet te lezen of leeg: geen valse melding
    for gegevens in ([], [{"naam": "orders", "data": []}]):
        leeg = NepSupabase({"verspaning_dragers": [nu_staat], "gegevens": gegevens})
        assert gm.stuur_herinnering(leeg, geheim, ma_9) == 0
