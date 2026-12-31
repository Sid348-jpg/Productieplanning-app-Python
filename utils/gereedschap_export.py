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
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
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
    ("soort", "Soort"),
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
# Het rapport past altijd op één A4: compacte opmaak in twee kolommen; past het
# toch niet (veel tekst of parameters), dan wordt alles stapsgewijs kleiner.

PAGINA_BREEDTE = A4[0] - 24 * mm          # marges 12 mm
KOLOM = (PAGINA_BREEDTE - 6 * mm) / 2
MAX_FOTOS = 4


def _nl(waarde, decimalen=None):
    if waarde is None or waarde == "":
        return "-"
    if isinstance(waarde, str):
        getal = bk.getal(waarde)
        if getal is None:
            return waarde
        waarde = getal
    if isinstance(waarde, (int, float)):
        if decimalen is None:
            tekst = f"{waarde:,.3f}".rstrip("0").rstrip(".")
        else:
            tekst = f"{waarde:,.{decimalen}f}"
        return tekst.replace(",", "X").replace(".", ",").replace("X", ".")
    return str(waarde)


def _klein(inhoud, max_pixels=1000):
    """Grote foto (bijv. 4000 px van een telefoon) verkleinen tot een JPEG van
    max. 1000 px, zodat de PDF klein genoeg blijft om te mailen."""
    from PIL import Image as PilImage, ImageOps
    try:
        foto = ImageOps.exif_transpose(PilImage.open(io.BytesIO(inhoud)))
        foto.thumbnail((max_pixels, max_pixels))
        if foto.mode != "RGB":
            achter = PilImage.new("RGB", foto.size, "white")
            achter.paste(foto, mask=foto.getchannel("A") if "A" in foto.getbands() else None)
            foto = achter
        buffer = io.BytesIO()
        foto.save(buffer, "JPEG", quality=80)
        return buffer.getvalue()
    except Exception:
        return inhoud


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


def _berekening(test, bm):
    eenheden = {"Standtijd": ("stuks/snijkant", 0), "Kosten/stuk": ("EUR", 3),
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
            regel += (f"  ({'+' if verschil >= 0 else '-'}EUR {_nl(abs(verschil), 2)}"
                      " t.o.v. benchmark)")
        regels.append(["Prijs gereedschap per serie", regel])
    return regels


def _opbouw(test, tests, logo, fotos, schaal):
    """Alle onderdelen van het rapport bij een bepaalde schaal (1 = normaal)."""
    from components.gereedschap_details import ALGEMEEN, RESULTATEN

    basis = getSampleStyleSheet()
    grootte = 8.5 * schaal
    tekst = ParagraphStyle("tekst", parent=basis["BodyText"], fontSize=grootte,
                           leading=grootte * 1.25, spaceAfter=0, spaceBefore=0)
    vet = ParagraphStyle("vet", parent=tekst, fontName="Helvetica-Bold")
    kop = ParagraphStyle("kop", parent=basis["Heading4"], fontSize=10 * schaal,
                         leading=12 * schaal, spaceBefore=5 * schaal, spaceAfter=2 * schaal,
                         textColor=colors.HexColor("#333333"))
    titel = ParagraphStyle("titel", parent=basis["Title"], fontSize=16 * schaal,
                           leading=19 * schaal, alignment=0, spaceAfter=1)

    def tabel(regels, breedte, deel=0.42):
        regels = regels or [["-", "-"]]
        cellen = [[Paragraph(str(a), vet), Paragraph(str(b), tekst)] for a, b in regels]
        t = Table(cellen, colWidths=[breedte * deel, breedte * (1 - deel)])
        t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#DDDDDD")),
            ("TOPPADDING", (0, 0), (-1, -1), 1.5 * schaal),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5 * schaal),
            ("LEFTPADDING", (0, 0), (-1, -1), 2),
            ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ]))
        return t

    inhoud = []
    # Kop: logo links, titel rechts
    koptekst = [Paragraph("Gereedschapstest", titel),
                Paragraph(op.benchmark_label(test), vet),
                Paragraph(f"Rapport van {dt.date.today().strftime('%d-%m-%Y')}", tekst)]
    if logo:
        kopregel = Table([[logo, koptekst]], colWidths=[52 * mm, PAGINA_BREEDTE - 52 * mm])
    else:
        kopregel = Table([[koptekst]], colWidths=[PAGINA_BREEDTE])
    kopregel.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                  ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    inhoud.append(kopregel)

    bm = op.benchmark_van(tests, test)
    if bm:
        regel = f"Vergeleken met benchmark: {op.benchmark_label(bm)}"
    elif test.get("is_benchmark"):
        regel = "Deze test is een benchmark (huidig gereedschap)."
    else:
        regel = "Niet vergeleken met een benchmark."
    inhoud += [Spacer(1, 2 * schaal * mm), Paragraph(regel, tekst)]

    inhoud += [Paragraph("Berekening", kop), tabel(_berekening(test, bm), PAGINA_BREEDTE, 0.25)]

    # Twee kolommen: links algemeen, rechts snijgegevens/resultaten/parameters
    links = [Paragraph("Algemeen", kop), tabel(_velden(test, ALGEMEEN), KOLOM)]
    rechts = []
    snij = [(veld, label, "") for veld, label, _, _ in kz.velden_voor(test)]
    snij_regels = _velden(test, snij)
    if bk.gebruikt_snedes(test):
        snij_regels = [r for r in snij_regels if not r[0].startswith(kz.SNEDE_LABELS)]
    snij_regels += [[r.split(":")[0], r.split(":", 1)[1].strip()]
                    for r in extra_snij_regels(test)]
    if snij_regels:
        rechts += [Paragraph("Snijgegevens", kop), tabel(snij_regels, KOLOM)]
    resultaten = []
    if test.get("standtijd") not in (None, ""):
        resultaten.append(["Standtijd per snijkant",
                           f"{_nl(test['standtijd'])} {test.get('standtijd_eenheid') or 'stuks'}"])
    resultaten += _velden(test, RESULTATEN)
    if resultaten:
        rechts += [Paragraph("Resultaten", kop), tabel(resultaten, KOLOM)]
    params = test.get("parameters") or {}
    if params:
        rechts += [Paragraph("Extra parameters", kop),
                   tabel([[k, str(v)] for k, v in params.items()], KOLOM)]
    kolommen = Table([[links, rechts or ""]], colWidths=[KOLOM + 3 * mm, KOLOM + 3 * mm])
    kolommen.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                                  ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                  ("RIGHTPADDING", (0, 0), (-1, -1), 3 * mm)]))
    inhoud.append(kolommen)

    if test.get("opmerkingen"):
        inhoud += [Paragraph("Opmerkingen", kop),
                   Paragraph(str(test["opmerkingen"]).replace("\n", "<br/>"), tekst)]

    if fotos:
        inhoud.append(Paragraph("Foto's", kop))
        breedte = PAGINA_BREEDTE / MAX_FOTOS
        cellen = [_afbeelding(f, breedte - 3 * mm, 55 * mm * schaal) or "" for f in fotos]
        cellen += [""] * (MAX_FOTOS - len(cellen))
        rij = Table([cellen], colWidths=[breedte] * MAX_FOTOS)
        rij.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                                 ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
        inhoud.append(rij)
        extra = len(test.get("fotos") or []) - len(fotos)
        if extra > 0:
            inhoud.append(Paragraph(f"+ {extra} foto('s) meer in de app.", tekst))
    return inhoud


def _maak(inhoud, test):
    """PDF bouwen; geeft (bytes, aantal pagina's)."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=12 * mm, rightMargin=12 * mm,
                            topMargin=12 * mm, bottomMargin=12 * mm,
                            title=f"Gereedschapstest {op.benchmark_label(test)}")
    doc.build(inhoud)
    return buffer.getvalue(), doc.page


def pdf_rapport(test, tests, haal_bestand=None, logo_pad=None):
    """PDF-rapport (bytes) van één test op één A4: logo, berekening t.o.v. de
    benchmark, alle gegevens, opmerkingen en maximaal 4 foto's."""
    haal = haal_bestand or (lambda _pad: None)

    def bestand(pad):
        try:
            return haal(pad) if pad else None
        except Exception:
            return None

    logo_bytes = bestand(logo_pad)
    fotos = [_klein(b) for b in (bestand(p) for p in (test.get("fotos") or [])[:MAX_FOTOS]) if b]
    pdf = None
    for schaal in (1.0, 0.9, 0.8, 0.7, 0.6, 0.5):
        logo = _afbeelding(logo_bytes, 48 * mm, 18 * mm * max(schaal, 0.7))
        pdf, paginas = _maak(_opbouw(test, tests, logo, fotos, schaal), test)
        if paginas == 1:
            break
    return pdf


def snedes_regels(test):
    """Snedes als tekstregels voor venster en PDF, plus de totale afgelegde weg."""
    if not bk.gebruikt_snedes(test):
        return []
    regels = []
    for i, r in enumerate(bk.snedes_overzicht(test), 1):
        tekst = f"Snede {i}: L {_nl(r['lengte'])} mm, ap {_nl(r['ap'])} mm"
        if r["ae"]:
            tekst += f", ae {_nl(r['ae'])} mm"
        if r["diameter"]:
            tekst += f", D {_nl(r['diameter'])} mm"
        regels.append(tekst)
    totaal = sum(s[0] for s in bk.snedes(test))
    regels.append(f"Afgelegde weg: {_nl(totaal)} mm")
    return regels


def spiebaan_regels(test):
    """Spiebaansteken: slaglengte, slagen per minuut, aantal slagen, diepte per slag."""
    if bk.rekenwijze(test) != "spiebaan":
        return []
    info = bk.spiebaan_overzicht(test)
    regels = [f"Slaglengte: {info['slaglengte']} mm (vast)"]
    if info["slagen_per_min"] is not None:
        regels.append(f"Slagen per minuut: {_nl(round(info['slagen_per_min']))}")
    if info["aantal_slagen"] is not None:
        regels.append(f"Aantal slagen: {_nl(round(info['aantal_slagen']))}")
        regels.append(f"Snedediepte per slag: {_nl(round(info['diepte_per_slag'], 4))} mm")
    return regels


def extra_snij_regels(test):
    """Regels onder de snijgegevens: snedes of spiebaangegevens."""
    return snedes_regels(test) + spiebaan_regels(test)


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
