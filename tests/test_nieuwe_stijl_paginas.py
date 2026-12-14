"""Tegels en tellers van de pagina's in de nieuwe stijl (voorbeelddata, verzonnen)."""

from utils import kaart_stijl as ks
from utils.afkeur_kaarten import artikel_label, kleur_voor, order_tegel, per_artikel, procent, tellers_html
from utils.voorraad_kaarten import artikel_tegel, status_tekst


def test_voorraad_tegel_toont_getallen_en_status():
    rij = {"artikelnummer": "VB.001", "omschrijving": "Voorbeeld as", "status": "🟢 In productie",
           "voorraad": 12, "reserveringen": 20, "beschikbaar": -8, "minimum": 5, "kostprijs": 1.25}
    tegel = artikel_tegel(rij)
    assert "VB.001" in tegel and "Voorbeeld as" in tegel
    assert "In productie" in tegel and "🟢" not in tegel
    assert "ks-chip rood'>Beschikbaar <b>-8</b>" in tegel  # tekort = rood blokje
    assert "€ 1,2500" in tegel and "Min. 5" in tegel


def test_voorraad_tegel_zonder_status_minimum_en_prijs():
    tegel = artikel_tegel({"artikelnummer": "VB.002", "omschrijving": "", "status": "",
                           "voorraad": 3, "reserveringen": 0, "beschikbaar": 3,
                           "minimum": 0, "kostprijs": 0})
    assert "ks-pil'" not in tegel and "Min." not in tegel and "Kostprijs" not in tegel
    assert status_tekst("✅ Order Gereed") == "Order Gereed"


def test_voorraad_tegel_status_met_aantal():
    tegel = artikel_tegel({"artikelnummer": "VB.004", "status": "🟠 Gestopt 120/500",
                           "voorraad": 1, "reserveringen": 0, "beschikbaar": 1})
    assert "Gestopt 120/500" in tegel and "#9a4d00" in tegel


def test_afkeur_kleuren_en_procent():
    assert procent(5, 95) == 5.0 and procent(0, 0) == 0.0
    assert kleur_voor(4.9) == ks.GROEN
    assert kleur_voor(5) == ks.ORANJE
    assert kleur_voor(10) == ks.ROOD


def test_afkeur_tegel_tellers_en_artikel():
    order = {"productieordernr": "100/001", "artikelnummer": "VB_003", "goed": 90, "afkeur": 10,
             "kosten": 12.5, "operators": ["Piet"], "machines": ["DR0011"], "sorteer": "100/001",
             "oorzaken": {"Maatvoering": 10}, "meetrapporten": [{"pad": "x"}]}
    tegel = order_tegel(order)
    assert "10,0% afkeur" in tegel and "Maatvoering: 10" in tegel
    assert "order 100/001" in tegel and "DR0011" in tegel
    assert "gereed" not in tegel and "1 meetrapport(en)" in tegel
    tellers = tellers_html(1, "orders", 90, 10, 12.5)
    assert "1 orders" in tellers and "10 onderdelen" in tellers and "€ 12,50" in tellers
    label = artikel_label("VB_003", [order], "orders")
    assert "VB\\_003" in label and "1 orders" in label and "€ 12,50" in label


def test_afkeur_per_artikel_hoogste_kosten_eerst_nieuwste_order_eerst():
    def o(nr, artikel, kosten):
        return {"productieordernr": nr, "sorteer": nr, "artikelnummer": artikel,
                "kosten": kosten, "afkeur": 1}
    groepen = per_artikel([o("1", "A", 1.0), o("2", "B", 5.0), o("3", "A", 1.0)])
    assert [a for a, _ in groepen] == ["B", "A"]
    assert [x["productieordernr"] for x in groepen[1][1]] == ["3", "1"]
