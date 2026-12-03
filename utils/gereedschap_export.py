"""
Export van Gereedschap testen: Excel met het (gefilterde) overzicht en een
PDF-rapport van één test. Los van Streamlit, zodat het met gewone tests te
controleren is. Foto's en logo's komen via een functie haal_bestand(pad) -> bytes.
"""

import datetime as dt
import io

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from utils import gereedschap_berekening as bk
from utils import gereedschap_keuzes as kz
from utils import gereedschap_opslag as op
from utils import gereedschap_overzicht as ov

# Kolommen in Excel: (veld in ov.tabel_regels, kop)
EXCEL_KOLOMMEN = [
    ("leverancier", "Leverancier"),
    ("benchmark", "Benchmark"),
    ("score_standtijd", "Standtijd %"),
    ("score_kosten", "Kosten/stuk %"),
    ("score_tijd", "Tijd %"),
    ("score_q", "Q %"),
    ("gereedschap", "Gereedschap"),
    ("bewerking", "Bewerking"),
    ("artikelnummer", "Artikel"),
    ("datum", "Datum"),
    ("gereedschap_type", "Type"),
    ("operator", "Operator"),
    ("materiaal", "Materiaal"),
    ("machine", "Machine"),
    ("vergeleken_met", "Vergeleken met"),
    ("stuks_per_snijkant", "Stuks/snijkant"),
    ("tijd_sec", "Tijd (sec)"),
    ("q", "Q (cm3/min)"),
    ("kosten_per_stuk", "Kosten/stuk (EUR)"),
    ("seriegrootte", "Serie (stuks)"),
    ("kosten_per_serie", "Prijs/serie (EUR)"),
]
AFRONDEN = {"score_standtijd": 0, "score_kosten": 0, "score_tijd": 0, "score_q": 0,
            "stuks_per_snijkant": 0, "tijd_sec": 1, "q": 1, "kosten_per_stuk": 3,
            "kosten_per_serie": 2}


def excel_tabel(tests, alle_tests):
    """DataFrame met één regel per test, zoals in Excel."""
    regels = ov.tabel_regels(tests, alle_tests)
    per_id = {str(t.get("id")): t for t in tests}
    rijen = []
    for r in regels:
        rij = {kop: r.get(veld) for veld, kop in EXCEL_KOLOMMEN}
        for veld, dec in AFRONDEN.items():
            kop = dict(EXCEL_KOLOMMEN)[veld]
            if rij[kop] is not None:
                rij[kop] = round(rij[kop], dec)
        rij["Benchmark"] = "ja" if r.get("benchmark") else ""
        test = per_id.get(str(r.get("id")), {})
        params = test.get("parameters") or {}
        rij["Extra parameters"] = "; ".join(f"{k}: {v}" for k, v in params.items())
        rij["Opmerkingen"] = test.get("opmerkingen") or ""
        rijen.append(rij)
    kolommen = [kop for _, kop in EXCEL_KOLOMMEN] + ["Extra parameters", "Opmerkingen"]
    return pd.DataFrame(rijen, columns=kolommen)


def excel_bestand(tests, alle_tests):
    """Excel-bestand (bytes) met het overzicht."""
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="xlsxwriter") as schrijver:
        df = excel_tabel(tests, alle_tests)
        df.to_excel(schrijver, sheet_name="Gereedschap testen", index=False)
        blad = schrijver.sheets["Gereedschap testen"]
        blad.freeze_panes(1, 1)
        blad.autofilter(0, 0, max(len(df), 1), len(df.columns) - 1)
        for i, kolom in enumerate(df.columns):
            breedte = max([len(str(kolom))] + [len(str(w)) for w in df[kolom].head(200)])
            blad.set_column(i, i, min(max(breedte + 2, 8), 50))
    return buffer.getvalue()


# ---------------- PDF ----------------

def _nl(waarde, decimalen=None):
    if waarde is None or waarde == "":
        return "-"
    if isinstance(waarde, (int, float)):
        if decimalen is None:
            tekst = f"{waarde:,.3f}".rstrip("0").rstrip(".")
        else:
            tekst = f"{waarde:,.{decimalen}f}"
        return tekst.replace(",", "X").replace(".", ",").replace("X", ".")
    return str(waarde)


def _afbeelding(inhoud, max_breedte, max_hoogte):
    """reportlab-afbeelding, verkleind met behoud van verhouding (of None)."""
    if not inhoud:
        return None
    try:
        lezer = ImageReader(io.BytesIO(inhoud))
        breedte, hoogte = lezer.getSize()
        schaal = min(max_breedte / breedte, max_hoogte / hoogte, 1)
        return Image(io.BytesIO(inhoud), width=breedte * schaal, height=hoogte * schaal)
    except Exception:
        return None


def _tabel(regels):
    tabel = Table(regels, colWidths=[60 * mm, 110 * mm])
    tabel.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#DDDDDD")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
    ]))
    return tabel


def _velden(test, lijst):
    regels = []
    for veld, label, eenheid in lijst:
        waarde = test.get(veld)
        if waarde in (None, ""):
            continue
        tekst = _nl(waarde)
        if eenheid == "€":
            tekst = f"EUR {tekst}"
        elif eenheid:
            tekst = f"{tekst} {eenheid}"
        regels.append([label, tekst])
    return regels


def pdf_rapport(test, tests, haal_bestand=None, logo_pad=None):
    """PDF-rapport (bytes) van één test, met logo, gegevens, score en foto's."""
    from components.gereedschap_details import ALGEMEEN, RESULTATEN

    stijlen = getSampleStyleSheet()
    kop = stijlen["Heading2"]
    tekst = stijlen["BodyText"]
    haal = haal_bestand or (lambda _pad: None)

    def bestand(pad):
        try:
            return haal(pad) if pad else None
        except Exception:
            return None

    inhoud = []
    logo = _afbeelding(bestand(logo_pad), 50 * mm, 18 * mm)
    if logo:
        logo.hAlign = "LEFT"
        inhoud += [logo, Spacer(1, 4 * mm)]
    inhoud.append(Paragraph("Gereedschapstest", stijlen["Title"]))
    inhoud.append(Paragraph(op.benchmark_label(test), stijlen["Heading3"]))
    inhoud.append(Paragraph(f"Rapport gemaakt op {dt.date.today().strftime('%d-%m-%Y')}",
                            stijlen["Italic"]))

    bm = op.benchmark_van(tests, test)
    inhoud.append(Paragraph("Benchmark", kop))
    if test.get("is_benchmark"):
        inhoud.append(Paragraph("Deze test is een benchmark (huidig gereedschap).", tekst))
    if bm:
        inhoud.append(Paragraph(f"Vergeleken met: {op.benchmark_label(bm)}", tekst))
    elif not test.get("is_benchmark"):
        inhoud.append(Paragraph("Niet vergeleken met een benchmark.", tekst))

    # Berekende waarden, met verschil t.o.v. de benchmark
    eenheden = {"Standtijd": ("stuks", 0), "Kosten/stuk": ("EUR", 3),
                "Tijd": ("sec", 1), "Q": ("cm3/min", 1)}
    regels = []
    for naam, functie, _hoger_beter in bk.SCORE_KOLOMMEN:
        eenheid, dec = eenheden[naam]
        waarde = functie(test)
        regel = "-" if waarde is None else f"{_nl(waarde, dec)} {eenheid}"
        pct = bk.verschil_procent(waarde, functie(bm)) if bm else None
        if pct is not None:
            beter = bk.is_beter(naam, pct)
            if beter is None:
                regel += "  (gelijk aan benchmark)"
            else:
                regel += f"  ({round(pct):+d}% {'beter' if beter else 'slechter'} dan benchmark)"
        regels.append([naam, regel])
    per_serie = bk.kosten_per_serie(test)
    if per_serie is not None:
        regel = f"EUR {_nl(per_serie, 2)}"
        verschil = bk.verschil_per_serie(test, bm) if bm else None
        if verschil is not None:
            regel += f"  ({'+' if verschil >= 0 else '-'}EUR {_nl(abs(verschil), 2)} t.o.v. benchmark)"
        regels.append(["Prijs gereedschap per serie", regel])
    inhoud += [Paragraph("Berekening", kop), _tabel(regels)]

    inhoud += [Paragraph("Algemeen", kop), _tabel(_velden(test, ALGEMEEN) or [["-", "-"]])]

    snij = [(veld, label, "") for veld, label, _, _ in kz.VELDEN.get(test.get("bewerking"), [])]
    regels = _velden(test, snij)
    if regels:
        inhoud += [Paragraph("Snijgegevens", kop), _tabel(regels)]

    regels = []
    if test.get("standtijd") not in (None, ""):
        regels.append(["Standtijd per snijkant",
                       f"{_nl(test['standtijd'])} {test.get('standtijd_eenheid') or 'stuks'}"])
    regels += _velden(test, RESULTATEN)
    if regels:
        inhoud += [Paragraph("Resultaten", kop), _tabel(regels)]

    params = test.get("parameters") or {}
    if params:
        inhoud += [Paragraph("Extra parameters", kop),
                   _tabel([[k, str(v)] for k, v in params.items()])]

    if test.get("opmerkingen"):
        inhoud += [Paragraph("Opmerkingen", kop),
                   Paragraph(str(test["opmerkingen"]).replace("\n", "<br/>"), tekst)]

    fotos = [_afbeelding(bestand(p), 80 * mm, 70 * mm) for p in test.get("fotos") or []]
    fotos = [f for f in fotos if f]
    if fotos:
        inhoud.append(Paragraph("Foto's", kop))
        rijen = [fotos[i:i + 2] + [""] * (2 - len(fotos[i:i + 2]))
                 for i in range(0, len(fotos), 2)]
        inhoud.append(Table(rijen, colWidths=[85 * mm, 85 * mm]))

    buffer = io.BytesIO()
    SimpleDocTemplate(buffer, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                      topMargin=15 * mm, bottomMargin=15 * mm,
                      title=f"Gereedschapstest {op.benchmark_label(test)}").build(inhoud)
    return buffer.getvalue()


def bestandsnaam(test, extensie):
    """Bijv. gereedschapstest_Iscar_2026-12-01.pdf"""
    delen = [test.get("leverancier") or "test", str(test.get("datum") or "")[:10]]
    naam = "_".join(d for d in delen if d).replace(" ", "_").replace("/", "-")
    return f"gereedschapstest_{naam}.{extensie}"


# ---------------- Mail ----------------

def naam_uit_email(email):
    """'jan.de.vries@bedrijf.nl' -> 'Jan De Vries' (leeg als er geen e-mail is)."""
    if not email or "@" not in email:
        return ""
    return " ".join(d.capitalize() for d in email.split("@")[0].replace("_", ".").split(".") if d)


def mail_tekst(test, tests, afzender_email=""):
    """Onderwerp en tekst voor de mail aan de leverancier (eigen mailprogramma)."""
    label = op.benchmark_label(test)
    onderwerp = f"Resultaat gereedschapstest {label}"
    aanhef = f"Beste {test['verkoper']}," if test.get("verkoper") else "Beste,"
    regels = [aanhef, "",
              f"In de bijlage het rapport van de gereedschapstest {label}."]
    bm = op.benchmark_van(tests, test)
    if bm:
        regels += ["", "Resultaat ten opzichte van ons huidige gereedschap:"]
        for naam, functie, _ in bk.SCORE_KOLOMMEN:
            pct = bk.verschil_procent(functie(test), functie(bm))
            if pct is None:
                continue
            beter = bk.is_beter(naam, pct)
            woord = "gelijk" if beter is None else (
                f"{round(pct):+d}% ({'beter' if beter else 'slechter'})")
            regels.append(f"- {naam}: {woord}")
    regels += ["", "Met vriendelijke groet,", naam_uit_email(afzender_email)]
    return onderwerp, "\n".join(regels).rstrip() + "\n"


def mailto_link(adres, onderwerp, tekst):
    """mailto-link die het eigen mailprogramma opent met alles ingevuld."""
    from urllib.parse import quote
    return f"mailto:{quote(adres.strip(), safe='@.+-_')}?subject={quote(onderwerp)}&body={quote(tekst)}"


def is_email(adres):
    import re
    return bool(re.fullmatch(r"[^@\s,;]+@[^@\s,;]+\.[^@\s,;]+", (adres or "").strip()))
