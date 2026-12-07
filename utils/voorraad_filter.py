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
]

# Welke statussen bij een statusfilter horen
_STATUS_FILTERS = {
    "Gepland": ["🟣 Gepland"],
    "Gepland en in productie": ["🟣 Gepland", "🟢 In productie"],
    "Gestopt": ["🟠 Gestopt"],
}


def filter_voorraad(tabel: pd.DataFrame, keuze: str) -> pd.DataFrame:
    """Past het gekozen filter toe. Verwacht de kolommen status, voorraad,
    minimum en beschikbaar."""
    if keuze == "Alleen artikelen in de planning":
        return tabel[tabel["status"] != ""]
    if keuze in _STATUS_FILTERS:
        return tabel[tabel["status"].isin(_STATUS_FILTERS[keuze])]
    if keuze == "Voorraad onder minimum":
        return tabel[tabel["voorraad"] < tabel["minimum"]]
    if keuze == "Meer gereserveerd dan voorraad":
        return tabel[tabel["beschikbaar"] < 0]
    return tabel
