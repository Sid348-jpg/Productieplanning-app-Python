import pandas as pd

# Keuzes van het filter op de Voorraad-pagina (volgorde = volgorde in de lijst)
FILTERS = [
    "Alle artikelen",
    "Alleen artikelen in de planning",
    "Gepland",
    "Gepland en in productie",
    "Gestopt",
    "Voorraad onder minimum",
    "Meer gereserveerd dan voorraad",
    "Uitbesteed (alles)",
    "Uitbesteed: ligt bij leverancier",
    "Uitbesteed: nog niet besteld",
]

# Filters op uitbesteding: welke soort regels bij de keuze horen (zie utils/uitbesteding.py)
UITBESTEED_FILTERS = {
    "Uitbesteed (alles)": {"bij", "nog"},
    "Uitbesteed: ligt bij leverancier": {"bij"},
    "Uitbesteed: nog niet besteld": {"nog"},
}

# Welke statussen bij een statusfilter horen
_STATUS_FILTERS = {
    "Gepland": ["🟣 Gepland"],
    "Gepland en in productie": ["🟣 Gepland", "🟢 In productie"],
    "Gestopt": ["🟠 Gestopt"],
}


def filter_voorraad(tabel: pd.DataFrame, keuze: str, uitbesteed=None) -> pd.DataFrame:
    """Past het gekozen filter toe. Verwacht de kolommen status, voorraad,
    minimum en beschikbaar. uitbesteed ({artikelnummer: {'bij', 'nog'}}) is alleen
    nodig voor de uitbesteedfilters."""
    if keuze in UITBESTEED_FILTERS:
        soorten = UITBESTEED_FILTERS[keuze]
        nummers = tabel["artikelnummer"].astype(str).str.strip()
        return tabel[nummers.map(lambda n: bool((uitbesteed or {}).get(n, set()) & soorten))]
    if keuze == "Alleen artikelen in de planning":
        return tabel[tabel["status"] != ""]
    if keuze in _STATUS_FILTERS:
        return tabel[tabel["status"].isin(_STATUS_FILTERS[keuze])]
    if keuze == "Voorraad onder minimum":
        return tabel[tabel["voorraad"] < tabel["minimum"]]
    if keuze == "Meer gereserveerd dan voorraad":
        return tabel[tabel["beschikbaar"] < 0]
    return tabel


# ---------------- Testfilters (proef voor verkoop) ----------------
# Staan in een apart balkje. Na de proef worden de fijne filters bij FILTERS gezet.
GEEN_TESTFILTER = "Geen testfilter"
TEST_FILTERS = [
    GEEN_TESTFILTER,
    "Direct leverbaar",
    "Niet leverbaar en niet gepland",
    "Tekort maar al gepland",
    "Bijna onder minimum",
    "Geen voorraad",
    "Voorraad zonder beweging",
]
# Bijna onder minimum: voorraad nog niet onder het minimum, maar wel onder deze factor ervan
BIJNA_FACTOR = 1.5


def filter_test(tabel: pd.DataFrame, keuze: str, geproduceerd_dit_jaar=None) -> pd.DataFrame:
    """Past het gekozen testfilter toe. geproduceerd_dit_jaar (set met artikelnummers)
    is alleen nodig voor 'Voorraad zonder beweging'."""
    in_planning = tabel["status"] != ""
    if keuze == "Direct leverbaar":
        return tabel[tabel["beschikbaar"] > 0]
    if keuze == "Niet leverbaar en niet gepland":
        return tabel[(tabel["beschikbaar"] <= 0) & ~in_planning]
    if keuze == "Tekort maar al gepland":
        return tabel[(tabel["beschikbaar"] < 0) & in_planning]
    if keuze == "Bijna onder minimum":
        return tabel[
            (tabel["minimum"] > 0)
            & (tabel["voorraad"] >= tabel["minimum"])
            & (tabel["voorraad"] < tabel["minimum"] * BIJNA_FACTOR)
        ]
    if keuze == "Geen voorraad":
        return tabel[tabel["voorraad"] <= 0]
    if keuze == "Voorraad zonder beweging":
        gemaakt = geproduceerd_dit_jaar or set()
        nummers = tabel["artikelnummer"].astype(str).str.strip()
        return tabel[(tabel["voorraad"] > 0) & ~nummers.isin(gemaakt)]
    return tabel
