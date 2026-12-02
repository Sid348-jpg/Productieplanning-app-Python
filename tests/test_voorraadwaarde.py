import pytest

from utils.voorraadwaarde import (
    artikelgroep,
    bedrag_naar_getal,
    controles,
    filter_artikelen,
    lees_tekst,
    lees_voorraadrapport,
    met_waarde,
    samenvatting_per_groep,
)

# Klein voorbeeld van een LM_MAT-rapport (kolommen op vaste plekken)
RAPPORT = (
    "Artikel nummer  Artikel Omschrijving  Voorraad  Kostprijs   Verkoopprijs\n"
    "F.1001          As lang               10        € 2,5000    € 5,0000\n"
    "P.2002          Plaat                 1.000     € 0,1000    € 0,2000\n"
    "S.3003          Schroef               -4        € 1,0000    € 2,0000\n"
    "M4004           Motor                 2         € 0,0000    € 0,0000\n"
    "\n"
)


def test_rapport_lezen():
    artikelen = lees_voorraadrapport(RAPPORT)
    assert [a["artikelnummer"] for a in artikelen] == ["F.1001", "P.2002", "S.3003", "M4004"]
    assert artikelen[0]["omschrijving"] == "As lang"
    assert artikelen[1]["voorraad"] == 1000
    assert artikelen[0]["kostprijs"] == 2.5
    assert artikelen[2]["voorraad"] == -4


def test_rapport_zonder_kostprijs_geeft_duidelijke_fout():
    with pytest.raises(ValueError, match="Kostprijs"):
        lees_voorraadrapport("Artikel nummer  Voorraad\nF.1  3\n")


def test_geen_rapport_geeft_fout():
    with pytest.raises(ValueError, match="voorraadrapport"):
        lees_voorraadrapport("iets anders\n")


def test_lees_tekst_utf16_en_windows():
    assert lees_tekst("€ 1".encode("utf-16")) == "€ 1"
    assert lees_tekst("€ 1".encode("cp1252")) == "€ 1"


def test_bedragen():
    assert bedrag_naar_getal("€ 1.234,50") == 1234.5
    assert bedrag_naar_getal("-3") == -3
    assert bedrag_naar_getal("") == 0


@pytest.mark.parametrize(
    "nummer, groep",
    [("F.1001", "F"), ("p.2002", "P"), ("SP.12", "SP"), ("M4004", "M"), ("1234", "Overig"), ("", "Overig")],
)
def test_artikelgroep(nummer, groep):
    assert artikelgroep(nummer) == groep


def test_waarde_negatieve_voorraad():
    artikelen = lees_voorraadrapport(RAPPORT)
    zonder = {a["artikelnummer"]: a["waarde"] for a in met_waarde(artikelen)}
    assert zonder == {"F.1001": 25, "P.2002": pytest.approx(100), "S.3003": 0, "M4004": 0}
    met = {a["artikelnummer"]: a["waarde"] for a in met_waarde(artikelen, negatief_meetellen=True)}
    assert met["S.3003"] == -4


def test_filters():
    alle = met_waarde(lees_voorraadrapport(RAPPORT))
    assert [a["artikelnummer"] for a in filter_artikelen(alle, ["F", "P"])] == ["F.1001", "P.2002"]
    assert [a["artikelnummer"] for a in filter_artikelen(alle, [], "plaat")] == ["P.2002"]
    assert len(filter_artikelen(alle)) == 4


def test_samenvatting_en_controles():
    alle = met_waarde(lees_voorraadrapport(RAPPORT))
    per_groep = samenvatting_per_groep(alle)
    assert per_groep[0]["groep"] == "P"
    assert per_groep[0]["aandeel"] == pytest.approx(80)
    assert sum(r["aantal"] for r in per_groep) == 4
    assert controles(alle) == {"zonder_kostprijs": 1, "negatief": 1}
