"""
Tekeningen (SVG) voor de grote knoppen op het Dashboard (paginas/startscherm.py),
in dezelfde stijl als de machinetekeningen van Wekelijks onderhoud.
"""

import base64

from components.machine_tekening import GLAS, INKT, METAAL, METAAL_DONKER, tekening

ROOD = "#D0323A"
GROEN = "#2e9e4f"
ORANJE = "#f08c00"

_ICONEN = {
    # Groene startknop met een machine erachter
    "starten": f"""
   <rect x="6" y="26" width="70" height="40" rx="4" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <rect x="14" y="32" width="38" height="24" rx="2" fill="{GLAS}" stroke="{INKT}" stroke-width="1.5"/>
   <circle cx="84" cy="40" r="28" fill="{GROEN}" stroke="{INKT}" stroke-width="2"/>
   <path d="M76 26v28l22-14z" fill="#fff"/>""",
    # Rode stopknop met een machine erachter
    "stoppen": f"""
   <rect x="6" y="26" width="70" height="40" rx="4" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <rect x="14" y="32" width="38" height="24" rx="2" fill="{GLAS}" stroke="{INKT}" stroke-width="1.5"/>
   <circle cx="84" cy="40" r="28" fill="{ROOD}" stroke="{INKT}" stroke-width="2"/>
   <rect x="73" y="29" width="22" height="22" rx="2" fill="#fff"/>""",
    # Vingerfrees en wisselplaat (zeshoekige plaat met gat) voor Gereedschap boeken
    "gereedschap": f"""
   <rect x="22" y="2" width="22" height="34" rx="3" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="2"/>
   <path d="M20 36h26v26q0 6-13 6t-13-6z" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <path d="M24 40l18 10M24 50l18 10" stroke="{INKT}" stroke-width="2" fill="none"/>
   <path d="M84 6l24 14v28l-24 14-24-14V20z" fill="{METAAL}" stroke="{INKT}" stroke-width="2.4"
     stroke-linejoin="round"/>
   <circle cx="84" cy="34" r="8" fill="{GLAS}" stroke="{INKT}" stroke-width="2"/>
   <path d="M84 6l24 14M60 20L84 6" stroke="{ORANJE}" stroke-width="3.5" stroke-linecap="round"/>""",
    # Stellingkast met dozen
    "voorraad": f"""
   <rect x="14" y="4" width="4" height="62" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.2"/>
   <rect x="102" y="4" width="4" height="62" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.2"/>
   <rect x="14" y="30" width="92" height="4" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.2"/>
   <rect x="14" y="62" width="92" height="4" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.2"/>
   <rect x="24" y="12" width="24" height="18" fill="#d9a45b" stroke="{INKT}" stroke-width="1.5"/>
   <rect x="52" y="16" width="20" height="14" fill="#c8924a" stroke="{INKT}" stroke-width="1.5"/>
   <rect x="24" y="42" width="20" height="20" fill="#c8924a" stroke="{INKT}" stroke-width="1.5"/>
   <rect x="48" y="44" width="26" height="18" fill="#d9a45b" stroke="{INKT}" stroke-width="1.5"/>
   <rect x="78" y="48" width="18" height="14" fill="#d9a45b" stroke="{INKT}" stroke-width="1.5"/>
   <path d="M36 12v6M62 16v5M34 42v6M61 44v5" stroke="{INKT}" stroke-width="1.2"/>""",
    # Afvinklijst met een moersleutel
    "onderhoud": f"""
   <rect x="24" y="6" width="50" height="62" rx="4" fill="#fff" stroke="{INKT}" stroke-width="2"/>
   <rect x="38" y="2" width="22" height="9" rx="2" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.5"/>
   <path d="M31 24l4 4 7-8M31 40l4 4 7-8M31 56l4 4 7-8" fill="none" stroke="{GROEN}" stroke-width="3"
     stroke-linecap="round" stroke-linejoin="round"/>
   <path d="M47 25h20M47 41h20M47 57h14" stroke="{INKT}" stroke-width="2"/>
   <path d="M70 62l24-24" stroke="{INKT}" stroke-width="9" stroke-linecap="round"/>
   <path d="M70 62l24-24" stroke="{METAAL}" stroke-width="5" stroke-linecap="round"/>
   <circle cx="98" cy="34" r="10" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <path d="M98 26v9h8" fill="{GLAS}" stroke="{INKT}" stroke-width="1.5"/>""",
    # Waarschuwingsdriehoek met bliksem voor een machine
    "storing": f"""
   <rect x="6" y="30" width="62" height="36" rx="4" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <rect x="13" y="36" width="34" height="22" rx="2" fill="{GLAS}" stroke="{INKT}" stroke-width="1.5"/>
   <path d="M82 6l34 58H48z" fill="{ORANJE}" stroke="{INKT}" stroke-width="2.4" stroke-linejoin="round"/>
   <path d="M86 22l-10 20h9l-5 16 14-22h-9l5-14z" fill="#fff" stroke="{INKT}" stroke-width="1.2"
     stroke-linejoin="round"/>""",
}


def _img(svg, hoogte):
    data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return (
        f'<img src="data:image/svg+xml;base64,{data}" alt="" '
        f'style="display:block; width:100%; height:{hoogte}px; object-fit:contain">'
    )


def icoon_img(naam, hoogte=110):
    """Tekening van een grote knop (starten, stoppen, voorraad, onderhoud, storing) als <img>."""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -6 120 80" width="120" height="80">'
        f"{_ICONEN[naam]}</svg>"
    )
    return _img(svg, hoogte)


def machine_img(soort, lamp_kleur, hoogte=90):
    """Machinetekening (zoals bij Wekelijks onderhoud) met de lamp in de gegeven kleur."""
    svg = tekening(soort, lamp_kleur).replace('width="100%" ', 'width="120" height="86" ', 1)
    return _img(svg, hoogte)
