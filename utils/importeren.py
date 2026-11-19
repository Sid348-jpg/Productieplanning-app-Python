# Leest de exportbestanden uit Bemet (txt) en maakt er lijsten van.


def lees_tekst(inhoud):
    """Bytes van een geüpload bestand omzetten naar tekst (UTF-16, UTF-8 of Windows)."""
    if inhoud[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return inhoud.decode("utf-16")
    try:
        return inhoud.decode("utf-8-sig")
    except UnicodeDecodeError:
        return inhoud.decode("cp1252")


def naar_getal(tekst):
    """'26,8889' -> 26.8889; lukt het niet: 0."""
    try:
        return float(str(tekst).strip().replace(",", "."))
    except ValueError:
        return 0.0


def getal_tekst(getal, decimalen=1):
    """12.5 -> '12,5'."""
    return f"{getal:.{decimalen}f}".replace(".", ",")


def knip_vaste_kolommen(tekst, kolommen, getal_velden, bestandsnaam):
    """
    Bestanden met kolommen op vaste plekken: we knippen op basis van de kopregel.
    kolommen = lijst van (veldnaam, kolomnaam in de kopregel).
    Elke kolom loopt tot het begin van de volgende kolom in de lijst.
    """
    regels = tekst.splitlines()
    kop = regels[0] if regels else ""

    posities = [kop.find(naam) for _, naam in kolommen]
    if any(p < 0 for p in posities):
        ontbreekt = [naam for (_, naam), p in zip(kolommen, posities) if p < 0]
        raise ValueError(
            f"Dit lijkt geen {bestandsnaam}-bestand: kolomnamen niet gevonden "
            f"({', '.join(ontbreekt)})."
        )

    lijst = []
    for regel in regels[1:]:
        if not regel.strip():
            continue
        rij = {}
        for i, (veld, _) in enumerate(kolommen):
            einde = posities[i + 1] if i + 1 < len(posities) else None
            waarde = regel[posities[i]:einde].strip()
            rij[veld] = naar_getal(waarde) if veld in getal_velden else waarde
        lijst.append(rij)
    return lijst


def knip_losse_kolommen(tekst, kolommen, getal_velden, bestandsnaam):
    """
    Zoals knip_vaste_kolommen, maar per veld een eigen begin- en eindkolom.
    kolommen = lijst van (veldnaam, kolom waar het begint, kolom waar het eindigt).
    """
    regels = tekst.splitlines()
    kop = regels[0] if regels else ""

    benodigd = {naam for _, van, tot in kolommen for naam in (van, tot)}
    ontbreekt = [naam for naam in benodigd if kop.find(naam) < 0]
    if ontbreekt:
        raise ValueError(
            f"Dit lijkt geen {bestandsnaam}-bestand: kolomnamen niet gevonden "
            f"({', '.join(sorted(ontbreekt))})."
        )

    lijst = []
    for regel in regels[1:]:
        if not regel.strip():
            continue
        rij = {}
        for veld, van, tot in kolommen:
            waarde = regel[kop.find(van):kop.find(tot)].strip()
            rij[veld] = naar_getal(waarde) if veld in getal_velden else waarde
        lijst.append(rij)
    return lijst


# ---------------- WB_WEEKBEZ.txt (weekbezettingslijst) ----------------
WEEKBEZETTING_KOLOMMEN = [
    ("status", "Status"),
    ("projectnummer", "Projectnummer"),
    ("klant", "Klantnaam"),
    ("productienummer", "Productienummer"),
    ("artikel", "Artikelnummer"),
    ("omschrijving", "Omschrijving"),
    ("startTheoretisch", "Theoretische StartDatum"),
    ("levDat", "LevDat"),
    ("startVolgend", "Startdatum volgend"),
    ("uren", "Uren"),
    ("seriegrootte", "Seriegrootte"),
    ("plaats", "Bewerkingsplaats"),
    ("cyclustijd", "Cyclustijd"),
    ("doorlooptijd", "Doorlooptijd"),
    ("insteltijd", "Insteltijd"),
    ("week", "Weeknummer"),
]
WEEKBEZETTING_GETALLEN = ["uren", "seriegrootte", "cyclustijd", "doorlooptijd", "insteltijd"]


def lees_weekbezetting(tekst):
    return knip_vaste_kolommen(
        tekst, WEEKBEZETTING_KOLOMMEN, WEEKBEZETTING_GETALLEN, "WB_WEEKBEZ"
    )


# ---------------- AO_TIJDR.txt (geproduceerde uren) ----------------
TIJDREGISTRATIE_KOLOMMEN = [
    ("mannummer", "Mannummer", "Naam"),
    ("naam", "Naam", "Klokreden"),
    ("bewerkingsplaats", "Bewerkingsplaats", "AO_PLANPLACE"),
    ("jaarWeek", "Jaar-Wk", "Datum"),
    ("datum", "Datum", "Starttijd"),
    ("uren", "Gewerkte tijd", "Uursoort"),
    ("calculatienummer", "Calculatienummer", "Projectnummer"),
]


def lees_tijdregistratie(tekst):
    return knip_losse_kolommen(tekst, TIJDREGISTRATIE_KOLOMMEN, ["uren"], "AO_TIJDR")


def voeg_weken_samen(oud, nieuw):
    """Oude weken blijven bewaard; weken die in het nieuwe bestand staan worden vervangen."""
    nieuwe_weken = {r["jaarWeek"] for r in nieuw}
    bewaard = [r for r in (oud or []) if r.get("jaarWeek") not in nieuwe_weken]
    return bewaard + nieuw