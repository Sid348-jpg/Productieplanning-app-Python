"""
Te produceren orders uit Bemet (OI_INPRO_TEPRO.txt) inlezen voor de pagina Levertijd berekenen.

Elke regel is een voorstel van Bemet: door reserveringen komt het artikel onder zijn minimum en
moet het op 'Datum nodig' klaar zijn. Er is dus nog geen productienummer; de kolom ID is de sleutel.
Machines, uren en uitbesteding staan niet in dit bestand: 'stappen' blijft leeg.
"""
import datetime as dt

from utils.importeren import bedrag_naar_getal, datum_naar_iso, knip_op_kopregel, lees_tekst

# Artikelen die niet door de verspaning gaan, aan het begin van het artikelnummer te zien:
# S. = sets en samengestelde delen, F.PM = potentiometers (assemblage), F.MP = stansen
NIET_VERSPANING = ("S.", "F.PM.", "F.MP.")

BESTANDSNAAM = "OI_INPRO_TEPRO"
KOLOMMEN = ["Artikelnummer", "ProductieNummer", "Omschrijving", "Bestelhoeveelheid", "Gereed", "Datum nodig", "ID"]


def is_verspaning(artikel):
    return not str(artikel or "").strip().upper().startswith(NIET_VERSPANING)


class FormaatOnbekend(Exception):
    """Het bestand kan niet gelezen worden; de tekst is bedoeld voor de gebruiker."""


def lees_orders(bestand):
    """
    Geüpload bestand -> lijst met per regel: order (ID), artikel, omschrijving, aantal, gewenst
    (Datum nodig of None), bemet_werkdagen (OI_THROUGHPUT, doorlooptijd volgens Bemet; alleen om te
    vergelijken, of None), verspaning (gaat het artikel door de verspaning?), materiaal_op_voorraad (None = onbekend) en stappen (leeg).
    """
    try:
        rijen, kolommen = knip_op_kopregel(lees_tekst(bestand.getvalue()), "Artikelnummer", BESTANDSNAAM)
    except (ValueError, UnicodeError):
        rijen, kolommen = [], []
    ontbreekt = [k for k in KOLOMMEN if k not in kolommen]
    if ontbreekt:
        raise FormaatOnbekend(
            f"Dit is geen export met te produceren orders ({BESTANDSNAAM}.txt) uit Bemet. "
            f"Niet gevonden: {', '.join(ontbreekt)}. Er is niets berekend.")
    if any(rij["ProductieNummer"] for rij in rijen):
        raise FormaatOnbekend(
            "In dit bestand staan orders die al een productienummer hebben; die zitten al in de planning. "
            f"Gebruik de export met te produceren orders ({BESTANDSNAAM}.txt). Er is niets berekend.")

    orders = []
    for rij in rijen:
        if not rij["Artikelnummer"]:
            continue
        gewenst = datum_naar_iso(rij["Datum nodig"])
        orders.append({
            "order": rij["ID"],
            "artikel": rij["Artikelnummer"],
            "omschrijving": rij["Omschrijving"],
            "aantal": int(max(bedrag_naar_getal(rij["Bestelhoeveelheid"]) - bedrag_naar_getal(rij["Gereed"]), 0)),
            "bemet_werkdagen": int(bemet) if (bemet := rij.get("OI_THROUGHPUT", "")).isdigit() else None,
            "verspaning": is_verspaning(rij["Artikelnummer"]),
            "gewenst": dt.date.fromisoformat(gewenst) if gewenst else None,
            "materiaal_op_voorraad": None,
            "stappen": [],
        })
    if not orders:
        raise FormaatOnbekend("Er staan geen orders in dit bestand. Er is niets berekend.")
    return orders
