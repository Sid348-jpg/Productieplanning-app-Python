# Leest de oude afkeurlijsten (Excel, één per machinegroep) en zet ze om
# naar regels voor de Supabase-tabel "afkeur_historie".
#
# Opbouw van de Excel (Blad1): regels 1-6 samenvatting (wordt overgeslagen),
# regel 7 de kolomkoppen, vanaf regel 8 één regel per order/run.
# Regels zonder artikelnummer zijn lege formuleregels en tellen niet mee.
import datetime as dt
import io
import re
from collections import Counter

from data.bewerkingsplaatsen import GROEP_NAMEN, groep_van

# ---------------------------------------------------------------------
# De vier lijsten en de machinegroep waar ze bij horen
# ---------------------------------------------------------------------
LIJSTEN = {
    "Sprints/CTX": "A",
    "EMAG": "B",
    "Hecs": "C",
    "Vertanding": "D",
}

# Stukje van de bestandsnaam -> lijst
LIJST_UIT_NAAM = [
    ("sprint", "Sprints/CTX"),
    ("ctx", "Sprints/CTX"),
    ("emag", "EMAG"),
    ("hec", "Hecs"),
    ("vertand", "Vertanding"),
]

# ---------------------------------------------------------------------
# Machinenamen uit de Excel -> (bewerkingsplaats, machine)
# Sleutel: hoofdletters, zonder spaties en streepjes (zie _machine_sleutel).
# machine = None: alleen de bewerkingsplaats is bekend.
# ---------------------------------------------------------------------
MACHINE_NAMEN = {
    # B - Eisele - Emag
    "EMAG": ("DR001", None),
    # C - Frezen (HEC3 = HEC500D 1 = FR005, HEC4 = HEC500D 2 = FR004)
    "HEC1": ("FR005", None),
    "HEC01": ("FR005", None),
    "HEC3": ("FR005", None),
    "HEC03": ("FR005", None),
    "HEC1(HEC3)": ("FR005", None),
    "HEC2": ("FR004", None),
    "HEC02": ("FR004", None),
    "HEC4": ("FR004", None),
    "HEC04": ("FR004", None),
    "H501": ("FR001", None),
    "H502": ("FR002", None),
    "H503": ("FR003", None),
    # D - Vertanden
    "P60": ("VT003", None),
    "P90": ("VT004", None),
    "P200": ("VT002", None),
    # A - Draaien
    "50": ("DR003", None),
    "501": ("DR003", None),
    "50/651": ("DR003", None),
    "651": ("DR004", None),
    "61": ("DR004", None),  # "6--1" = typfout voor 65-1
    "652": ("DR0042", "Sprint 65-2"),
    "653": ("DR0042", "Sprint 65-3"),
    "652/653": ("DR0042", None),
    "STAR1": ("DR0043", "Star SR38-1"),
    "STAR2": ("DR0043", "Star SR38-2"),
    "STAR": ("DR0043", None),
    "STAR1/2": ("DR0043", None),
    "CTX": ("DR005", None),
}

# "H50" zonder nummer: deze artikelen lopen op H50-1, de rest op H50-2
H50_1_ARTIKELEN = ("F.HS.KL", "F.DL.KL", "F.HS.GWM", "F.DL.GWM")

# ---------------------------------------------------------------------
# Oorzaakkolommen in de Excel -> oorzaak in de app (per machinegroep)
# ---------------------------------------------------------------------
OORZAAK_KOLOMMEN = {
    "instellen machine": "Instellen machine",
    "makering (afkeur tijdens productie)": "Markering",
    "markering (afkeur tijdens productie)": "Markering",
    "ger. breuk": "Ger. Breuk",
    "persoonlijk fout": "Operator fout",
    "trilling pakkingsvlak": "Trilling pakkingsvlak",
    "trilling motoraansl.": "Trilling motoraansl.",
    "gietgal": "Gietgal",
    "grijze plekjes pakkingsvlak": "Grijze plekjes pakkingsvlak",
    "olieplug vlek": "Olieplug vlek",
    "deuk gietwerk": "Deuk gietwerk",
    "punt lekkage": "Punt Lekkage",
}
# Bij Frezen (C) heet "Persoonlijk fout" in de app nog zo
OORZAAK_PER_GROEP = {"C": {"Operator fout": "Persoonlijk fout"}}

ONBEKEND = "Onbekend"

# Na zoveel regels achter elkaar zonder artikelnummer stoppen we met lezen
# (de bestanden hebben tot een miljoen lege formuleregels).
MAX_LEGE_REGELS = 5000


def lijst_uit_bestandsnaam(naam):
    """'AfkeurLijst_EMAG.xlsx' -> 'EMAG'; onbekend -> None."""
    naam = str(naam or "").lower()
    for stukje, lijst in LIJST_UIT_NAAM:
        if stukje in naam:
            return lijst
    return None


def _machine_sleutel(tekst):
    return re.sub(r"[\s\-]", "", str(tekst).upper())


def machine_van(tekst, artikelnummer=""):
    """
    Machine uit de Excel omzetten.
    Geeft (bewerkingsplaats, machine), of (None, None) als de machine leeg
    of onbekend is.
    """
    if tekst is None or str(tekst).strip() == "":
        return None, None
    sleutel = _machine_sleutel(tekst)
    if sleutel == "H50":
        artikel = str(artikelnummer or "").upper()
        return ("FR001", None) if artikel.startswith(H50_1_ARTIKELEN) else ("FR002", None)
    return MACHINE_NAMEN.get(sleutel, (None, None))


# Artikelnummers met een typfout in de oude afkeurlijsten, nagekeken door de
# planner (december 2026): fout -> goed (zoals in LM_MAT).
ARTIKEL_CORRECTIES = {
    "F.TWA96.04.SL20CH": "F.TW96.04.SL20CH",
    "H.HS.HKK120.01.GR03": "F.HS.HKK120.01.GR03",
    "F.TWA28.05.SL06": "F.TWA28.05.SL06IH",
    "F.AS25.25.SL06": "F.AS25.25.SL05",
    "F.WM34.34.02SL06": "F.WM34.02SL06",
    "F.TWA86.01.SL20CH": "F.TW86.01.SL20CH",
    "F.KWL08B.Z20.D25.B25.M8": "F.KWL08B.Z20.D25.B28.M8",
    "F.BS7.02.SL14ZE": "F.BS7.02.SL14EZ",
    "F.KWL10B.Z15.ZK": "F.KWL10B.Z16.ZK",
    "F.AS28.18.SL6": "F.AS28.18.SL06",
    "F.WW51.01.NF2": "F.WW51.01.NF02",
}


# Artikelen zonder kostprijs waarvoor geen melding nodig is (bijv. testproducten),
# besloten door de planner. Ze tellen gewoon als EUR 0,00.
GEEN_MELDING_ZONDER_PRIJS = {"F.WW76.01.NF03_GWK_VDL_Tes"}


def melden_zonder_prijs(artikelnummer):
    """False voor artikelen in GEEN_MELDING_ZONDER_PRIJS (schrijfverschillen tellen niet)."""
    sleutel = artikel_sleutel(artikelnummer)
    return sleutel not in {artikel_sleutel(a) for a in GEEN_MELDING_ZONDER_PRIJS}


def artikel_van(tekst):
    """
    Typfouten in het artikelnummer herstellen: spaties, komma, kleine letter,
    punt, en de nagekeken nummers uit ARTIKEL_CORRECTIES.
    """
    artikel = str(tekst or "").strip().replace(",", ".")
    if artikel[:1].islower():
        artikel = artikel[:1].upper() + artikel[1:]
    # "FWW46.03.NF02" -> "F.WW46.03.NF02"
    if re.match(r"^[FPE][A-Z]{2}", artikel):
        artikel = artikel[0] + "." + artikel[1:]
    return ARTIKEL_CORRECTIES.get(artikel, artikel)


def datum_van(waarde, jaar):
    """
    Datum uit de Excel, altijd in het gekozen jaar.
    Geeft (datum of None, correctie-tekst of '').
    """
    if waarde is None or str(waarde).strip() == "":
        return None, ""
    if isinstance(waarde, dt.datetime):
        waarde = waarde.date()
    if isinstance(waarde, dt.date):
        if waarde.year < 1950:
            return None, f"datum {waarde.strftime('%d-%m-%Y')} onbruikbaar"
        if waarde.year != jaar:
            return waarde.replace(year=jaar), f"jaar {waarde.year} -> {jaar}"
        return waarde, ""
    # Getypte tekst, zoals '8-4-20216', '24=4-2026' of '25-62026'
    tekst = str(waarde).strip()
    delen = re.findall(r"\d+", tekst)
    try:
        dag = int(delen[0])
        maand_deel = delen[1]
        maand = int(maand_deel if len(maand_deel) <= 2 else maand_deel[:-4])
        return dt.date(jaar, maand, dag), f"datum '{tekst}' -> {dag}-{maand}-{jaar}"
    except (IndexError, ValueError):
        return None, f"datum '{tekst}' onleesbaar"


def _getal(waarde):
    """Getal uit een cel; tekst of leeg -> None."""
    if isinstance(waarde, bool):
        return None
    if isinstance(waarde, (int, float)):
        return waarde
    try:
        return float(str(waarde).strip().replace(",", "."))
    except ValueError:
        return None


def _tekst(waarde):
    return str(waarde).strip() if waarde is not None and str(waarde).strip() else None


def oorzaak_in_app(kolomnaam, groep):
    """Naam van een oorzaakkolom -> oorzaak zoals in de app (of None als het geen oorzaak is)."""
    oorzaak = OORZAAK_KOLOMMEN.get(str(kolomnaam or "").strip().lower())
    if oorzaak is None:
        return None
    return OORZAAK_PER_GROEP.get(groep, {}).get(oorzaak, oorzaak)


def maak_regel(waarden, lijst, jaar, bron_regel=None, bestandsnaam=None):
    """
    Eén Excelregel omzetten.
    waarden = dict met: artikelnummer, omschrijving, datum, aantal_geproduceerd,
              afkeur_totaal, machine, ingevoerd_door, probleem,
              oorzaken (lijst van (oorzaak in de app, celwaarde)).
    """
    lijst_groep = LIJSTEN[lijst]
    correcties = []

    artikel_ruw = str(waarden.get("artikelnummer") or "").strip()
    artikel = artikel_van(artikel_ruw)
    if artikel != artikel_ruw:
        correcties.append(f"artikelnummer '{artikel_ruw}' -> '{artikel}'")

    datum, tekst = datum_van(waarden.get("datum"), jaar)
    if tekst:
        correcties.append(tekst)

    machine_excel = _tekst(waarden.get("machine"))
    plaats, machine = machine_van(machine_excel, artikel)
    if machine_excel and plaats is None:
        correcties.append(f"machine '{machine_excel}' onbekend")
    elif not machine_excel and lijst == "Hecs":
        # Hecs zonder machine: zelfde regel als "H50" zonder nummer
        plaats, machine = machine_van("H50", artikel)
        correcties.append(f"geen machine -> {'H50-1' if plaats == 'FR001' else 'H50-2'}")
    # De groep volgt uit de machine; zonder machine de groep van de lijst
    groep = groep_van(plaats) if plaats else lijst_groep
    if not machine and plaats:
        # Bewerkingsplaats met één machine: de machine is de plaats zelf
        machine = plaats if plaats not in ("DR0042", "DR0043") else None

    # Oorzaken optellen per oorzaak in de app
    per_oorzaak = Counter()
    tekst_oorzaak = None
    for oorzaak, cel in waarden.get("oorzaken", []):
        oorzaak = OORZAAK_PER_GROEP.get(groep, {}).get(oorzaak, oorzaak)
        getal = _getal(cel)
        if getal:
            per_oorzaak[oorzaak] += int(round(getal))
        elif isinstance(cel, str) and cel.strip():
            tekst_oorzaak = cel.strip()

    som_oorzaken = sum(per_oorzaak.values())
    totaal = _getal(waarden.get("afkeur_totaal"))
    totaal = int(round(totaal)) if totaal else 0
    if som_oorzaken > totaal:
        correcties.append(f"afkeur totaal {totaal} -> {som_oorzaken} (som van de oorzaken)")
        totaal = som_oorzaken
    elif som_oorzaken < totaal:
        rest = totaal - som_oorzaken
        # Staat er tekst als 'NIET GEMETEN' in een oorzaakcel, dan is dat de oorzaak
        rest_oorzaak = tekst_oorzaak.capitalize() if tekst_oorzaak else ONBEKEND
        per_oorzaak[rest_oorzaak] += rest
        correcties.append(f"{rest} afkeur zonder oorzaak -> '{rest_oorzaak}'")

    geproduceerd = _getal(waarden.get("aantal_geproduceerd"))
    geproduceerd = int(round(geproduceerd)) if geproduceerd else 0

    return {
        "lijst": lijst,
        "bronbestand": bestandsnaam,
        "bron_regel": bron_regel,
        "artikelnummer": artikel,
        "omschrijving": _tekst(waarden.get("omschrijving")),
        "datum": datum.isoformat() if datum else None,
        "machinegroep": GROEP_NAMEN.get(groep, ""),
        "bewerkingsplaats": plaats,
        "machine": machine,
        "machine_in_excel": machine_excel,
        "aantal_geproduceerd": geproduceerd,
        "aantal_goed": geproduceerd - totaal,
        "totaal_afkeur": totaal,
        "afkeur_regels": [{"oorzaak": o, "aantal": a} for o, a in per_oorzaak.items() if a],
        "ingevoerd_door": _tekst(waarden.get("ingevoerd_door")),
        "probleem": _tekst(waarden.get("probleem")),
        "correcties": "; ".join(correcties) or None,
    }


def _kolom(kop, *namen):
    """Eerste kolom waarvan de kop (zonder spaties eromheen, kleine letters) begint met een van de namen."""
    for i, h in enumerate(kop):
        h = str(h or "").strip().lower()
        if any(h.startswith(n) for n in namen):
            return i
    return None


def lees_afkeurlijst(inhoud, lijst, jaar=None, bestandsnaam=None):
    """
    Leest een afkeurlijst (bytes van een .xlsx).
    jaar = None: het jaar dat het vaakst voorkomt in de datums.
    Geeft (regels, jaar).
    """
    import openpyxl

    if lijst not in LIJSTEN:
        raise ValueError(f"Onbekende lijst: {lijst}")

    boek = openpyxl.load_workbook(io.BytesIO(inhoud), data_only=True, read_only=True)
    blad = boek["Blad1"] if "Blad1" in boek.sheetnames else boek.worksheets[0]

    # Kopregel zoeken (de regel met 'artikelnummer' in de eerste kolom)
    rijen = blad.iter_rows(values_only=True)
    kop = None
    kop_regel = 0
    for nummer, rij in enumerate(rijen, start=1):
        if rij and str(rij[0] or "").strip().lower().startswith("artikelnummer"):
            kop, kop_regel = list(rij), nummer
            break
        if nummer > 30:
            break
    if kop is None:
        boek.close()
        raise ValueError(
            "Dit lijkt geen afkeurlijst: geen kopregel met 'artikelnummer' gevonden."
        )

    i_datum = _kolom(kop, "datum")
    i_aantal = _kolom(kop, "aantal geproduceerd")
    i_totaal = _kolom(kop, "afkeur totaal")
    i_procent = _kolom(kop, "percentage afkeur")
    i_door = _kolom(kop, "ingevoerd door")
    i_probleem = _kolom(kop, "probleem")
    ontbreekt = [
        naam for naam, i in [
            ("datum", i_datum), ("aantal geproduceerd", i_aantal),
            ("afkeur totaal", i_totaal), ("percentage afkeur", i_procent),
        ] if i is None
    ]
    # 'machine' komt na 'percentage afkeur'; 'Instellen machine' ervoor
    i_machine = next(
        (i for i, h in enumerate(kop) if str(h or "").strip().lower() == "machine"), None
    )
    if i_machine is None:
        ontbreekt.append("machine")
    if ontbreekt:
        boek.close()
        raise ValueError(
            f"Dit lijkt geen afkeurlijst: kolommen niet gevonden ({', '.join(ontbreekt)})."
        )

    groep = LIJSTEN[lijst]
    oorzaak_kolommen = []
    onbekende_kolommen = []
    for i in range(i_datum + 1, i_procent):
        oorzaak = oorzaak_in_app(kop[i], groep)
        if oorzaak:
            oorzaak_kolommen.append((i, oorzaak))
        elif kop[i]:
            onbekende_kolommen.append(str(kop[i]).strip())
    if onbekende_kolommen:
        boek.close()
        raise ValueError(
            "Onbekende oorzaakkolommen in de afkeurlijst: "
            f"{', '.join(onbekende_kolommen)}. Laat deze eerst toevoegen in de app."
        )

    def cel(rij, i):
        return rij[i] if i is not None and i < len(rij) else None

    ruw = []
    leeg_achter_elkaar = 0
    for nummer, rij in enumerate(rijen, start=kop_regel + 1):
        if not rij or not str(rij[0] or "").strip():
            leeg_achter_elkaar += 1
            if leeg_achter_elkaar >= MAX_LEGE_REGELS:
                break
            continue
        leeg_achter_elkaar = 0
        ruw.append((nummer, {
            "artikelnummer": rij[0],
            "omschrijving": cel(rij, 1),
            "datum": cel(rij, i_datum),
            "aantal_geproduceerd": cel(rij, i_aantal),
            "afkeur_totaal": cel(rij, i_totaal),
            "machine": cel(rij, i_machine),
            "ingevoerd_door": cel(rij, i_door),
            "probleem": cel(rij, i_probleem),
            "oorzaken": [(oorzaak, cel(rij, i)) for i, oorzaak in oorzaak_kolommen],
        }))
    boek.close()

    if jaar is None:
        jaren = Counter(
            w["datum"].year for _, w in ruw
            if isinstance(w["datum"], (dt.date, dt.datetime)) and w["datum"].year > 1950
        )
        jaar = jaren.most_common(1)[0][0] if jaren else dt.date.today().year

    regels = [maak_regel(w, lijst, jaar, nummer, bestandsnaam) for nummer, w in ruw]
    return regels, jaar


def samenvatting(regels):
    """Getallen voor de melding vóór het importeren."""
    datums = sorted(r["datum"] for r in regels if r["datum"])
    return {
        "regels": len(regels),
        "geproduceerd": sum(r["aantal_geproduceerd"] for r in regels),
        "afkeur": sum(r["totaal_afkeur"] for r in regels),
        "van": datums[0] if datums else None,
        "tot": datums[-1] if datums else None,
        "zonder_datum": sum(1 for r in regels if not r["datum"]),
        "zonder_machine": sum(1 for r in regels if not r["bewerkingsplaats"]),
        "met_correctie": sum(1 for r in regels if r["correcties"]),
    }


# ---------------------------------------------------------------------
# Opslaan in Supabase (tabel afkeur_historie)
# ---------------------------------------------------------------------
STUK = 500


def aantal_per_lijst(supabase):
    """Hoeveel regels er per lijst in de tabel staan."""
    uitkomst = {}
    for lijst in LIJSTEN:
        antwoord = (
            supabase.table("afkeur_historie")
            .select("id", count="exact")
            .eq("lijst", lijst)
            .limit(1)
            .execute()
        )
        uitkomst[lijst] = antwoord.count or 0
    return uitkomst


def bewaar_afkeur_historie(supabase, lijst, regels):
    """
    Vervangt alle regels van deze lijst door de nieuwe regels.
    (De Excel is een jaarlijst die steeds aangevuld wordt.)
    """
    supabase.table("afkeur_historie").delete().eq("lijst", lijst).execute()
    for begin in range(0, len(regels), STUK):
        supabase.table("afkeur_historie").insert(regels[begin:begin + STUK]).execute()
    return len(regels)


# ---------------------------------------------------------------------
# Tonen op de Afkeur-pagina
# ---------------------------------------------------------------------
def laad_afkeur_historie(supabase):
    """Alle regels uit afkeur_historie (leeg als de tabel er niet is of niet leesbaar is)."""
    try:
        return (
            supabase.table("afkeur_historie")
            .select("*")
            .order("datum")
            .execute()
            .data
            or []
        )
    except Exception:
        return []


def historie_als_registraties(rijen):
    """
    Zet regels uit afkeur_historie om naar dezelfde vorm als afkeur_registraties,
    zodat de Afkeur-pagina ze met dezelfde tabel kan tonen.
    Elke Excelregel is een eigen regel in de tabel (sleutel), met
    'Excel <datum>' in plaats van een productieordernummer.
    """
    uitkomst = []
    for r in rijen:
        datum = r.get("datum")
        if datum:
            jaar, maand, dag = str(datum)[:10].split("-")
            label = f"Excel {dag}-{maand}-{jaar}"
        else:
            label = "Excel (geen datum)"
        uitkomst.append({
            "sleutel": f"excel-{r.get('lijst')}-{r.get('bron_regel')}",
            "sorteer": str(datum or "9999"),
            "productieordernr": label,
            "artikelnummer": r.get("artikelnummer"),
            "machinegroep": r.get("machinegroep"),
            "machine": r.get("machine") or r.get("bewerkingsplaats") or "",
            "operator": r.get("ingevoerd_door"),
            "aantal_goed": r.get("aantal_goed") or 0,
            "totaal_afkeur": r.get("totaal_afkeur") or 0,
            "afkeur_regels": r.get("afkeur_regels") or [],
            "meetrapporten": [],
            "gereed": False,
        })
    return uitkomst


def artikel_sleutel(artikelnummer):
    """
    Artikelnummer om te vergelijken: hoofdletters, zonder punten, spaties,
    streepjes en andere tekens. Zo vindt F.VB10.01.SL01 ook 'f.vb10.01 sl01'.
    """
    return re.sub(r"[^A-Z0-9]", "", str(artikelnummer or "").upper())


def kostprijs_per_artikel(voorraad):
    """Kostprijs per artikel_sleutel uit de voorraadlijst (LM_MAT); alleen prijzen boven 0."""
    prijzen = {}
    for artikel in voorraad or []:
        try:
            prijs = float(artikel.get("kostprijs") or 0)
        except (TypeError, ValueError, AttributeError):
            continue
        sleutel = artikel_sleutel(artikel.get("artikelnummer"))
        if sleutel and prijs > 0 and sleutel not in prijzen:
            prijzen[sleutel] = prijs
    return prijzen


def samen_met_app(registraties, historie):
    """
    App en Excel samen, zonder dubbeltelling: de Excelregels tellen tot de dag
    waarop de eerste gereedmelding in de app is gedaan (die dag zelf niet meer).
    Excelregels zonder datum tellen altijd mee. Geeft (regels, startdatum app).
    """
    datums = sorted(str(r.get("aangemaakt_op"))[:10] for r in registraties if r.get("aangemaakt_op"))
    start_app = datums[0] if datums else None
    excel = [
        r for r in historie
        if not r.get("datum") or start_app is None or str(r["datum"])[:10] < start_app
    ]
    # Op datum sorteren, zodat app en Excel per machine op tijd door elkaar staan
    app = [
        {**r, "sorteer": f"{str(r.get('aangemaakt_op') or '9999')[:10]} {r.get('productieordernr') or ''}"}
        for r in registraties
    ]
    return app + historie_als_registraties(excel), start_app
