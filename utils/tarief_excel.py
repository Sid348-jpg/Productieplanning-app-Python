# Excel voor de pagina Machine-uurtarieven: downloaden en weer inlezen.
# Alleen rekenwerk, geen database en geen Streamlit: zo is alles met tests te controleren.
#
# - excel_bestand(data): Excel (bytes) met alle invoer, één tabblad per onderdeel.
# - lees_excel(inhoud): leest zo'n Excel weer in (alleen de tabbladen die erin staan).
# - samenvoegen(huidig, nieuw, vervangen): vult de huidige gegevens aan met de Excel.
#   Lege vakjes in Excel wissen niets. Een waarde die al anders ingevuld is, is een
#   'conflict': die wordt alleen vervangen met vervangen=True (na akkoord van de gebruiker).
# Zie Rules/machine-hourly-rate.md voor de regels.
import io

import pandas as pd

from data.bewerkingsplaatsen import BEWERKINGSPLAATSEN, GROEP_NAMEN, juiste_plaats, volgorde_van
from utils.opmaak import getal_nl
from utils.overhead import INDIRECT_PERSONEEL_VELDEN, VERDELINGEN
from utils.tarief import (
    ALGEMENE_VELDEN,
    MACHINE_VELDEN,
    OVERHEAD_METHODES,
    OVERHEAD_VELDEN,
    PERSONEEL_VELDEN,
    WINST_VELDEN,
)

BLAD_UITLEG = "Uitleg"
BLAD_ALGEMEEN = "Algemeen"
BLAD_PERSONEEL = "Personeel"
BLAD_KOSTEN = "Overhead kosten"
BLAD_AFDELINGEN = "Overhead afdelingen"
BLAD_MEDEWERKERS = "Overhead medewerkers"
BLAD_MACHINES = "Bewerkingsplaatsen"

# Regels in het tabblad Algemeen: (onderdeel, veld, tekst in Excel)
METHODE_TEKST = "Overhead-methode (procent / bedrag / beide)"
VERKOOP_TEKST = "Verkooptarief tonen (ja / nee)"
MATERIAAL_TEKST = "Inkoopwaarde materiaal per jaar (€)"
ALGEMEEN_REGELS = (
    [("algemeen", v, f"{l} ({e})") for v, l, e in ALGEMENE_VELDEN + OVERHEAD_VELDEN]
    + [("algemeen", "overhead_methode", METHODE_TEKST)]
    + [("algemeen", "verkooptarief_tonen", VERKOOP_TEKST)]
    + [("algemeen", v, f"{l} ({e})") for v, l, e in WINST_VELDEN]
    + [("overhead", "materiaal_per_jaar", MATERIAAL_TEKST)]
)


def kop(label, eenheid):
    """Kolomkop zoals in de app, bijv. 'Aanschafprijs (€)'."""
    return f"{label} ({eenheid})"


# Kolommen per tabblad: (veld, kop, soort) met soort 'tekst', 'getal', 'groep' of 'verdeling'
PERSONEEL_KOLOMMEN = [
    ("naam", "Naam of personeelsnummer", "tekst"),
    ("groep", "Machinegroep (A-E of leeg)", "groep"),
] + [(v, kop(l, e), "getal") for v, l, e in PERSONEEL_VELDEN]
KOSTEN_KOLOMMEN = [
    ("categorie", "Categorie", "tekst"),
    ("post", "Kostenpost", "tekst"),
    ("bedrag_per_jaar", "Bedrag per jaar (€)", "getal"),
    ("verdeling", "Verdeling (Machine-uren / Materiaal)", "verdeling"),
]
AFDELINGEN_KOLOMMEN = [
    ("afdeling", "Afdeling", "tekst"),
    ("bedrag_per_jaar", "Loonkosten per jaar (€, optioneel)", "getal"),
    ("verdeling", "Verdeling (Machine-uren / Materiaal)", "verdeling"),
]
MEDEWERKERS_KOLOMMEN = [
    ("naam", "Naam of personeelsnummer", "tekst"),
    ("afdeling", "Afdeling", "tekst"),
] + [(v, kop(l, e), "getal") for v, l, e in INDIRECT_PERSONEEL_VELDEN]
MACHINE_KOLOMMEN = [(v, kop(l, e), "getal") for v, l, e in MACHINE_VELDEN]

# Lijsten in de gegevens: (tabblad, plek in de gegevens, kolommen, sleutelveld)
LIJSTEN = [
    (BLAD_PERSONEEL, ("personeel",), PERSONEEL_KOLOMMEN, "naam"),
    (BLAD_KOSTEN, ("overhead", "kosten"), KOSTEN_KOLOMMEN, "post"),
    (BLAD_AFDELINGEN, ("overhead", "afdelingen"), AFDELINGEN_KOLOMMEN, "afdeling"),
    (BLAD_MEDEWERKERS, ("overhead", "medewerkers"), MEDEWERKERS_KOLOMMEN, "naam"),
]

UITLEG = [
    "Excel voor de pagina Machine-uurtarieven.",
    "Vul de tabbladen in en upload het bestand weer op de pagina.",
    "Lege vakjes worden niet gebruikt: ze wissen niets wat al op de pagina staat.",
    "Nieuwe regels (medewerkers, kostenposten, afdelingen) worden toegevoegd.",
    "Staat er al een andere waarde, dan vraagt de app eerst om akkoord voor vervangen.",
    "Regels worden herkend aan de naam, kostenpost, afdeling of bewerkingsplaats.",
    "Verander de namen van de tabbladen en de kolomkoppen niet.",
    "Een tabblad dat je weghaalt, wordt bij het inlezen overgeslagen.",
    "Pas na 'Opslaan' op de pagina worden de gegevens bewaard.",
    "Let op: dit bestand bevat salarissen; deel het alleen met de afgesproken mensen.",
]


def leeg(waarde):
    """True bij None, '' of NaN."""
    if waarde is None:
        return True
    if isinstance(waarde, float) and waarde != waarde:
        return True
    return isinstance(waarde, str) and not waarde.strip()


def groep_tekst(groep):
    return f"{groep} - {GROEP_NAMEN[groep]}" if groep in GROEP_NAMEN else ""


def _schrijf_blad(schrijver, naam, df):
    df.to_excel(schrijver, sheet_name=naam, index=False)
    blad = schrijver.sheets[naam]
    blad.freeze_panes(1, 1)
    for i, kolom in enumerate(df.columns):
        breedte = max([len(str(kolom))] + [len(str(w)) for w in df[kolom].head(200)])
        blad.set_column(i, i, min(max(breedte + 2, 10), 60))


def _plek(data, pad):
    for stap in pad[:-1]:
        data = data.get(stap) or {}
    return data.get(pad[-1]) or []


def excel_bestand(data):
    """Excel (bytes) met alle invoer van de pagina; data zoals in finance_gegevens."""
    algemeen = data.get("algemeen") or {}
    overhead = data.get("overhead") or {}
    machines = data.get("machines") or {}

    algemeen_rijen = []
    for onderdeel, veld, tekst in ALGEMEEN_REGELS:
        bron = algemeen if onderdeel == "algemeen" else overhead
        waarde = bron.get(veld)
        if veld == "overhead_methode":
            waarde = waarde if waarde in OVERHEAD_METHODES else "procent"
        elif veld == "verkooptarief_tonen":
            waarde = "ja" if waarde else "nee"
        algemeen_rijen.append({"Gegeven": tekst, "Waarde": None if leeg(waarde) else waarde})

    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="xlsxwriter") as schrijver:
        _schrijf_blad(schrijver, BLAD_UITLEG, pd.DataFrame({"Uitleg": UITLEG}))
        _schrijf_blad(schrijver, BLAD_ALGEMEEN, pd.DataFrame(algemeen_rijen))
        for blad, pad, kolommen, _ in LIJSTEN:
            rijen = []
            for regel in _plek(data, pad):
                rij = {}
                for veld, koptekst, soort in kolommen:
                    waarde = regel.get(veld)
                    if soort == "groep":
                        waarde = groep_tekst(waarde)
                    elif soort == "verdeling":
                        waarde = VERDELINGEN.get(waarde, VERDELINGEN["machine"])
                    rij[koptekst] = None if leeg(waarde) else waarde
                rijen.append(rij)
            _schrijf_blad(
                schrijver, blad, pd.DataFrame(rijen, columns=[k for _, k, _ in kolommen])
            )
        machine_rijen = []
        for b in sorted(BEWERKINGSPLAATSEN, key=lambda b: volgorde_van(b["plaats"])):
            bewaard = machines.get(b["plaats"]) or {}
            rij = {
                "Plaats": b["plaats"],
                "Omschrijving": b["omschrijving"],
                "Machinegroep": groep_tekst(b["groep"]) or "Zonder groep",
                "WeekCapa (uur/week)": b["week_capa"],
            }
            for veld, koptekst, _ in MACHINE_KOLOMMEN:
                rij[koptekst] = None if leeg(bewaard.get(veld)) else bewaard.get(veld)
            machine_rijen.append(rij)
        _schrijf_blad(schrijver, BLAD_MACHINES, pd.DataFrame(machine_rijen))
    return buffer.getvalue()


# ---------------- Inlezen ----------------
def _getal(waarde):
    """Getal uit een Excel-vakje; ook tekst als '1.234,50' of '12%'. Fout -> ValueError."""
    if isinstance(waarde, bool):
        raise ValueError
    if isinstance(waarde, (int, float)):
        return float(waarde)
    tekst = str(waarde).strip().replace("€", "").replace("%", "").replace(" ", "")
    if "," in tekst:
        tekst = tekst.replace(".", "").replace(",", ".")
    return float(tekst)


def _tekst(waarde):
    if isinstance(waarde, float) and waarde.is_integer():
        waarde = int(waarde)
    return str(waarde).strip()


def _groep(waarde):
    """'A', 'a', 'A - Draaien' -> 'A'; 'Zonder groep' -> ''. Onbekend -> ValueError."""
    tekst = _tekst(waarde)
    code = tekst.split("-")[0].strip().upper()
    if code in GROEP_NAMEN:
        return code
    if tekst.lower() == "zonder groep":
        return ""
    raise ValueError


def _verdeling(waarde):
    tekst = _tekst(waarde).lower()
    for code, label in VERDELINGEN.items():
        if tekst in (code, label.lower()):
            return code
    raise ValueError


def _methode(waarde):
    tekst = _tekst(waarde).lower()
    for code, label in OVERHEAD_METHODES.items():
        if tekst in (code, label.lower()):
            return code
    raise ValueError


def _ja_nee(waarde):
    tekst = _tekst(waarde).lower()
    if tekst in ("ja", "j", "1", "true", "waar", "aan"):
        return True
    if tekst in ("nee", "n", "0", "false", "onwaar", "uit"):
        return False
    raise ValueError


OMZETTEN = {"tekst": _tekst, "getal": _getal, "groep": _groep, "verdeling": _verdeling}


def _norm(tekst):
    return " ".join(str(tekst).split()).lower()


def _kolom_van(df, koptekst):
    """De kolomnaam in df die bij de kop hoort (hoofdletters en spaties maken niet uit)."""
    for kolom in df.columns:
        if _norm(kolom) == _norm(koptekst):
            return kolom
    return None


def _lees_lijst(df, blad, kolommen, sleutel, meldingen):
    regels = []
    for nummer, rij in enumerate(df.to_dict("records"), start=2):
        regel = {}
        for veld, koptekst, soort in kolommen:
            kolom = _kolom_van(df, koptekst)
            if kolom is None or leeg(rij.get(kolom)):
                continue
            try:
                regel[veld] = OMZETTEN[soort](rij[kolom])
            except (TypeError, ValueError):
                meldingen.append(
                    f"{blad}, rij {nummer}: '{rij[kolom]}' bij '{koptekst}' is niet goed "
                    "en is overgeslagen."
                )
        if leeg(regel.get(sleutel)):
            if regel:
                meldingen.append(f"{blad}, rij {nummer}: geen naam ingevuld, rij overgeslagen.")
            continue
        regels.append(regel)
    return regels


def lees_excel(inhoud):
    """Leest een Excel van excel_bestand weer in.

    Geeft (nieuw, meldingen): nieuw bevat alleen de onderdelen waarvan het tabblad in de
    Excel staat, in dezelfde vorm als de opgeslagen gegevens. Lege vakjes ontbreken.
    """
    bladen = pd.read_excel(io.BytesIO(inhoud), sheet_name=None, dtype=object)
    bladen = {_norm(naam): df for naam, df in bladen.items()}
    nieuw = {}
    meldingen = []

    df = bladen.get(_norm(BLAD_ALGEMEEN))
    if df is not None:
        gegeven, waarde_kolom = _kolom_van(df, "Gegeven"), _kolom_van(df, "Waarde")
        per_tekst = {_norm(t): (o, v) for o, v, t in ALGEMEEN_REGELS}
        if gegeven is None or waarde_kolom is None:
            meldingen.append(f"{BLAD_ALGEMEEN}: kolommen 'Gegeven' en 'Waarde' niet gevonden.")
        else:
            for rij in df.to_dict("records"):
                if leeg(rij.get(gegeven)) or leeg(rij.get(waarde_kolom)):
                    continue
                sleutel = per_tekst.get(_norm(rij[gegeven]))
                if sleutel is None:
                    meldingen.append(f"{BLAD_ALGEMEEN}: '{rij[gegeven]}' is onbekend.")
                    continue
                onderdeel, veld = sleutel
                omzetten = {"overhead_methode": _methode, "verkooptarief_tonen": _ja_nee}
                try:
                    waarde = omzetten.get(veld, _getal)(rij[waarde_kolom])
                except (TypeError, ValueError):
                    meldingen.append(
                        f"{BLAD_ALGEMEEN}: '{rij[waarde_kolom]}' bij '{rij[gegeven]}' is niet "
                        "goed en is overgeslagen."
                    )
                    continue
                nieuw.setdefault(onderdeel, {})[veld] = waarde

    for blad, pad, kolommen, sleutel in LIJSTEN:
        df = bladen.get(_norm(blad))
        if df is None:
            continue
        regels = _lees_lijst(df, blad, kolommen, sleutel, meldingen)
        doel = nieuw
        for stap in pad[:-1]:
            doel = doel.setdefault(stap, {})
        doel[pad[-1]] = regels

    df = bladen.get(_norm(BLAD_MACHINES))
    if df is not None:
        plaats_kolom = _kolom_van(df, "Plaats")
        bekend = {b["plaats"] for b in BEWERKINGSPLAATSEN}
        machines = {}
        if plaats_kolom is None:
            meldingen.append(f"{BLAD_MACHINES}: kolom 'Plaats' niet gevonden.")
        else:
            for regel in _lees_lijst(
                df, BLAD_MACHINES, [("plaats", "Plaats", "tekst")] + MACHINE_KOLOMMEN,
                "plaats", meldingen,
            ):
                plaats = juiste_plaats(regel.pop("plaats").upper())
                if plaats not in bekend:
                    meldingen.append(f"{BLAD_MACHINES}: '{plaats}' is onbekend, overgeslagen.")
                    continue
                if regel:
                    machines.setdefault(plaats, {}).update(regel)
        nieuw["machines"] = machines
    return nieuw, meldingen


# ---------------- Samenvoegen ----------------
def _gelijk(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return round(float(a), 6) == round(float(b), 6)
    if isinstance(a, str) and isinstance(b, str):
        return a.strip().lower() == b.strip().lower()
    return a == b


def _vul_aan(oud, nieuw, onderdeel, regel, labels, conflicten, vervangen):
    """Vult de dict oud aan met nieuw. Andere waarden -> conflict (vervangen indien gevraagd)."""
    uitkomst = dict(oud)
    for veld, waarde in nieuw.items():
        if leeg(waarde):
            continue
        huidig = oud.get(veld)
        if leeg(huidig):
            uitkomst[veld] = waarde
        elif not _gelijk(huidig, waarde):
            conflicten.append(
                {
                    "onderdeel": onderdeel,
                    "regel": regel,
                    "veld": labels.get(veld, veld),
                    "nu": huidig,
                    "excel": waarde,
                }
            )
            if vervangen:
                uitkomst[veld] = waarde
    return uitkomst


def _sleutel(waarde):
    return _norm(waarde) if not leeg(waarde) else ""


def samenvoegen(huidig, nieuw, vervangen=False):
    """Vult de huidige gegevens aan met wat uit de Excel komt (zie lees_excel).

    Geeft (uitkomst, conflicten, toegevoegd). conflicten = lijst met
    {onderdeel, regel, veld, nu, excel}: waarden die al anders ingevuld zijn. Die worden
    alleen vervangen met vervangen=True. toegevoegd = aantal nieuwe regels.
    """
    uitkomst = {
        "algemeen": dict(huidig.get("algemeen") or {}),
        "personeel": [dict(p) for p in huidig.get("personeel") or []],
        "overhead": dict(huidig.get("overhead") or {}),
        "machines": {p: dict(w) for p, w in (huidig.get("machines") or {}).items()},
    }
    for deel in ("kosten", "afdelingen", "medewerkers"):
        uitkomst["overhead"][deel] = [dict(r) for r in uitkomst["overhead"].get(deel) or []]
    conflicten = []
    toegevoegd = 0

    algemeen_labels = {v: t for _, v, t in ALGEMEEN_REGELS}
    uitkomst["algemeen"] = _vul_aan(
        uitkomst["algemeen"], nieuw.get("algemeen") or {}, BLAD_ALGEMEEN, "-",
        algemeen_labels, conflicten, vervangen,
    )
    nieuw_overhead = nieuw.get("overhead") or {}
    if not leeg(nieuw_overhead.get("materiaal_per_jaar")):
        uitkomst["overhead"] = _vul_aan(
            uitkomst["overhead"], {"materiaal_per_jaar": nieuw_overhead["materiaal_per_jaar"]},
            BLAD_ALGEMEEN, "-", algemeen_labels, conflicten, vervangen,
        )

    for blad, pad, kolommen, sleutel in LIJSTEN:
        nieuwe_regels = _plek(nieuw, pad)
        if not nieuwe_regels:
            continue
        doel = uitkomst
        for stap in pad[:-1]:
            doel = doel[stap]
        lijst = doel[pad[-1]]
        labels = {v: k for v, k, _ in kolommen}
        for regel in nieuwe_regels:
            plek = next(
                (i for i, r in enumerate(lijst) if _sleutel(r.get(sleutel)) == _sleutel(regel[sleutel])),
                None,
            )
            if plek is None:
                lijst.append(dict(regel))
                toegevoegd += 1
            else:
                lijst[plek] = _vul_aan(
                    lijst[plek], regel, blad, str(lijst[plek][sleutel]), labels,
                    conflicten, vervangen,
                )

    machine_labels = {v: k for v, k, _ in MACHINE_KOLOMMEN}
    for plaats, waarden in (nieuw.get("machines") or {}).items():
        uitkomst["machines"][plaats] = _vul_aan(
            uitkomst["machines"].get(plaats, {}), waarden, BLAD_MACHINES, plaats,
            machine_labels, conflicten, vervangen,
        )
    return uitkomst, conflicten, toegevoegd


def tekst_waarde(waarde):
    """Waarde leesbaar voor de lijst met conflicten."""
    if isinstance(waarde, bool):
        return "ja" if waarde else "nee"
    if isinstance(waarde, (int, float)):
        return getal_nl(waarde, 0 if float(waarde).is_integer() else 2)
    if waarde in OVERHEAD_METHODES:
        return OVERHEAD_METHODES[waarde]
    if waarde in VERDELINGEN:
        return VERDELINGEN[waarde]
    if waarde in GROEP_NAMEN:
        return groep_tekst(waarde)
    return str(waarde)
