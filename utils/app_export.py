# Leest APP_EXPORT.xlsx: het ene Bemet-rapport dat de losse exports vervangt.
# Zonder Streamlit en zonder Supabase, zodat het te testen is.
# Zie Rules/import-app-export.md; het rapport zelf staat in tools/bemet_rapport/app_export.sql.
#
# Geen kopregel. Kolom A = soort, B t/m H = k01 t/m k07 met elk drie velden, gescheiden door '|'.
# Alles is tekst: datums 'jjjj-mm-dd' (soms met tijd erachter), getallen met een decimale PUNT.
# De regels worden omgezet naar de kolomnamen en de notatie van de losse exports ('dd-mm-jjjj',
# getallen met een komma), en gaan daarna door dezelfde functies als die exports.
import datetime as dt
import io
import re
import zipfile
import xml.etree.ElementTree as ET
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from utils import assemblage, importeren

BESTANDSNAAM = "APP_EXPORT.xlsx"
SOORTEN = ("ORDER", "BEWERKING", "UREN", "ARTIKEL", "INKOOP")
KOLOMMEN = "BCDEFGH"  # k01 t/m k07
AANTAL_VELDEN = 21
OUD_NA_DAGEN = 2  # weekbezetting ouder dan dit: eerst op Verversen drukken in Bemet

# Orderpagina: alleen deze artikelen, met deze status
ORDERPAGINA_BEGINT_MET = ("F", "S")
ORDERPAGINA_STATUS = "8"
ASSEMBLAGE_BEGINT_MET = ("P", "SP")
_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_JA = ("j", "t", "true", "1")


# ---------------- Het xlsx-bestand ----------------
# openpyxl en pandas kunnen het bestand van Bemet niet openen (fout op 'WindowWidth').
def lees_xlsx(inhoud):
    """Bytes van het xlsx-bestand -> lijst met rijen als {kolomletter: tekst}."""
    try:
        with zipfile.ZipFile(io.BytesIO(inhoud)) as z:
            namen = z.namelist()
            gedeeld = []
            if "xl/sharedStrings.xml" in namen:
                gedeeld = ["".join(t.text or "" for t in si.iter(_NS + "t"))
                           for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
            bladen = sorted((n for n in namen if re.match(r"xl/worksheets/[^/]+\.xml$", n)),
                            key=lambda n: (len(n), n))
            rijen = []
            for blad in bladen:
                for rij in ET.fromstring(z.read(blad)).iter(_NS + "row"):
                    cellen = {}
                    for cel in rij.iter(_NS + "c"):
                        letters = re.match(r"[A-Z]+", cel.get("r") or "")
                        if not letters:
                            raise ValueError("een cel zonder plaats")
                        waarde = cel.find(_NS + "v")
                        if waarde is None:  # tekst in de cel zelf (inlineStr) of een lege cel
                            tekst = "".join(t.text or "" for t in cel.iter(_NS + "t"))
                        elif cel.get("t") == "s":
                            tekst = gedeeld[int(waarde.text)]
                        else:
                            tekst = waarde.text or ""
                        cellen[letters.group(0)] = tekst
                    rijen.append(cellen)
    except (zipfile.BadZipFile, ET.ParseError, KeyError, IndexError, ValueError, TypeError) as fout:
        raise ValueError(f"het xlsx-bestand kan niet gelezen worden ({fout})") from fout
    return rijen


def lees_regels(inhoud):
    """
    {soort: [lijst van 21 velden per regel]}, met de controles op de indeling: alle vijf de
    onderdelen, geen onbekende soort, elke regel 21 velden.
    """
    per_soort = {soort: [] for soort in SOORTEN}
    for nummer, cellen in enumerate(lees_xlsx(inhoud), start=1):
        if not any(str(w).strip() for w in cellen.values()):
            continue
        soort = cellen.get("A", "").strip()
        if soort not in per_soort:
            raise ValueError(f"regel {nummer}: onbekende soort in kolom A")
        velden = "|".join(cellen.get(k, "") for k in KOLOMMEN).split("|")
        if len(velden) != AANTAL_VELDEN or set(cellen) - set("A" + KOLOMMEN):
            raise ValueError(f"regel {nummer} ({soort}): niet precies {AANTAL_VELDEN} velden")
        per_soort[soort].append([v.strip() for v in velden])
    ontbreekt = [soort for soort, regels in per_soort.items() if not regels]
    if ontbreekt:
        raise ValueError(f"onderdeel ontbreekt: {', '.join(ontbreekt)}")
    return per_soort


# ---------------- Notatie omzetten ----------------
def _datum(tekst):
    """'2026-06-19 07:00:00+02' -> '19-06-2026' (zoals in de losse exports); leeg blijft leeg."""
    if not tekst:
        return ""
    try:
        return f"{dt.date.fromisoformat(tekst[:10]):%d-%m-%Y}"
    except ValueError:
        raise ValueError(f"'{tekst[:30]}' is geen datum (verwacht jjjj-mm-dd)") from None


def _getal(tekst, decimalen=None):
    """'12.50' -> '12,5' en '5.0' -> '5' (zoals in de losse exports); leeg blijft leeg."""
    if not tekst:
        return ""
    try:
        getal = Decimal(tekst)
        if not getal.is_finite():
            raise InvalidOperation
        if decimalen is not None:
            getal = getal.quantize(Decimal(1).scaleb(-decimalen), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        raise ValueError(f"'{tekst[:30]}' is geen getal (verwacht een punt voor de decimalen)") from None
    uit = format(getal, "f")
    if "." in uit:
        uit = uit.rstrip("0").rstrip(".")
    return uit.replace(".", ",")


def _ja(tekst):
    return tekst.lower() in _JA


# ---------------- Per onderdeel ----------------
def productieorders(order_regels):
    """Zelfde als lees_productieorders (OI_INPRO): alleen F en S met status 8."""
    rijen = []
    for v in order_regels:
        if v[1] != ORDERPAGINA_STATUS or not v[4].upper().startswith(ORDERPAGINA_BEGINT_MET):
            continue
        rijen.append({
            "ProductieNummer": v[0], "Status": v[1], "Artikelnummer": v[4], "Omschrijving": v[5],
            "Bestelhoeveelheid": _getal(v[10]), "Gereed": _getal(v[11]),
            "Leverdatum": _datum(v[8]), "Datum invoer": _datum(v[12]),
        })
    return importeren.productieorders_uit_rijen(rijen, "Datum invoer")


def orderhistorie(order_regels):
    """Zelfde als lees_orderhistorie (DO_ORDER): alleen F en P, alle statussen."""
    return importeren.orderhistorie_uit_rijen([
        {"Productienummer": v[0], "Status": v[1], "Artikelnummer": v[4], "Omschrijving": v[5],
         "InProductieDatum": _datum(v[6]), "Productie gereed": _datum(v[7]),
         "Leverdatum": _datum(v[8]), "Seriegrootte": _getal(v[9]),
         "BestelHoeveelheid": _getal(v[10]), "Geproduceerd": _getal(v[11])}
        for v in order_regels
    ])


def _calculatie_rijen(order_regels):
    """De ORDER-regels met de kolomnamen van Calc WerkVB (alleen P en SP)."""
    rijen = []
    for v in order_regels:
        if not v[4].upper().startswith(ASSEMBLAGE_BEGINT_MET):
            continue
        rij = {
            "Productienummer": v[0], "Status": v[1], "Projectnummer": v[2], "Klantnaam": v[3],
            "Artikelnummer": v[4], "Omschrijving": v[5], "Productie gereed": _datum(v[7]),
            "Leverdatum": _datum(v[8]), "Seriegrootte": _getal(v[9]), "Geproduceerd": _getal(v[11]),
            "Tandwielset (TWS)": v[13],
        }
        rij.update({kolom: "True" if _ja(v[14 + i]) else "False"
                    for i, kolom in enumerate(assemblage.PM_KOLOMMEN)})
        rijen.append(rij)
    return rijen


def weekbezetting(bewerking_regels):
    """Zelfde als lees_weekbezetting (WB_WEEKBEZ, getallen met 4 decimalen)."""
    lijst = []
    for v in bewerking_regels:
        rij = {
            "status": v[0], "projectnummer": v[1], "klant": v[2], "productienummer": v[3],
            "artikel": v[4], "omschrijving": v[5], "startTheoretisch": _datum(v[6]),
            "levDat": _datum(v[7]), "startVolgend": _datum(v[8]), "uren": _getal(v[9], 4),
            "seriegrootte": _getal(v[10]), "plaats": v[11], "cyclustijd": _getal(v[12], 4),
            "doorlooptijd": _getal(v[13], 4), "insteltijd": _getal(v[14], 4), "week": v[15],
        }
        for veld in importeren.WEEKBEZETTING_GETALLEN:
            rij[veld] = importeren.naar_getal(rij[veld])
        lijst.append(rij)
    # Zelfde volgorde als de losse export: per bewerkingsplaats
    return sorted(lijst, key=lambda r: (r["plaats"], r["week"], r["productienummer"]))


def laatste_wijziging(bewerking_regels):
    """Nieuwste wijzigingsdatum van de weekbezetting (veld 19), of None."""
    datums = []
    for v in bewerking_regels:
        try:
            datums.append(dt.date.fromisoformat(v[18][:10]))
        except ValueError:
            continue
    return max(datums, default=None)


def tijdregistratie(uren_regels):
    """Zelfde als lees_tijdregistratie (AO_TIJDR, uren met 2 decimalen)."""
    lijst = [
        {"mannummer": v[0], "naam": v[1], "bewerkingsplaats": v[2], "jaarWeek": v[3],
         "datum": _datum(v[4]), "uren": importeren.naar_getal(_getal(v[5], 2)),
         "calculatienummer": v[6]}
        for v in uren_regels
    ]
    # Een week wordt in de app in zijn geheel vervangen: zonder week of datum klopt dat niet
    if any(not r["jaarWeek"] or not r["datum"] for r in lijst):
        raise ValueError("een regel bij UREN heeft geen week of datum")
    return sorted(lijst, key=lambda r: (r["mannummer"], r["datum"][6:] + r["datum"][3:5] + r["datum"][:2]))


def artikelen(artikel_regels):
    """Alle artikelen uit het bestand, zoals lees_lm_mat ze teruggeeft (actief en vervallen samen)."""
    return importeren.lm_mat_uit_rijen([
        {"Artikel nummer": v[0], "Artikel Omschrijving": v[1], "Voorraad": _getal(v[2]),
         "Reserveringen": _getal(v[3]), "Min.Voorr": _getal(v[4]), "Kostprijs": _getal(v[5]),
         "Verkoopprijs": _getal(v[6])}
        for v in artikel_regels
    ])


def splits_vervallen(alle, bekend):
    """
    -> (voorraad, vervallen). Vervallen = de omschrijving begint met 'vv' of het artikel staat al in
    de bewaarde lijst 'bekend'. Die lijst wordt alleen aangevuld en bijgewerkt, nooit korter.
    """
    bekende_nummers = {a.get("artikelnummer") for a in bekend}
    voorraad, vervallen = [], {}
    for a in alle:
        if a["artikelnummer"] in bekende_nummers or a["omschrijving"].strip().lower().startswith("vv"):
            vervallen[a["artikelnummer"]] = a
        else:
            voorraad.append(a)
    lijst = [vervallen.get(a.get("artikelnummer"), a) for a in bekend]
    lijst += [a for nummer, a in vervallen.items() if nummer not in bekende_nummers]
    return voorraad, lijst


def _inkoop_rij(v):
    return {
        "Besteld": "J" if _ja(v[0]) else "N", "Ontvangen": "J" if _ja(v[1]) else "N",
        "Kostensoort": v[2], "Productienr": v[3], "Ink.nr.": v[4], "Omschrijving": v[5],
        "Bestelhoeveelheid": _getal(v[6]), "Datum ingevoerd": _datum(v[7]),
        "Datum verwacht": _datum(v[8]), "Ontv.Hvh": _getal(v[9]),
        "Datum ontvangen": _datum(v[10]), "Leverancier": v[11],
    }


def inkoop(inkoop_regels):
    """
    Zelfde als lees_inkoop (TOTINKOOP). Materiaal dat nog niet besteld is (Besteld = N) gaat niet
    mee: Datum ingevoerd telt in de PCE als besteldatum. Kostensoort 3011 (koopdelen) ook niet.
    """
    return importeren.inkoop_uit_rijen(
        [_inkoop_rij(v) for v in inkoop_regels if _ja(v[0]) and v[2] != "3011"])


def uitbesteding(inkoop_regels):
    """
    Zelfde als lees_uitbesteding (TOTINKOOP_UB). Eerst vast sorteren (inkoopnummer, datum ingevoerd;
    zonder inkoopnummer achteraan): het volgnummer in de sleutel hangt van de volgorde af.
    """
    regels = [v for v in inkoop_regels if v[2] in importeren.UITBESTEDING_KOSTENSOORTEN]
    regels.sort(key=lambda v: (not v[4], v[4], v[7], v[3], v[5], v[6]))
    return importeren.uitbesteding_uit_rijen([_inkoop_rij(v) for v in regels])


# ---------------- Alles samen ----------------
def lees_app_export(inhoud, vervallen_bekend):
    """
    Bytes van APP_EXPORT.xlsx -> woordenboek met per onderdeel dezelfde structuur als de losse
    imports. Bij een fout in het bestand: ValueError, en er mag dan niets bewaard worden.
    vervallen_bekend = de bewaarde lijst 'voorraad_vervallen'. Is die leeg, dan zijn 'voorraad' en
    'voorraad_vervallen' None (niet bewaren: anders komen vervallen artikelen in de voorraad).
    """
    regels = lees_regels(inhoud)
    orders = regels["ORDER"]
    calculatie = _calculatie_rijen(orders)
    alle_artikelen = artikelen(regels["ARTIKEL"])
    uit = {
        "orders": productieorders(orders),
        "orderhistorie": orderhistorie(orders),
        "assemblage": assemblage.calculatie_uit_rijen(calculatie),
        "assemblage_afgehandeld": assemblage.afgehandeld_uit_rijen(calculatie),
        "weekbezetting": weekbezetting(regels["BEWERKING"]),
        "geproduceerd": tijdregistratie(regels["UREN"]),
        "voorraad": None,
        "voorraad_vervallen": None,
        "inkoop": inkoop(regels["INKOOP"]),
        "uitbesteding": uitbesteding(regels["INKOOP"]),
    }
    if vervallen_bekend:
        uit["voorraad"], uit["voorraad_vervallen"] = splits_vervallen(alle_artikelen, vervallen_bekend)
    leeg = [naam for naam, lijst in uit.items() if lijst is not None and not lijst]
    if not alle_artikelen:
        leeg.append("artikelen")
    if leeg:
        raise ValueError(f"geen regels over voor: {', '.join(leeg)}")
    uit["gewijzigd"] = laatste_wijziging(regels["BEWERKING"])
    return uit


def waarschuwing_oud(gewijzigd, vandaag=None):
    """Tekst als de weekbezetting oud is, anders ''."""
    vandaag = vandaag or dt.date.today()
    if gewijzigd and (vandaag - gewijzigd).days <= OUD_NA_DAGEN:
        return ""
    wanneer = f"laatst gewijzigd op {gewijzigd:%d-%m-%Y}" if gewijzigd else "zonder wijzigingsdatum"
    return (f"LET OP: de weekbezetting is oud ({wanneer}). Druk in Bemet eerst op Verversen en "
            "maak het bestand opnieuw.")


# ---------------- Proefstand: vergelijken met de losse exports ----------------
# Per onderdeel: waaraan een regel te herkennen is. None = de hele regel vergelijken.
SLEUTELS = {
    "orders": ("ordernummer",),
    "weekbezetting": ("productienummer", "plaats"),
    "geproduceerd": None,
    "voorraad": ("artikelnummer",),
    "voorraad_vervallen": ("artikelnummer",),
    "orderhistorie": ("productienummer",),
    "inkoop": ("productienummer", "inkoopnummer", "omschrijving"),
    "uitbesteding": ("sleutel",),
    "assemblage": ("productienummer", "artikelnummer"),
    "assemblage_afgehandeld": ("productienummer", "artikelnummer"),
}


def _per_sleutel(regels, velden):
    """{(sleutel, volgnummer): regel}; gelijke sleutels tellen door."""
    uit, teller = {}, {}
    for r in regels:
        sleutel = tuple(str(r.get(v)) for v in (velden or sorted(r)))
        teller[sleutel] = teller.get(sleutel, 0) + 1
        uit[(sleutel, teller[sleutel])] = r
    return uit


def vergelijk(naam, oud, nieuw):
    """Alleen aantallen en veldnamen (geen klantnamen, prijzen of personeelsnamen)."""
    velden = SLEUTELS[naam]
    a, b = _per_sleutel(oud, velden), _per_sleutel(nieuw, velden)
    anders = {}
    gelijk = 0
    for sleutel in a.keys() & b.keys():
        verschil = [v for v in a[sleutel] if a[sleutel][v] != b[sleutel].get(v)]
        gelijk += not verschil
        for v in verschil:
            anders[v] = anders.get(v, 0) + 1
    tekst = (f"los {len(oud)}, APP_EXPORT {len(nieuw)}; gelijk {gelijk}, anders "
             f"{len(a.keys() & b.keys()) - gelijk}, alleen los {len(a.keys() - b.keys())}, "
             f"alleen APP_EXPORT {len(b.keys() - a.keys())}")
    if anders:
        tekst += " (verschil in: " + ", ".join(f"{v} {n}x" for v, n in sorted(anders.items())) + ")"
    return tekst
