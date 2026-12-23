# Assemblageplanning als PDF op A3 liggend, om af te drukken.
# Zonder Streamlit, zodat het te testen is.
import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOD = colors.HexColor("#D0323A")
GRIJS = colors.HexColor("#ececec")
LIJN = colors.HexColor("#999999")
MARGE = 10 * mm
LETTER = 9  # puntgrootte van de tabel
RAND = 8  # ruimte links + rechts in een vakje
TEKST_MAX = 75 * mm  # breedste tekstkolom; langere tekst loopt door op de volgende regel
TEKST_MIN = 22 * mm

_cel = ParagraphStyle("cel", fontName="Helvetica", fontSize=LETTER, leading=LETTER * 1.2)
_vet = ParagraphStyle("vet", parent=_cel, fontName="Helvetica-Bold")
_kop = ParagraphStyle("kop", parent=_vet, textColor=colors.white)
_getal = ParagraphStyle("getal", parent=_cel, alignment=1)
_getal_vet = ParagraphStyle("getal_vet", parent=_vet, alignment=1)
_getal_kop = ParagraphStyle("getal_kop", parent=_kop, alignment=1)
_titel = ParagraphStyle("titel", fontName="Helvetica-Bold", fontSize=16, leading=20, textColor=ROOD)
_onder = ParagraphStyle("onder", parent=_cel, textColor=colors.HexColor("#555555"))
_sectie = ParagraphStyle("sectie", fontName="Helvetica-Bold", fontSize=11, leading=15,
                         spaceBefore=8, spaceAfter=4)


def _tekst(waarde):
    return "" if waarde is None else str(waarde)


def _breedte(tekst, font="Helvetica-Bold"):
    return stringWidth(tekst, font, LETTER) + RAND + 1  # +1: anders breekt 'Totaal' af


def _kolombreedtes(namen, rijen, aantal_tekst, ruimte, tekst_max):
    """Breedte per kolom; de tekstkolommen worden smaller als het niet past."""
    breedtes = []
    for i, naam in enumerate(namen):
        if i < aantal_tekst:
            inhoud = max((_breedte(_tekst(r.get(naam))) for r in rijen), default=0)
            breedtes.append(min(max(inhoud, _breedte(naam)), tekst_max))
        else:  # aantallen: kopje op twee regels ('wk 1' boven 'ma 04-01')
            delen = naam.split(" · ") + [_tekst(r.get(naam)) for r in rijen]
            breedtes.append(max(_breedte(d) for d in delen))
    tekst = sum(breedtes[:aantal_tekst])
    over = ruimte - sum(breedtes[aantal_tekst:])
    if tekst > over:
        schaal = max(over, 0) / tekst
        breedtes[:aantal_tekst] = [max(b * schaal, min(b, TEKST_MIN)) for b in breedtes[:aantal_tekst]]
    return breedtes


def _stukken(breedtes, aantal_tekst, ruimte):
    """
    Kolomnummers per tabel: passen niet alle weken/dagen naast elkaar, dan volgt een
    volgende tabel met dezelfde tekstkolommen ervoor.
    """
    vast = sum(breedtes[:aantal_tekst])
    stukken, huidig, breed = [], [], vast
    for i in range(aantal_tekst, len(breedtes)):
        if huidig and breed + breedtes[i] > ruimte:
            stukken.append(huidig)
            huidig, breed = [], vast
        huidig.append(i)
        breed += breedtes[i]
    stukken.append(huidig)
    return [list(range(aantal_tekst)) + stuk for stuk in stukken]


def _tabellen(namen, rijen, aantal_tekst, ruimte, vullen):
    # vullen (print op één vel): lange teksten niet afbreken en de hele breedte gebruiken,
    # dan wordt de tabel lager en hoeft er minder verkleind te worden
    breedtes = _kolombreedtes(namen, rijen, aantal_tekst, ruimte, 2 * TEKST_MAX if vullen else TEKST_MAX)
    for kolommen in _stukken(breedtes, aantal_tekst, ruimte):
        kop = [
            Paragraph("<br/>".join(escape(d) for d in namen[i].split(" · ")),
                      _kop if i < aantal_tekst else _getal_kop)
            for i in kolommen
        ]
        regels = [kop]
        for nr, rij in enumerate(rijen):
            totaal = nr == len(rijen) - 1
            regels.append([
                Paragraph(escape(_tekst(rij.get(namen[i]))),
                          (_vet if totaal else _cel) if i < aantal_tekst
                          else (_getal_vet if totaal or namen[i] == "Totaal" else _getal))
                for i in kolommen
            ])
        breed = [breedtes[i] for i in kolommen]
        if vullen:
            breed = [b * max(ruimte / sum(breed), 1) for b in breed]
        tabel = Table(regels, colWidths=breed, repeatRows=1, hAlign="LEFT")
        tabel.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.4, LIJN),
            ("BACKGROUND", (0, 0), (-1, 0), ROOD),
            ("BACKGROUND", (0, -1), (-1, -1), GRIJS),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), RAND / 2),
            ("RIGHTPADDING", (0, 0), (-1, -1), RAND / 2),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        yield tabel


def _onderdelen(titel, ondertitel, secties, ruimte, vullen=False):
    onderdelen = [Paragraph(escape(titel), _titel), Paragraph(escape(ondertitel), _onder), Spacer(1, 4 * mm)]
    for kopje, namen, aantal_tekst, rijen in secties:
        if kopje:
            onderdelen.append(Paragraph(escape(kopje), _sectie))
        if not rijen:
            onderdelen.append(Paragraph("Geen orders.", _cel))
            continue
        for tabel in _tabellen(namen, rijen, aantal_tekst, ruimte, vullen):
            onderdelen += [tabel, Spacer(1, 4 * mm)]
    return onderdelen


def _op_een_pagina(titel, ondertitel, secties):
    """Alles op één A3: is het te groot, dan wordt de hele print net zo ver verkleind als nodig."""
    buffer = io.BytesIO()
    breed, hoog = landscape(A3)
    canvas = Canvas(buffer, pagesize=(breed, hoog))
    canvas.setTitle(titel)
    schaal = 1.0
    while True:
        ruimte = (breed - 2 * MARGE) / schaal
        onderdelen = _onderdelen(titel, ondertitel, secties, ruimte, vullen=True)
        maten = [o.wrapOn(canvas, ruimte, hoog / schaal) for o in onderdelen]
        hoogtes = [h + o.getSpaceBefore() + o.getSpaceAfter() for o, (_, h) in zip(onderdelen, maten)]
        if sum(hoogtes) <= (hoog - 2 * MARGE) / schaal:
            break
        schaal *= 0.95
    canvas.scale(schaal, schaal)
    y = (hoog - MARGE) / schaal
    for onderdeel, (_, h) in zip(onderdelen, maten):
        y -= onderdeel.getSpaceBefore() + h
        onderdeel.drawOn(canvas, MARGE / schaal, y)
        y -= onderdeel.getSpaceAfter()
    canvas.showPage()
    canvas.save()
    return buffer.getvalue()


def maak_pdf(titel, ondertitel, secties, een_pagina=False):
    """
    secties: [(kopje, namen, aantal_tekstkolommen, rijen)] zoals utils.assemblage.draaitabel
    ze geeft (laatste rij is het totaal). Geeft de PDF als bytes.
    een_pagina: verkleinen tot alles op één vel past.
    """
    if een_pagina:
        return _op_een_pagina(titel, ondertitel, secties)
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A3), title=titel,
                            leftMargin=MARGE, rightMargin=MARGE, topMargin=MARGE, bottomMargin=MARGE)
    onderdelen = _onderdelen(titel, ondertitel, secties, doc.width)

    def paginanummer(canvas, d):
        canvas.setFont("Helvetica", 8)
        canvas.drawRightString(d.pagesize[0] - MARGE, 5 * mm, f"Pagina {d.page}")

    doc.build(onderdelen, onFirstPage=paginanummer, onLaterPages=paginanummer)
    return buffer.getvalue()
