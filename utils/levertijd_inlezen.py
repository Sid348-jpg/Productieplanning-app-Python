"""
Te produceren orders uit Bemet inlezen voor de pagina Levertijd berekenen.

Er is nog geen voorbeeldbestand uit Bemet. Daarom staat hier nog geen inleescode:
kolomnamen en betekenis worden niet geraden. Zodra het bestand er is, geeft lees_orders
een lijst terug met per order: order, artikel, omschrijving, aantal, gewenst (datum of None),
materiaal_op_voorraad (True, False of None = onbekend) en stappen (machine of uitbesteding,
op volgorde).
"""


class FormaatOnbekend(Exception):
    """Het bestand kan (nog) niet gelezen worden; de tekst is bedoeld voor de gebruiker."""


ONBEKEND_TEKST = (
    "Dit bestand kan de app nog niet lezen. Er is eerst een voorbeeldbestand met te produceren "
    "orders uit Bemet nodig, zodat de kolommen goed worden ingelezen. Er is niets berekend."
)


def lees_orders(bestand):
    """Orders uit het Bemet-bestand; gooit FormaatOnbekend zolang het formaat niet bekend is."""
    raise FormaatOnbekend(ONBEKEND_TEKST)
