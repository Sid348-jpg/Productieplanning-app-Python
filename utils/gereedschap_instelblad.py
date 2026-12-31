"""
Instelblad per artikel (de benchmarks van een artikel op één blad) en een benchmark kopiëren
naar een ander artikel (zonder Streamlit, zodat het te testen is).
"""
import datetime as dt
import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from utils import gereedschap_berekening as bk
from utils import gereedschap_export as ex
from utils import gereedschap_keuzes as kz
from utils import gereedschap_kosten as kosten

# Wat mee gaat naar een ander artikel: het gereedschap en de snijgegevens.
# De rest (standtijd, tijden, machine, serie, operator, opmerkingen, foto's) vult de gebruiker
# per artikel zelf in.
GEREEDSCHAP_VELDEN = ["bewerking", "soort_bewerking", "vertand_product", "leverancier",
                      "gereedschap_type", "gereedschap", "omschrijving", "houder", "barcode",
                      "prijs", "aantal_snijkanten", "aantal_wisselplaten",
                      "prijs_freesbody", "parameters", "snedes"]


def artikelen_met_benchmark(tests):
    """{artikel_sleutel: [benchmarks]} (zie kosten.benchmarks_per_artikel)."""
    return kosten.benchmarks_per_artikel(tests)


def benchmarks_van(tests, artikelnummer):
    """De benchmarks (één per soort bewerking) van een artikel, gesorteerd op bewerking en soort."""
    uit = kosten.benchmarks_per_artikel(tests).get(kosten.artikel_sleutel(artikelnummer), [])
    return sorted(uit, key=lambda t: (str(t.get("bewerking") or ""), str(t.get("soort_bewerking") or "")))


def kopie_voor_artikel(test, artikelnummer):
    """Nieuwe benchmark-test voor een ander artikel: alleen gereedschap en snijgegevens
    van 'test'; de rest blijft leeg. Zonder datum-van-oud: de datum is vandaag."""
    snij = {veld for veld, _l, _s, _o in kz.velden_voor(test)} | {"snijlengte", "snedediepte_ap"}
    nieuw = {}
    for veld in GEREEDSCHAP_VELDEN + sorted(snij):
        if test.get(veld) not in (None, ""):
            nieuw[veld] = test[veld]
    nieuw.update({"artikelnummer": artikelnummer, "datum": dt.date.today().isoformat(),
                  "is_benchmark": True})
    return nieuw


def bestaande_benchmark(tests, test, artikelnummer):
    """Bestaat voor dat artikel al een benchmark met dezelfde bewerking en soort? (of None)"""
    sleutel = kosten.benchmark_sleutel({**test, "artikelnummer": artikelnummer})
    if sleutel is None:
        return None
    return next((b for b in kosten.benchmarks_per_artikel(tests).get(sleutel[0], [])
                 if kosten.benchmark_sleutel(b) == sleutel), None)


def instelregels(test):
    """[(kop, [[label, waarde], ...])] voor één benchmark: gereedschap, snijgegevens, resultaten."""
    gereedschap = ex._velden(test, [
        ("leverancier", "Leverancier", ""), ("gereedschap", "Code", ""),
        ("omschrijving", "Omschrijving", ""), ("gereedschap_type", "Type", ""),
        ("houder", "Houder", ""), ("bewerkingsplaats", "Machine", ""),
        ("materiaal", "Materiaal", "")])
    snij = ex._velden(test, [(v, l, "") for v, l, _s, _o in kz.velden_voor(test)])
    if bk.gebruikt_snedes(test):
        snij = [r for r in snij if not r[0].startswith(kz.SNEDE_LABELS)]
    snij += [[r.split(":")[0], r.split(":", 1)[1].strip()] for r in ex.extra_snij_regels(test)]
    snij += [[k, str(v)] for k, v in (test.get("parameters") or {}).items()]
    resultaten = []
    if test.get("standtijd") not in (None, ""):
        resultaten.append(["Standtijd per snijkant",
                           f"{ex._nl(test['standtijd'])} {test.get('standtijd_eenheid') or 'stuks'}"])
    resultaten += ex._velden(test, [("aantal_snijkanten", "Aantal snijkanten", ""),
                                    ("aantal_wisselplaten", "Aantal wisselplaten in de body", ""),
                                    ("cyclustijd_sec", "Gemeten cyclustijd", "sec")])
    tijd = bk.bewerkingstijd_sec(test)
    if tijd is not None:
        resultaten.append(["Bewerkingstijd (berekend)", f"{ex._nl(tijd, 1)} sec"])
    return [("Gereedschap", gereedschap), ("Snijgegevens", snij), ("Resultaten", resultaten)]


def pdf_instelblad(artikelnummer, omschrijving, benchmarks):
    """Printbaar instelblad (PDF-bytes): per benchmark van het artikel één blok."""
    basis = getSampleStyleSheet()
    tekst = ParagraphStyle("t", parent=basis["BodyText"], fontSize=9.5, leading=12)
    vet = ParagraphStyle("v", parent=tekst, fontName="Helvetica-Bold")
    kop = ParagraphStyle("k", parent=basis["Heading3"], textColor=colors.HexColor("#D0323A"),
                         spaceBefore=6, spaceAfter=2)
    titel = ParagraphStyle("ti", parent=basis["Title"], alignment=0, fontSize=18)
    breedte = A4[0] - 24 * mm

    def tabel(regels):
        cellen = [[Paragraph(str(a), vet), Paragraph(str(b), tekst)] for a, b in regels]
        t = Table(cellen, colWidths=[breedte * 0.35, breedte * 0.65])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#DDDDDD"))]))
        return t

    inhoud = [Paragraph(f"Instelblad {artikelnummer}", titel),
              Paragraph(f"{omschrijving or ''} · {dt.date.today().strftime('%d-%m-%Y')}", tekst)]
    if not benchmarks:
        inhoud.append(Paragraph("Voor dit artikel is nog geen benchmark.", tekst))
    for bm in benchmarks:
        inhoud += [Spacer(1, 4 * mm),
                   Paragraph(f"{bm.get('bewerking') or ''} · {bm.get('soort_bewerking') or '-'}", kop)]
        for naam, regels in instelregels(bm):
            if regels:
                inhoud += [Paragraph(naam, vet), tabel(regels), Spacer(1, 2 * mm)]
    buffer = io.BytesIO()
    SimpleDocTemplate(buffer, pagesize=A4, leftMargin=12 * mm, rightMargin=12 * mm,
                      topMargin=12 * mm, bottomMargin=12 * mm,
                      title=f"Instelblad {artikelnummer}").build(inhoud)
    return buffer.getvalue()
