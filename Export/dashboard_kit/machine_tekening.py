"""
Kleine zijaanzicht-tekeningen van de machines (SVG) voor Wekelijks onderhoud.

Elke tekening heeft een signaallamp (zoals op de werkvloer) in de kleur van de
status: groen, oranje, rood of grijs (nog niet gecontroleerd).
"""

import base64

INKT = "#212121"
METAAL = "#c9ced4"
METAAL_DONKER = "#9aa2ab"
GLAS = "#dfe9f1"

_TEKENINGEN = {
    "draaien": f"""
   <rect x="4" y="22" width="112" height="44" rx="4" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <rect x="30" y="28" width="52" height="28" rx="2" fill="{GLAS}" stroke="{INKT}" stroke-width="1.5"/>
   <circle cx="44" cy="42" r="8" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.5"/>
   <rect x="52" y="40" width="20" height="4" fill="{INKT}"/>
   <rect x="88" y="28" width="22" height="30" rx="2" fill="{INKT}" opacity=".85"/>
   <rect x="91" y="31" width="16" height="10" fill="{GLAS}"/>
   <rect x="10" y="28" width="14" height="28" rx="2" fill="{METAAL_DONKER}"/>""",
    "langdraaien": f"""
   <rect x="2" y="40" width="40" height="10" rx="3" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.5"/>
   <rect x="6" y="50" width="4" height="16" fill="{INKT}"/><rect x="34" y="50" width="4" height="16" fill="{INKT}"/>
   <rect x="42" y="22" width="74" height="44" rx="4" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <rect x="50" y="28" width="40" height="26" rx="2" fill="{GLAS}" stroke="{INKT}" stroke-width="1.5"/>
   <rect x="56" y="39" width="22" height="4" fill="{INKT}"/>
   <rect x="96" y="28" width="16" height="22" rx="2" fill="{INKT}" opacity=".85"/>""",
    "frezen": f"""
   <rect x="18" y="14" width="84" height="52" rx="4" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <rect x="26" y="22" width="48" height="36" rx="2" fill="{GLAS}" stroke="{INKT}" stroke-width="1.5"/>
   <rect x="44" y="22" width="12" height="14" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.2"/>
   <path d="M48 36h4l-1 8h-2z" fill="{INKT}"/>
   <rect x="32" y="48" width="36" height="6" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.2"/>
   <rect x="80" y="22" width="16" height="22" rx="2" fill="{INKT}" opacity=".85"/>""",
    "vertanden": f"""
   <rect x="10" y="18" width="100" height="48" rx="4" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <rect x="18" y="24" width="56" height="34" rx="2" fill="{GLAS}" stroke="{INKT}" stroke-width="1.5"/>
   <circle cx="46" cy="41" r="11" fill="none" stroke="{INKT}" stroke-width="5" stroke-dasharray="3 2.8"/>
   <circle cx="46" cy="41" r="7" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.2"/>
   <rect x="82" y="24" width="20" height="24" rx="2" fill="{INKT}" opacity=".85"/>""",
    "zagen": f"""
   <rect x="8" y="44" width="104" height="22" rx="3" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <rect x="2" y="40" width="58" height="5" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1"/>
   <path d="M64 44V24a6 6 0 0 1 6-6h28a6 6 0 0 1 6 6v20" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <circle cx="84" cy="37" r="13" fill="{GLAS}" stroke="{INKT}" stroke-width="2" stroke-dasharray="2.5 1.5"/>
   <circle cx="84" cy="37" r="3" fill="{INKT}"/>""",
    "wassen": f"""
   <rect x="16" y="20" width="88" height="46" rx="4" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <rect x="16" y="20" width="88" height="10" rx="4" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="2"/>
   <circle cx="26" cy="25" r="2.2" fill="{INKT}"/><circle cx="34" cy="25" r="2.2" fill="{INKT}"/>
   <rect x="72" y="22.5" width="26" height="5" rx="1.5" fill="{GLAS}" stroke="{INKT}" stroke-width="1"/>
   <rect x="28" y="33" width="64" height="4" rx="2" fill="{INKT}"/>
   <rect x="24" y="40" width="72" height="21" rx="2" fill="{GLAS}" stroke="{INKT}" stroke-width="1.5"/>
   <circle cx="36" cy="51" r="6" fill="#fff" stroke="{INKT}" stroke-width="1.3"/>
   <circle cx="50" cy="51" r="6" fill="#fff" stroke="{INKT}" stroke-width="1.3"/>
   <circle cx="64" cy="51" r="6" fill="#fff" stroke="{INKT}" stroke-width="1.3"/>
   <path d="M30 59h40" stroke="{INKT}" stroke-width="1.3"/>
   <path d="M80 44q2.5 3 0 5.5-2.5-2.5 0-5.5zM88 50q2.5 3 0 5.5-2.5-2.5 0-5.5z" fill="#3b82c4"/>""",
    "brootsen": f"""
   <rect x="30" y="14" width="34" height="52" rx="3" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <rect x="64" y="34" width="44" height="32" rx="3" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <rect x="43" y="18" width="8" height="26" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.2"/>
   <path d="M43 24h8M43 29h8M43 34h8M43 39h8" stroke="{INKT}" stroke-width="1"/>
   <rect x="36" y="46" width="22" height="8" fill="{GLAS}" stroke="{INKT}" stroke-width="1.4"/>
   <rect x="76" y="40" width="22" height="16" rx="2" fill="{INKT}" opacity=".85"/>""",
    "afpersen": f"""
   <path d="M30 66V20a4 4 0 0 1 4-4h52a4 4 0 0 1 4 4v46H74V32H46v34z" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <rect x="54" y="32" width="12" height="12" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.4"/>
   <path d="M60 46v6M56 49l4 4 4-4" fill="none" stroke="{INKT}" stroke-width="1.8"/>
   <rect x="50" y="56" width="20" height="6" fill="{GLAS}" stroke="{INKT}" stroke-width="1.4"/>
   <rect x="94" y="40" width="18" height="26" rx="2" fill="{INKT}" opacity=".85"/>""",
    "boren": f"""
   <rect x="20" y="58" width="80" height="8" rx="2" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <rect x="78" y="20" width="12" height="38" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <rect x="34" y="16" width="60" height="16" rx="4" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <rect x="44" y="32" width="10" height="6" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.2"/>
   <path d="M47 38h4l-1 12h-2z" fill="{INKT}"/>
   <rect x="34" y="52" width="32" height="6" fill="{GLAS}" stroke="{INKT}" stroke-width="1.2"/>""",
}

# Plek van de signaallamp (x) per type, op de machinekast
_LAMP_X = {
    "draaien": 100, "langdraaien": 104, "frezen": 90, "vertanden": 94, "zagen": 98,
    "wassen": 92, "brootsen": 56, "afpersen": 84, "boren": 84,
}
# Bovenkant van de machinekast (y) per type, daar staat de lamp op
_BOVENKANT = {
    "frezen": 14, "vertanden": 18, "zagen": 18, "wassen": 20, "brootsen": 14,
    "afpersen": 16, "boren": 16,
}


def tekening(machine_type, kleur):
    """SVG-tekst van een machine met een signaallamp in de gegeven kleur."""
    vorm = _TEKENINGEN.get(machine_type, _TEKENINGEN["draaien"])
    lamp_x = _LAMP_X.get(machine_type, 100)
    bovenkant = _BOVENKANT.get(machine_type, 22)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -6 120 86" width="100%" role="img" aria-hidden="true" '
        'style="display:block; max-height:96px">'
        f'<rect x="0" y="66" width="120" height="5" rx="2" fill="#e2e2e4"/>'
        f'<rect x="20" y="71" width="10" height="7" fill="{INKT}"/>'
        f'<rect x="90" y="71" width="10" height="7" fill="{INKT}"/>'
        f"{vorm}"
        f'<rect x="{lamp_x - 1}" y="{bovenkant - 5}" width="2" height="5" fill="{INKT}"/>'
        f'<rect x="{lamp_x - 7}" y="{bovenkant - 19}" width="14" height="15" rx="3" '
        f'fill="{kleur}" stroke="{INKT}" stroke-width="1.4"/>'
        f'<rect x="{lamp_x - 4}" y="{bovenkant - 16}" width="3" height="8" rx="1.5" fill="#ffffff" opacity=".45"/>'
        "</svg>"
    )


def tekening_img(machine_type, kleur):
    """De tekening als <img> (data-URI). st.html laat losse SVG-code niet door."""
    svg = tekening(machine_type, kleur).replace('width="100%" ', 'width="120" height="86" ', 1)
    data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return (
        f'<img src="data:image/svg+xml;base64,{data}" alt="" '
        'style="display:block; width:100%; max-height:96px; object-fit:contain">'
    )


def registreer(naam, svg_vorm, lamp_x, bovenkant):
    """Eigen tekening toevoegen (bijv. voor een assemblagestation).
    svg_vorm: SVG-onderdelen in een vak van 120 x 66 (grond op y=66);
    lamp_x en bovenkant: waar de signaallamp op de tekening staat."""
    _TEKENINGEN[naam] = svg_vorm
    _LAMP_X[naam] = lamp_x
    _BOVENKANT[naam] = bovenkant


# Tekeningen voor een assemblage-app (werkbank, testbank, verpakken)
registreer("werkbank", f"""
   <rect x="10" y="40" width="100" height="8" rx="2" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <rect x="16" y="48" width="6" height="18" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.5"/>
   <rect x="98" y="48" width="6" height="18" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.5"/>
   <rect x="26" y="52" width="68" height="10" rx="2" fill="{GLAS}" stroke="{INKT}" stroke-width="1.4"/>
   <rect x="22" y="24" width="30" height="16" rx="2" fill="#d9a45b" stroke="{INKT}" stroke-width="1.5"/>
   <circle cx="74" cy="32" r="8" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.5"/>
   <path d="M74 24v-8h10" fill="none" stroke="{INKT}" stroke-width="3" stroke-linecap="round"/>""", 100, 40)
registreer("testbank", f"""
   <rect x="12" y="30" width="96" height="36" rx="4" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <rect x="20" y="36" width="44" height="24" rx="2" fill="{GLAS}" stroke="{INKT}" stroke-width="1.5"/>
   <path d="M24 52l8-8 6 6 10-12 8 8" fill="none" stroke="#2e9e4f" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
   <circle cx="80" cy="42" r="5" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.4"/>
   <circle cx="96" cy="42" r="5" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.4"/>
   <rect x="74" y="52" width="28" height="6" rx="1.5" fill="{INKT}" opacity=".85"/>""", 98, 30)
registreer("verpakken", f"""
   <rect x="14" y="48" width="92" height="18" rx="2" fill="{METAAL}" stroke="{INKT}" stroke-width="2"/>
   <circle cx="26" cy="57" r="4" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.2"/>
   <circle cx="46" cy="57" r="4" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.2"/>
   <circle cx="66" cy="57" r="4" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.2"/>
   <circle cx="86" cy="57" r="4" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.2"/>
   <rect x="28" y="26" width="34" height="22" fill="#d9a45b" stroke="{INKT}" stroke-width="1.8"/>
   <path d="M28 34h34M45 26v8" stroke="{INKT}" stroke-width="1.4"/>
   <rect x="70" y="34" width="24" height="14" fill="#c8924a" stroke="{INKT}" stroke-width="1.8"/>""", 100, 48)
