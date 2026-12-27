# Het menu van de app: hoofdkopjes, paginanamen en de korte uitleg bovenaan elke pagina.
# Eén plek voor alle namen, zodat het menu (app.py) en de kop van de pagina altijd gelijk zijn.
import html

import streamlit as st

ROOD = "#D0323A"

# Per pagina: bestand, kopje in het menu, titel en een korte uitleg (één zin).
PAGINAS = {
    "paginas/stellingen.py": (
        "Overzicht", "Dashboard",
        "Plattegrond van de verspaning: tik op een machine voor orders, storing of onderhoud; "
        "tik op een stelling, bak of pallet om te vullen of leeg te halen.",
    ),
    "paginas/tv.py": (
        "Overzicht", "TV-weergave",
        "Plattegrond om mee te kijken: tik voor details. Ververst elke 5 minuten.",
    ),
    "paginas/dashboard.py": (
        "Overzicht", "Kengetallen",
        "De belangrijkste cijfers uit productie, kwaliteit en onderhoud in één oogopslag.",
    ),
    "paginas/planning.py": (
        "Verspaning", "Productieplanning",
        "Planning van de bewerkingen per machine op basis van de beschikbare capaciteit.",
    ),
    "paginas/levertijd.py": (
        "Verspaning", "Levertijd berekenen",
        "Upload de te produceren orders uit Bemet; de app stelt per order een haalbare leverdatum voor.",
    ),
    "paginas/orders.py": (
        "Verspaning", "Productieorders",
        "Alle openstaande productieorders met voortgang en status in de planning.",
    ),
    "paginas/benutting.py": (
        "Verspaning", "Machinebenutting",
        "Geproduceerde uren ten opzichte van de capaciteit per machine.",
    ),
    "paginas/gereedschap.py": (
        "Verspaning", "Gereedschap test",
        "Tests van snijgereedschap vergeleken met het huidige gereedschap (benchmark).",
    ),
    "paginas/gereedschap_kosten.py": (
        "Verspaning", "Gereedschapskosten",
        "Wat het gereedschap per order kost, berekend uit de benchmark per artikel.",
    ),
    "paginas/afkeur.py": (
        "Kwaliteit", "Non-conformiteiten",
        "Registratie en analyse van afgekeurde onderdelen en de oorzaken.",
    ),
    "paginas/pce.py": (
        "Kwaliteit", "Procesefficiëntie (PCE)",
        "Verhouding tussen bewerkingstijd en doorlooptijd per productieorder.",
    ),
    "paginas/assemblage.py": (
        "Assemblage", "Assemblageplanning",
        "Planning GW en THG per dag, weekoverzicht en gereed gemelde GW's.",
    ),
    "paginas/storingen.py": (
        "Onderhoud", "Storingen & onderhoud",
        "Storingen (ongeplande stilstand) en onderhoud (geplande stilstand) per machine.",
    ),
    "paginas/onderhoud.py": (
        "Onderhoud", "Wekelijks onderhoud",
        "Wekelijkse afvinklijst per machine, met status groen, oranje of rood.",
    ),
    "paginas/voorraad.py": (
        "Logistiek", "Voorraadbeheer",
        "Voorraad per artikel, met alle informatie over het artikel in één klik.",
    ),
    "paginas/klanten.py": (
        "Verkoop", "Klanten",
        "Klanten uitnodigen voor de klantenapp en gewijzigde leverdatums goedkeuren.",
    ),
    "paginas/finance_uurtarief.py": (
        "Finance", "Machine-uurtarieven",
        "Berekening van het machine-uurtarief en de integrale kostprijs per uur.",
    ),
    "paginas/finance_voorraadwaarde.py": (
        "Finance", "Voorraadwaardering",
        "Waarde van de voorraad (voorraad × kostprijs), totaal en per artikelgroep.",
    ),
    "paginas/finance_stilstandkosten.py": (
        "Finance", "Stilstandkosten",
        "Kosten van storingen en onderhoud per maand, per machine en per melding.",
    ),
    "paginas/tijden.py": (
        "Verspaning", "Tijdsanalyse",
        "Werkelijke insteltijd en cyclustijd vergeleken met de geplande tijden uit Bemet.",
    ),
    "paginas/beheer.py": (
        "Beheer", "Gegevensbeheer",
        "Importeren van Bemet-bestanden en beheer van instellingen en controles.",
    ),
    "paginas/gebruikers.py": (
        "Beheer", "Gebruikers",
        "Accounts aanmaken en bepalen welke pagina's en rechten iemand heeft.",
    ),
}

# Volgorde van de kopjes en pagina's in het menu
PRODUCTIE_MENU = {
    "Overzicht": ["paginas/stellingen.py", "paginas/tv.py", "paginas/dashboard.py"],
    "Verspaning": [
        "paginas/planning.py",
        "paginas/levertijd.py",
        "paginas/orders.py",
        "paginas/benutting.py",
        "paginas/gereedschap.py",
    ],
    "Assemblage": ["paginas/assemblage.py"],
    "Kwaliteit": ["paginas/afkeur.py", "paginas/pce.py"],
    "Onderhoud": ["paginas/storingen.py", "paginas/onderhoud.py"],
    "Logistiek": ["paginas/voorraad.py"],
}
# Alleen voor de beheerder en wie het vinkje "Mag klanten uitnodigen" heeft
VERKOOP_MENU = {"Verkoop": ["paginas/klanten.py"]}
FINANCE_MENU = {
    "Finance": [
        "paginas/finance_uurtarief.py",
        "paginas/finance_voorraadwaarde.py",
        "paginas/finance_stilstandkosten.py",
    ],
}
BEHEER_MENU = {"Beheer": ["paginas/beheer.py", "paginas/gebruikers.py"]}
# Alleen voor de beheerder, maar onder een ander kopje dan Beheer
ALLEEN_BEHEERDER = {"Verspaning": ["paginas/tijden.py"]}


def toewijsbare_paginas():
    """Pagina's die de beheerder aan een gebruiker kan toewijzen (alles behalve Beheer,
    Verkoop (eigen vinkje) en de pagina's die alleen voor de beheerder zijn)."""
    alleen = {b for bestanden in ALLEEN_BEHEERDER.values() for b in bestanden}
    return [b for b, (kopje, _t, _u) in PAGINAS.items() if kopje not in ("Beheer", "Verkoop") and b not in alleen]


def menu_indeling(is_beheerder, heeft_finance_toegang, heeft_kosten_toegang=False, toegewezen=None,
                   mag_klanten=False):
    """
    Kopje -> lijst met bestanden, alleen de pagina's die deze gebruiker mag zien.
    toegewezen: de pagina's die de beheerder aan deze gebruiker gaf (None = geen beperking,
    alleen voor de beheerder). Een pagina in het menu moet toegewezen zijn én mogen.
    mag_klanten: het vinkje is genoeg, de pagina Klanten hoeft niet toegewezen te worden.
    """
    indeling = dict(PRODUCTIE_MENU)
    if heeft_kosten_toegang:  # gereedschapskosten: alleen de afgesproken adressen
        indeling["Verspaning"] = indeling["Verspaning"] + ["paginas/gereedschap_kosten.py"]
    if mag_klanten or is_beheerder:
        indeling.update(VERKOOP_MENU)
    if heeft_finance_toegang:
        indeling.update(FINANCE_MENU)
    if is_beheerder:
        for kopje, bestanden in ALLEEN_BEHEERDER.items():
            indeling[kopje] = indeling[kopje] + bestanden
        indeling.update(BEHEER_MENU)
    if toegewezen is not None:
        toegewezen = set(toegewezen) | set(VERKOOP_MENU["Verkoop"])
        indeling = {
            kopje: [b for b in bestanden if b in toegewezen] for kopje, bestanden in indeling.items()
        }
        indeling = {kopje: bestanden for kopje, bestanden in indeling.items() if bestanden}
    return indeling


def titel_van(bestand):
    return PAGINAS[bestand][1]


def pagina_kop(bestand):
    """Kop bovenaan een pagina: kopje › titel, de titel zelf en een korte uitleg."""
    kopje, titel, uitleg = PAGINAS[bestand]
    st.html(
        "<div style='font-size:12px; letter-spacing:.06em; text-transform:uppercase; "
        "color:#8a8d93; margin-bottom:-12px'>"
        f"<b style='color:{ROOD}'>{html.escape(kopje)}</b>"
        f" &nbsp;›&nbsp; {html.escape(titel)}</div>"
    )
    st.title(titel)
    st.caption(uitleg)
