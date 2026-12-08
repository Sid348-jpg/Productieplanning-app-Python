"""
Barcodes van gereedschapdoosjes: foto lezen en opzoeken welk gereedschap erbij hoort
(zonder Streamlit, zodat het te testen is).
"""
import io
import re


def normaliseer(tekst):
    """Het getal van een barcode als schone tekst: zonder spaties en zonder '.0' van Excel."""
    uit = re.sub(r"\s+", "", str(tekst if tekst is not None else ""))
    if uit.lower() == "nan":
        return ""
    return re.sub(r"\.0+$", "", uit)


def sleutel(tekst):
    """Vergelijkingssleutel: bij een getal zonder voorloopnullen (EAN en UPC lopen uiteen)."""
    schoon = normaliseer(tekst)
    return schoon.lstrip("0") or schoon if schoon.isdigit() else schoon.lower()


def lees_barcodes(foto):
    """Alle barcodes (tekst) die op een foto (bytes) staan, bijv. EAN, Code 128 of QR."""
    import zxingcpp
    from PIL import Image
    beeld = Image.open(io.BytesIO(foto)).convert("RGB")
    return [r.text for r in zxingcpp.read_barcodes(beeld) if r.text]


def zoek_gereedschap(barcode, koppelingen, codes):
    """
    De gereedschapcode bij een barcode: eerst de koppelingen ({barcode: code}), daarna een
    code die zelf gelijk is aan het getal. None als het getal nog nergens bij hoort.
    """
    gezocht = sleutel(barcode)
    if not gezocht:
        return None
    for b, code in koppelingen.items():
        if sleutel(b) == gezocht:
            return code
    for code in codes:
        if sleutel(code) == gezocht:
            return code
    return None
