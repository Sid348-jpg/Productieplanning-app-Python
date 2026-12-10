# Printbaar invulformulier voor een magazijnstelling: per sectie één A4 (liggend) in de vorm
# van de stelling, met per plek ruimte voor artikelcode en aantal (handmatig invullen).
import datetime as dt
import io
import string

from reportlab.lib.colors import HexColor, black, white
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas

ROOD = HexColor("#D0323A")
GRIJS = HexColor("#9A9A9A")
LICHT = HexColor("#F2F2F2")
DONKERGRIJS = HexColor("#555555")

MAX_NIVEAUS = 8
MAX_PLEKKEN = 6
MAX_REGELS = 6
MAX_SECTIES = 50


def niveau_letters(aantal):
    """Niveaus van boven naar onder: bij 5 niveaus E, D, C, B, A (A = vloer)."""
    return list(reversed(string.ascii_uppercase[:aantal]))


def plekcode(stelling, sectie, niveau, plek):
    """Plekcode zoals op de liggers, bijv. 'A01 01 B02'. Lege stelling of sectie = invulstreep."""
    st_deel = stelling.strip().upper() or "____"
    sectie_deel = f"{sectie:02d}" if sectie is not None else "__"
    return f"{st_deel} {sectie_deel} {niveau}{plek:02d}"


def secties_lijst(van, tot):
    """Secties van..tot (in die volgorde); None als er geen vaste sectie is (1 leeg vel)."""
    if van is None:
        return [None]
    tot = van if tot is None or tot < van else tot
    return list(range(van, min(tot, van + MAX_SECTIES - 1) + 1))


def _pagina(c, stelling, sectie, niveaus, plekken, regels, met_datum):
    w, h = landscape(A4)
    m = 28
    c.setFillColor(ROOD)
    c.rect(0, h - 8, w, 8, fill=1, stroke=0)
    c.setFillColor(black)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(m, h - 36, "Stelling invulformulier")

    c.setFont("Helvetica", 10)
    velden = [
        ("Stelling", stelling.strip().upper(), 70),
        ("Sectie", f"{sectie:02d}" if sectie is not None else "", 50),
        ("Datum", dt.date.today().strftime("%d-%m-%Y") if met_datum else "", 90),
        ("Ingevuld door", "", 130),
    ]
    x = 250
    for naam, waarde, breed in velden:
        c.setFont("Helvetica", 10)
        c.drawString(x, h - 36, naam + ":")
        tw = c.stringWidth(naam + ":", "Helvetica", 10)
        c.line(x + tw + 4, h - 38, x + tw + 4 + breed, h - 38)
        if waarde:
            c.setFont("Helvetica-Bold", 11)
            c.drawString(x + tw + 8, h - 36, waarde)
        x += tw + breed + 20
    c.setFont("Helvetica", 7.5)
    c.setFillColor(DONKERGRIJS)
    c.drawString(m, h - 50, "Plekcode = stelling + sectie + niveau + plek, bijv. A01 01 B02. "
                 "Per plek: artikelcode en aantal. Leeg = streep. Niet zeker = vraagteken.")

    letters = niveau_letters(niveaus)
    top, onder = h - 60, 30
    links, rechts = m + 34, w - m - 10
    staander = 10
    niv_h = (top - onder) / len(letters)
    vak_w = (rechts - links - 2 * staander) / plekken

    c.setFillColor(GRIJS)
    c.rect(links, onder, staander, top - onder, fill=1, stroke=0)
    c.rect(rechts - staander, onder, staander, top - onder, fill=1, stroke=0)

    for i, niv in enumerate(letters):
        y0 = top - (i + 1) * niv_h  # ligger onder dit niveau
        c.setFillColor(GRIJS)
        c.rect(links, y0, rechts - links, 4, fill=1, stroke=0)
        c.setFillColor(ROOD)
        c.rect(m, y0 + niv_h / 2 - 12, 26, 24, fill=1, stroke=0)
        c.setFillColor(white)
        c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(m + 13, y0 + niv_h / 2 - 5, niv)
        if niv == "A":
            c.setFillColor(black)
            c.setFont("Helvetica", 6)
            c.drawCentredString(m + 13, y0 + niv_h / 2 - 20, "vloer")

        for p in range(1, plekken + 1):
            x0 = links + staander + (p - 1) * vak_w + 4
            bw = vak_w - 8
            by0, bh = y0 + 8, niv_h - 12
            c.setStrokeColor(black)
            c.setLineWidth(0.8)
            c.rect(x0, by0, bw, bh, fill=0)
            kh = 15
            c.setFillColor(LICHT)
            c.rect(x0, by0 + bh - kh, bw, kh, fill=1, stroke=1)
            c.setFillColor(black)
            c.setFont("Helvetica-Bold", 9)
            c.drawString(x0 + 4, by0 + bh - kh + 4, plekcode(stelling, sectie, niv, p))

            rh = (bh - kh - 10) / regels
            kol = x0 + bw * 0.74
            c.setFont("Helvetica", 6)
            c.setFillColor(DONKERGRIJS)
            c.drawString(x0 + 4, by0 + bh - kh - 8, "Artikelcode")
            c.drawString(kol + 4, by0 + bh - kh - 8, "Aantal")
            c.setLineWidth(0.4)
            c.setStrokeColor(GRIJS)
            for r in range(1, regels):
                c.line(x0 + 3, by0 + r * rh, x0 + bw - 3, by0 + r * rh)
            c.line(kol, by0 + 2, kol, by0 + bh - kh - 2)
            c.setStrokeColor(black)

    c.setFont("Helvetica", 7)
    c.setFillColor(DONKERGRIJS)
    c.drawString(m, 14, "Meer artikelen of opmerkingen? Achterkant gebruiken met plekcode erbij.")
    c.showPage()


def pdf_stelling(stelling="", sectie_van=None, sectie_tot=None, niveaus=5, plekken=3,
                 regels=4, met_datum=False):
    """PDF-bytes: één A4 (liggend) per sectie. Aantallen worden begrensd tot het maximum."""
    niveaus = max(1, min(int(niveaus), MAX_NIVEAUS))
    plekken = max(1, min(int(plekken), MAX_PLEKKEN))
    regels = max(1, min(int(regels), MAX_REGELS))
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=landscape(A4))
    c.setTitle(f"Stelling {stelling.strip().upper()}".strip())
    for sectie in secties_lijst(sectie_van, sectie_tot):
        _pagina(c, stelling, sectie, niveaus, plekken, regels, met_datum)
    c.save()
    return buffer.getvalue()
