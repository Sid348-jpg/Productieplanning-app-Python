# Overhead-calculator: alle indirecte kosten per jaar bij elkaar.
# Alleen rekenwerk, geen database en geen Streamlit: zo is alles met tests te controleren.
#
# Overhead = kosten die niet bij één machine of operator horen (indirect personeel,
# huisvesting, IT, verzekeringen, advies, verkoop, wagenpark, ...).
# Per post kies je de verdeling:
# - 'machine'   : wordt verdeeld over de productieve machine-uren (via 'Overnemen' in het
#                 machine-uurtarief als overhead bedrag per jaar)
# - 'materiaal' : wordt een opslag % op de materiaalkosten (inkoop, magazijn); voor de
#                 kostprijs per artikel
# Zie Rules/overhead-costs.md voor de regels.
from utils.tarief import PERSONEEL_VELDEN, getal, loonkosten_persoon

VERDELINGEN = {
    "machine": "Machine-uren",
    "materiaal": "Materiaal",
}

# Indirect personeel: zelfde loonvelden als de tab Personeel, maar zonder productieve uren
# (indirect personeel maakt geen machine-uren; alleen de jaarkosten tellen).
INDIRECT_PERSONEEL_VELDEN = [v for v in PERSONEEL_VELDEN if v[0] != "productieve_uren_per_jaar"]

ZONDER_AFDELING = "Zonder afdeling"

# Standaardafdelingen voor indirect personeel (afdeling, verdeling)
STANDAARD_AFDELINGEN = [
    ("Directie en management", "machine"),
    ("Kantoor en administratie", "machine"),
    ("Verkoop", "machine"),
    ("Inkoop", "materiaal"),
    ("Werkvoorbereiding en engineering", "machine"),
    ("Kwaliteit", "machine"),
    ("Magazijn en logistiek", "materiaal"),
    ("Technische dienst", "machine"),
    ("Leidinggevenden productie", "machine"),
]

# Standaard kostenposten (categorie, kostenpost, verdeling). Bedragen vult de gebruiker in.
# Niet hierin: wat al per machine in het machine-uurtarief zit (vloer onder de machine,
# stroom van de machine, onderhoud/gereedschap/verzekering van de machine, operators).
STANDAARD_KOSTEN = [
    ("Huisvesting", "Huur of afschrijving gebouw (kantoor, kantine, magazijn)", "machine"),
    ("Huisvesting", "Onderhoud gebouw en terrein", "machine"),
    ("Huisvesting", "Schoonmaak", "machine"),
    ("Huisvesting", "Beveiliging en alarm", "machine"),
    ("Energie algemeen", "Verwarming en verlichting", "machine"),
    ("Energie algemeen", "Perslucht en installaties (niet per machine)", "machine"),
    ("Energie algemeen", "Water", "machine"),
    ("IT en software", "ERP (Bemet) en licenties", "machine"),
    ("IT en software", "CAD/CAM-software", "machine"),
    ("IT en software", "Hardware en netwerk", "machine"),
    ("IT en software", "Telefonie en internet", "machine"),
    ("Verzekeringen", "Bedrijfsaansprakelijkheid", "machine"),
    ("Verzekeringen", "Opstal en inventaris", "machine"),
    ("Verzekeringen", "Overige verzekeringen", "machine"),
    ("Advies en certificering", "Accountant", "machine"),
    ("Advies en certificering", "Juridisch en overig advies", "machine"),
    ("Advies en certificering", "Certificering (ISO) en keuringen", "machine"),
    ("Verkoop en marketing", "Website en marketing", "machine"),
    ("Verkoop en marketing", "Beurzen en reiskosten", "machine"),
    ("Wagenpark", "Leaseauto's en bedrijfswagens", "machine"),
    ("Wagenpark", "Brandstof", "machine"),
    ("Fabriek algemeen", "Heftrucks en hijsmiddelen", "machine"),
    ("Fabriek algemeen", "Algemeen gereedschap en meetmiddelen", "machine"),
    ("Fabriek algemeen", "Afvalverwerking", "machine"),
    ("Inkoop en magazijn", "Stellingen en magazijninrichting", "materiaal"),
    ("Inkoop en magazijn", "Inkomende vrachtkosten", "materiaal"),
    ("Personeel algemeen", "Werving en selectie", "machine"),
    ("Personeel algemeen", "Opleiding en training", "machine"),
    ("Personeel algemeen", "Arbodienst en verzuim", "machine"),
    ("Personeel algemeen", "Werkkleding en PBM", "machine"),
    ("Personeel algemeen", "Kantine en personeelsvoorzieningen", "machine"),
    ("Kantoor en overig", "Kantoorartikelen en drukwerk", "machine"),
    ("Kantoor en overig", "Porto en koeriers", "machine"),
    ("Kantoor en overig", "Bank- en betaalkosten", "machine"),
    ("Kantoor en overig", "Contributies en abonnementen", "machine"),
    ("Kantoor en overig", "Onvoorzien", "machine"),
]


def verdeling_van(waarde):
    """'machine' of 'materiaal' (standaard 'machine')."""
    return waarde if waarde in VERDELINGEN else "machine"


def standaard_overhead():
    """Lege calculator met de standaardposten en -afdelingen (zonder bedragen)."""
    return {
        "kosten": [
            {"categorie": c, "post": p, "bedrag_per_jaar": None, "verdeling": v}
            for c, p, v in STANDAARD_KOSTEN
        ],
        "afdelingen": [
            {"afdeling": a, "bedrag_per_jaar": None, "verdeling": v}
            for a, v in STANDAARD_AFDELINGEN
        ],
        "medewerkers": [],
        "materiaal_per_jaar": None,
    }


def afdelingen_overzicht(afdelingen, medewerkers):
    """
    Loonkosten van het indirect personeel per afdeling.
    - medewerkers: jaarkosten zoals in de tab Personeel (4-wekensalaris × 13 + toeslagen
      + vakantiegeld + werkgeverslasten), opgeteld per afdeling;
    - bedrag_per_jaar: bedrag dat per afdeling met de hand is ingevuld;
    - totaal = bedrag + medewerkers (allebei tellen mee).
    Medewerkers met een onbekende afdeling komen onder 'Zonder afdeling' (machine-uren).
    """
    regels = {}
    for afdeling in afdelingen or []:
        naam = str(afdeling.get("afdeling") or "").strip()
        if not naam:
            continue
        regels[naam] = {
            "afdeling": naam,
            "verdeling": verdeling_van(afdeling.get("verdeling")),
            "bedrag": getal(afdeling.get("bedrag_per_jaar")),
            "aantal": 0,
            "loonkosten": 0.0,
        }
    for persoon in medewerkers or []:
        naam = str(persoon.get("afdeling") or "").strip()
        if naam not in regels:
            naam = ZONDER_AFDELING
            regels.setdefault(
                naam,
                {"afdeling": naam, "verdeling": "machine", "bedrag": 0.0,
                 "aantal": 0, "loonkosten": 0.0},
            )
        regels[naam]["aantal"] += 1
        regels[naam]["loonkosten"] += loonkosten_persoon(persoon)["totaal"]
    for regel in regels.values():
        regel["totaal"] = regel["bedrag"] + regel["loonkosten"]
        regel["beide"] = regel["bedrag"] > 0 and regel["aantal"] > 0
    return list(regels.values())


def bereken_overhead(overhead):
    """
    Rekent de overhead-calculator uit.
    overhead = {'kosten': [...], 'afdelingen': [...], 'medewerkers': [...],
                'materiaal_per_jaar': inkoopwaarde materiaal per jaar}
    Geeft totalen per verdeling, per categorie en de materiaalopslag in %.
    """
    overhead = overhead or {}
    totalen = {"machine": 0.0, "materiaal": 0.0}
    per_categorie = {}

    for post in overhead.get("kosten") or []:
        bedrag = getal(post.get("bedrag_per_jaar"))
        if bedrag == 0:
            continue
        verdeling = verdeling_van(post.get("verdeling"))
        totalen[verdeling] += bedrag
        categorie = str(post.get("categorie") or "").strip() or "Overig"
        regel = per_categorie.setdefault(
            categorie, {"categorie": categorie, "machine": 0.0, "materiaal": 0.0}
        )
        regel[verdeling] += bedrag

    afdelingen = afdelingen_overzicht(overhead.get("afdelingen"), overhead.get("medewerkers"))
    personeel = {"machine": 0.0, "materiaal": 0.0}
    for regel in afdelingen:
        personeel[regel["verdeling"]] += regel["totaal"]
    if personeel["machine"] or personeel["materiaal"]:
        regel = per_categorie.setdefault(
            "Indirect personeel",
            {"categorie": "Indirect personeel", "machine": 0.0, "materiaal": 0.0},
        )
        regel["machine"] += personeel["machine"]
        regel["materiaal"] += personeel["materiaal"]
        totalen["machine"] += personeel["machine"]
        totalen["materiaal"] += personeel["materiaal"]

    for regel in per_categorie.values():
        regel["totaal"] = regel["machine"] + regel["materiaal"]

    materiaal_per_jaar = getal(overhead.get("materiaal_per_jaar"))
    return {
        "machine": totalen["machine"],
        "materiaal": totalen["materiaal"],
        "totaal": totalen["machine"] + totalen["materiaal"],
        "personeel": personeel["machine"] + personeel["materiaal"],
        "per_categorie": sorted(per_categorie.values(), key=lambda r: -r["totaal"]),
        "afdelingen": afdelingen,
        "materiaal_opslag_procent": (
            totalen["materiaal"] / materiaal_per_jaar * 100 if materiaal_per_jaar > 0 else None
        ),
    }
