"""
Wekelijks onderhoud: welke machines en welke controlepunten.

Per machine: groep, bewerkingsplaats (code uit Bemet), machine en type.
De bewerkingsplaats DR0042 en DR0043 bestaan uit twee machines; die
staan hier elk apart, net als bij Storingen & onderhoud (data/machines.py).

Hier kun je de lijst met machines en controlepunten aanpassen.
"""

# (groep, bewerkingsplaats, machine, type)
ONDERHOUD_MACHINES = [
    ("Draaien", "DR003", "Sprint 50", "draaien"),
    ("Draaien", "DR004", "Sprint 65-1", "draaien"),
    ("Draaien", "DR0042", "Sprint 65-2", "draaien"),
    ("Draaien", "DR0042", "Sprint 65-3", "draaien"),
    ("Draaien", "DR005", "CTX400", "draaien"),
    ("Draaien", "DR0043", "Star SR38-1", "langdraaien"),
    ("Draaien", "DR0043", "Star SR38-2", "langdraaien"),
    ("Eisele - Emag", "DR001", "Emag VL100", "draaien"),
    ("Eisele - Emag", "ZG003", "Eisele", "zagen"),
    ("Frezen", "FR006", "H50-1", "frezen"),
    ("Frezen", "FR007", "H50-2", "frezen"),
    ("Frezen", "FR008", "H50-3", "frezen"),
    ("Frezen", "FR003", "HEC500D 1", "frezen"),
    ("Frezen", "FR004", "HEC500D 2", "frezen"),
    ("Frezen", "FR005", "Vikking", "frezen"),
    ("Vertanden - Kasto - Boren", "VT002", "P200", "vertanden"),
    ("Vertanden - Kasto - Boren", "VT003", "P60", "vertanden"),
    ("Vertanden - Kasto - Boren", "VT004", "P90", "vertanden"),
    ("Vertanden - Kasto - Boren", "ZG002", "Kasto", "zagen"),
]

GROEPEN = list(dict.fromkeys(groep for groep, *_ in ONDERHOUD_MACHINES))

# Controlepunten: (sleutel, titel, uitleg). De sleutel wordt opgeslagen; niet wijzigen.
ALGEMENE_PUNTEN = [
    ("koelvloeistof", "Koelvloeistof", "Niveau bijvullen en concentratie meten (refractometer)"),
    ("smering", "Smering", "Centrale smering / spindelolie op niveau"),
    ("hydrauliek", "Hydrauliek", "Olieniveau en druk in orde"),
    ("perslucht", "Perslucht", "Druk in orde, waterafscheider afgetapt"),
    ("spanen", "Spanen", "Spanentransporteur en spanenbak geleegd"),
    ("veiligheid", "Veiligheid", "Noodstop en deurschakelaar getest, ruit heel"),
    ("lekkages", "Lekkages", "Rond de machine gecontroleerd op olie-, koelmiddel- en persluchtlekkage"),
    ("schoonmaak", "Schoonmaak", "Werkruimte, geleidingen en bedieningspaneel schoon"),
    ("ladekast", "Ladekast", "Ladekast opgeruimd"),
    ("handgereedschap", "Handgereedschap", "Alles nog aanwezig en in orde"),
]

EXTRA_PUNTEN = {
    "draaien": [
        ("klauwplaat", "Klauwplaat / spantang", "Schoon, bekken en spanning gecontroleerd"),
        ("revolver", "Revolver", "Gereedschaphouders vast en schoon"),
    ],
    "langdraaien": [
        ("staaflader", "Staaflader", "Werking en uitlijning gecontroleerd, olie bijgevuld"),
        ("geleidebus", "Geleidebus", "Speling en slijtage gecontroleerd"),
        ("spantang", "Spantang", "Schoon en spanning gecontroleerd"),
    ],
    "frezen": [
        ("magazijn", "Gereedschapsmagazijn", "Wisselaar en grijpers schoon, geen spanen"),
        ("spindelconus", "Spindelconus", "Conus en opnames schoongemaakt"),
        ("opspanning", "Opspanning", "Tafel en klemmen schoon, T-sleuven vrij"),
    ],
    "vertanden": [
        ("freesdoorn", "Freesdoorn", "Doorn en tegensteun gecontroleerd"),
        ("olienevel", "Olienevelafzuiging", "Filter gecontroleerd / vervangen"),
    ],
    "zagen": [
        ("zaagblad", "Zaagblad", "Tanden, spanning en uitloop gecontroleerd"),
        ("zaagsmering", "Zaagsmering", "Minimale smering / sproei werkt"),
    ],
}

# Extra punten voor één machine (bovenop het type), op machinenaam
MACHINE_PUNTEN = {
    naam: [("spanen_linkerdeur", "Spanen linkerdeur", "Achter de linkerdeur spanen verwijderd")]
    for naam in ("Sprint 50", "Sprint 65-1", "Sprint 65-2", "Sprint 65-3")
}

# Bij deze punten wordt een waarde ingevuld met een schuifbalk: (sleutel, label, maximum in %)
PUNT_MET_WAARDE = "koelvloeistof"  # concentratie in %
KOELVLOEISTOF_MAX = 15
PUNT_MET_NIVEAU = "hydrauliek"  # olieniveau in %
HYDRAULIEK_MAX = 100

# Status van de machine na de controle
GROEN, ORANJE, ROOD = "groen", "oranje", "rood"
STATUSSEN = [GROEN, ORANJE, ROOD]
STATUS_LABEL = {
    GROEN: "Groen: alles in orde",
    ORANJE: "Oranje: er moet iets gemaakt worden, machine kan doordraaien",
    ROOD: "Rood: machine staat stil, monteur nodig",
}
STATUS_KLEUR = {GROEN: "#2e7d32", ORANJE: "#ef8a00", ROOD: "#D0323A"}


def punten_van(machine_type, machine=""):
    """Alle controlepunten voor een machine: eerst die van het type en van de
    machine zelf (bijv. de Sprints), dan de algemene."""
    return EXTRA_PUNTEN.get(machine_type, []) + MACHINE_PUNTEN.get(machine, []) + ALGEMENE_PUNTEN
