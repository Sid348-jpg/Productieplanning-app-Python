# Machinegroepen en bewerkingsplaatsen (bron: Bewerkingsplaatsen.xlsx)
# week_capa = capaciteit in uren per week
# reserve = True: machine die bijna niet meer gepland wordt (extra machine).
#   In de benutting-totalen tellen de geproduceerde uren wel mee,
#   de capaciteit niet. Per machine blijft hij gewoon zichtbaar.

from data.machines import plaats_van_machine

GROEP_NAMEN = {
    "A": "Draaien",
    "B": "Eisele - Emag",
    "C": "Frezen",
    "D": "Vertanden",
    "E": "Heugel productie",
    "F": "Overige",  # leeg sinds de splitsing in G, H en I (blijft bestaan voor oude gegevens)
    "G": "Wassen",
    "H": "Afpersen",
    "I": "Brootsen",
}

BEWERKINGSPLAATSEN = [
    {"plaats": "AFPERS", "groep": "H", "omschrijving": "Afpersen", "week_capa": 5},
    {"plaats": "ASS01", "groep": "", "omschrijving": "Assemblage GW", "week_capa": 0},
    {"plaats": "ASS02", "groep": "", "omschrijving": "Assemblage THG", "week_capa": 0},
    {"plaats": "ASS03", "groep": "", "omschrijving": "Ringen in lagerplaten drukken", "week_capa": 0},
    {"plaats": "BN001", "groep": "E", "omschrijving": "Donau", "week_capa": 5},
    {"plaats": "BN002", "groep": "E", "omschrijving": "Boren Donau, diversen", "week_capa": 5},
    {"plaats": "BR001", "groep": "I", "omschrijving": "Brootsen", "week_capa": 5},
    {"plaats": "BU001", "groep": "", "omschrijving": "Buigen", "week_capa": 10},
    {"plaats": "CONT01", "groep": "", "omschrijving": "Controle", "week_capa": 0},
    {"plaats": "DR001", "groep": "B", "omschrijving": "Emag VL100", "week_capa": 70},
    {"plaats": "DR002", "groep": "", "omschrijving": "Draaien Monfort RNC4, assen", "week_capa": 0},
    {"plaats": "DR003", "groep": "A", "omschrijving": "Sprint 50", "week_capa": 60, "reserve": True},
    {"plaats": "DR004", "groep": "A", "omschrijving": "Sprint 65-1", "week_capa": 60},
    {"plaats": "DR0042", "groep": "A", "omschrijving": "Sprint 65-2/3", "week_capa": 120},
    {"plaats": "DR0043", "groep": "A", "omschrijving": "Star SR38", "week_capa": 120},
    {"plaats": "DR005", "groep": "A", "omschrijving": "CTX400", "week_capa": 20},
    {"plaats": "DR006", "groep": "", "omschrijving": "Draaien Gallic, diversen", "week_capa": 0},
    {"plaats": "FR001", "groep": "C", "omschrijving": "H50-1", "week_capa": 60},
    {"plaats": "FR002", "groep": "C", "omschrijving": "H50-2", "week_capa": 60},
    {"plaats": "FR003", "groep": "C", "omschrijving": "H50-3", "week_capa": 60},
    {"plaats": "FR004", "groep": "C", "omschrijving": "HEC500D 2", "week_capa": 60},
    {"plaats": "FR005", "groep": "C", "omschrijving": "HEC500D 1", "week_capa": 60},
    {"plaats": "KL01", "groep": "", "omschrijving": "Klein, licht & schoon handwerk", "week_capa": 0},
    {"plaats": "KLACHT", "groep": "", "omschrijving": "Onderdelen opknappen", "week_capa": 0},
    {"plaats": "LAK001", "groep": "", "omschrijving": "Lakken", "week_capa": 0},
    {"plaats": "LAK002", "groep": "", "omschrijving": "Lakken in Spuitcabine", "week_capa": 0},
    {"plaats": "LAS001", "groep": "", "omschrijving": "Lassen", "week_capa": 0},
    {"plaats": "ONTW01", "groep": "", "omschrijving": "Ontwikkelen", "week_capa": 0},
    {"plaats": "ST001", "groep": "", "omschrijving": "Stansen Ryva", "week_capa": 0},
    {"plaats": "ST002", "groep": "", "omschrijving": "Stansen Weingarten,", "week_capa": 0},
    {"plaats": "ST003", "groep": "", "omschrijving": "Stansen Ter Hart", "week_capa": 0},
    {"plaats": "TW001", "groep": "", "omschrijving": "Otterloo THG40", "week_capa": 0},
    {"plaats": "TW002", "groep": "", "omschrijving": "SAF, radius", "week_capa": 0},
    {"plaats": "TW003", "groep": "", "omschrijving": "Otterloo THG30", "week_capa": 0},
    {"plaats": "VC001", "groep": "", "omschrijving": "Vlakken/Centeren Laru, aseinde", "week_capa": 0},
    {"plaats": "VERP01", "groep": "", "omschrijving": "Verpakken", "week_capa": 0},
    {"plaats": "VS002", "groep": "", "omschrijving": "Velzen", "week_capa": 0},
    {"plaats": "VT002", "groep": "D", "omschrijving": "P200", "week_capa": 60},
    {"plaats": "VT003", "groep": "D", "omschrijving": "P60", "week_capa": 60},
    {"plaats": "VT004", "groep": "D", "omschrijving": "P90", "week_capa": 60},
    {"plaats": "VT005", "groep": "E", "omschrijving": "Habrama", "week_capa": 10},
    {"plaats": "WAS001", "groep": "G", "omschrijving": "Was-groen", "week_capa": 15},
    {"plaats": "WAS002", "groep": "G", "omschrijving": "Was-blauw", "week_capa": 15},
    {"plaats": "ZG001", "groep": "B", "omschrijving": "Behringer", "week_capa": 10},
    {"plaats": "ZG002", "groep": "E", "omschrijving": "Kasto", "week_capa": 10},
    {"plaats": "ZG003", "groep": "B", "omschrijving": "Eisele", "week_capa": 25},
]

# Volgorde waarin de bewerkingsplaatsen in de planning staan (per groep, boven naar onder).
# Staat een plaats hier niet in, dan komt hij daarna, op volgorde van groep en code.
WEERGAVE_VOLGORDE = [
    # A - Draaien
    "DR003", "DR004", "DR0042", "DR0043", "DR005",
    # B - Eisele - Emag
    "ZG001", "ZG003", "DR001",
    # C - Frezen
    "FR001", "FR002", "FR003", "FR005", "FR004",
    # D - Vertanden
    "VT002", "VT003", "VT004",
    # E - Heugel productie
    "VT005", "ZG002", "BN001", "BN002",
    # G - Wassen, H - Afpersen, I - Brootsen
    "WAS001", "WAS002", "AFPERS", "BR001",
]

# Bewerkingsplaatsen die niet meer bestaan en bij een andere horen
SAMENVOEGEN = {
    "DR0041": "DR0042",
    # FR006-FR008 waren eerder in de app de codes van H50-1/2/3
    "FR006": "FR001",
    "FR007": "FR002",
    "FR008": "FR003",
    "VT001": "VT005",  # Habrama, VT001 bestaat fysiek niet meer
    "VS001": "VS002",  # Velzen
}

# Snel opzoeken per plaats
PER_PLAATS = {b["plaats"]: b for b in BEWERKINGSPLAATSEN}


def juiste_plaats(plaats):
    """Zet een oude bewerkingsplaats om naar de huidige."""
    plaats = str(plaats).strip()
    return SAMENVOEGEN.get(plaats, plaats)


def groep_van(plaats):
    """Geeft de groepsletter (A-I) van een bewerkingsplaats, of '' als die er niet is."""
    info = PER_PLAATS.get(juiste_plaats(plaats_van_machine(plaats)))
    return info["groep"] if info else ""


def groepnaam_van(plaats):
    """Geeft bijvoorbeeld 'A - Draaien', of 'Zonder groep'."""
    groep = groep_van(plaats)
    if groep in GROEP_NAMEN:
        return f"{groep} - {GROEP_NAMEN[groep]}"
    return "Zonder groep"


def omschrijving_van(plaats):
    info = PER_PLAATS.get(juiste_plaats(plaats))
    return info["omschrijving"] if info else ""


def week_capa_van(plaats):
    info = PER_PLAATS.get(juiste_plaats(plaats))
    return info["week_capa"] if info else 0


def volgorde_van(plaats):
    """Getal voor het sorteren: eerst de weergavevolgorde, daarna de rest op groep en code."""
    plaats = juiste_plaats(plaats)
    if plaats in WEERGAVE_VOLGORDE:
        return (0, WEERGAVE_VOLGORDE.index(plaats), plaats)
    groep = groep_van(plaats) or "Z"
    return (1, groep, plaats)