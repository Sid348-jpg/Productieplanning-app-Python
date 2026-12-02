# Leest een voorraadrapport uit Bemet (txt) en rekent de voorraadwaarde uit.
# Alleen rekenwerk, geen database en geen Streamlit: zo is alles met tests te controleren.
# Zie Rules/stock-value.md voor de regels.
import re

# Kolomnamen in het Bemet-rapport. Het rapport is nog niet definitief:
# heeft het rapport andere kolomnamen, zet ze er dan hier bij.
ARTIKEL_KOLOMMEN = ["Artikel nummer", "Artikelnummer", "Artikel"]
OMSCHRIJVING_KOLOMMEN = ["Artikel Omschrijving", "Omschrijving"]
VOORRAAD_KOLOMMEN = ["Voorraad", "Aantal"]
KOSTPRIJS_KOLOMMEN = ["Kostprijs", "Kostprijs per eenheid"]


def lees_tekst(inhoud):
    """Bytes van een geüpload bestand omzetten naar tekst (UTF-16, UTF-8 of Windows)."""
    if inhoud[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return inhoud.decode("utf-16")
    try:
        return inhoud.decode("utf-8-sig")
    except UnicodeDecodeError:
        return inhoud.decode("cp1252")


def bedrag_naar_getal(tekst):
    """'€ 1.234,50' -> 1234.5 en '-3' -> -3.0 (punten zijn duizendtallen)."""
    schoon = re.sub(r"[€\s.]", "", str(tekst or "")).replace(",", ".")
    try:
        return float(schoon)
    except ValueError:
        return 0.0


def _kies_kolom(kolomnamen, mogelijk):
    """De eerste kolomnaam uit `mogelijk` die in het rapport staat (hoofdletters maken niet uit)."""
    per_naam = {naam.lower(): naam for naam in kolomnamen}
    for naam in mogelijk:
        if naam.lower() in per_naam:
            return per_naam[naam.lower()]
    return None


def knip_op_kopregel(tekst, herken_kolommen):
    """
    Zoekt de kopregel (de eerste regel met een van de herken_kolommen) en knipt elke regel op
    de plekken waar de kolomnamen beginnen. Kolomnamen mogen één spatie bevatten.
    Geeft (lijst met rijen als woordenboek, lijst met kolomnamen).
    """
    regels = tekst.splitlines()
    kop_index = next(
        (i for i, r in enumerate(regels) if any(k in r for k in herken_kolommen)), -1
    )
    if kop_index < 0:
        raise ValueError(
            "Dit lijkt geen voorraadrapport: geen kolom "
            f"{' of '.join(repr(k) for k in herken_kolommen)} gevonden."
        )

    kolommen = [(m.group(0), m.start()) for m in re.finditer(r"\S+(?: \S+)*", regels[kop_index])]

    rijen = []
    for regel in regels[kop_index + 1:]:
        if not regel.strip():
            continue
        rij = {}
        for i, (naam, start) in enumerate(kolommen):
            einde = kolommen[i + 1][1] if i + 1 < len(kolommen) else len(regel)
            rij[naam] = regel[start:einde].strip()
        rijen.append(rij)
    return rijen, [naam for naam, _ in kolommen]


def lees_voorraadrapport(tekst):
    """
    Geeft een lijst met artikelen: artikelnummer, omschrijving, voorraad en kostprijs.
    Werkt met het LM_MAT-rapport uit Bemet (en rapporten met dezelfde kolomnamen).
    """
    rijen, kolomnamen = knip_op_kopregel(tekst, ARTIKEL_KOLOMMEN)
    artikel_kolom = _kies_kolom(kolomnamen, ARTIKEL_KOLOMMEN)
    voorraad_kolom = _kies_kolom(kolomnamen, VOORRAAD_KOLOMMEN)
    kostprijs_kolom = _kies_kolom(kolomnamen, KOSTPRIJS_KOLOMMEN)
    omschrijving_kolom = _kies_kolom(kolomnamen, OMSCHRIJVING_KOLOMMEN)

    ontbreekt = [
        naam
        for naam, kolom in (("Voorraad", voorraad_kolom), ("Kostprijs", kostprijs_kolom))
        if kolom is None
    ]
    if ontbreekt:
        raise ValueError(
            f"Kolom(men) niet gevonden in het rapport: {', '.join(ontbreekt)}. "
            f"Gevonden kolommen: {', '.join(kolomnamen)}."
        )

    artikelen = []
    for rij in rijen:
        artikel = {
            "artikelnummer": rij.get(artikel_kolom, "").strip(),
            "omschrijving": rij.get(omschrijving_kolom, "") if omschrijving_kolom else "",
            "voorraad": bedrag_naar_getal(rij.get(voorraad_kolom)),
            "kostprijs": bedrag_naar_getal(rij.get(kostprijs_kolom)),
        }
        if artikel["artikelnummer"]:
            artikelen.append(artikel)
    return artikelen


def artikelgroep(artikelnummer):
    """
    De artikelgroep is het deel vóór de eerste punt: 'F.1234' -> 'F', 'SP.12' -> 'SP'.
    Zonder punt: de letters aan het begin ('M1234' -> 'M'). Geen letters: 'Overig'.
    """
    nummer = str(artikelnummer or "").strip().upper()
    if "." in nummer:
        groep = nummer.split(".", 1)[0].strip()
        if groep:
            return groep
    letters = re.match(r"[A-Z]+", nummer)
    return letters.group(0) if letters else "Overig"


def waarde(artikel, negatief_meetellen=False):
    """Voorraad × kostprijs. Negatieve voorraad telt als 0, tenzij negatief_meetellen."""
    voorraad = float(artikel.get("voorraad") or 0)
    if voorraad < 0 and not negatief_meetellen:
        voorraad = 0.0
    return voorraad * float(artikel.get("kostprijs") or 0)


def met_waarde(artikelen, negatief_meetellen=False):
    """Kopie van de artikelen met de velden 'groep' en 'waarde' erbij."""
    return [
        {
            **a,
            "groep": artikelgroep(a.get("artikelnummer")),
            "waarde": waarde(a, negatief_meetellen),
        }
        for a in artikelen or []
    ]


def filter_artikelen(artikelen, groepen=None, zoek="", alleen_met_voorraad=False):
    """
    groepen = lijst met artikelgroepen (None of leeg = alle groepen)
    zoek    = stukje tekst in artikelnummer of omschrijving
    alleen_met_voorraad = alleen artikelen met een voorraad die niet 0 is
    """
    zoek = (zoek or "").strip().lower()
    uitkomst = []
    for a in artikelen:
        if groepen and a["groep"] not in groepen:
            continue
        if zoek and zoek not in f"{a['artikelnummer']} {a.get('omschrijving', '')}".lower():
            continue
        if alleen_met_voorraad and not a.get("voorraad"):
            continue
        uitkomst.append(a)
    return uitkomst


def samenvatting_per_groep(artikelen):
    """Per artikelgroep: aantal artikelen, totale waarde en aandeel in %; hoogste waarde eerst."""
    per_groep = {}
    for a in artikelen:
        regel = per_groep.setdefault(a["groep"], {"groep": a["groep"], "aantal": 0, "waarde": 0.0})
        regel["aantal"] += 1
        regel["waarde"] += a["waarde"]
    totaal = sum(r["waarde"] for r in per_groep.values())
    for regel in per_groep.values():
        regel["aandeel"] = regel["waarde"] / totaal * 100 if totaal else 0.0
    return sorted(per_groep.values(), key=lambda r: -r["waarde"])


def controles(artikelen):
    """Aantallen die aandacht nodig hebben: voorraad zonder kostprijs en negatieve voorraad."""
    return {
        "zonder_kostprijs": sum(
            1 for a in artikelen if a.get("voorraad", 0) > 0 and not a.get("kostprijs")
        ),
        "negatief": sum(1 for a in artikelen if a.get("voorraad", 0) < 0),
    }
