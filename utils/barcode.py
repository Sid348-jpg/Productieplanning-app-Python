"""
Barcodes van gereedschapdoosjes: foto lezen en opzoeken bij welke test (gereedschap) ze horen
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


def zoek_test(barcode, tests):
    """De nieuwste gereedschapstest met deze barcode (de barcode wordt bij 'Test opslaan'
    bij de test bewaard), of None als het getal nog bij geen test hoort."""
    gezocht = sleutel(barcode)
    if not gezocht:
        return None
    gevonden = [t for t in tests or [] if t.get("barcode") and sleutel(t["barcode"]) == gezocht]
    return max(gevonden, key=lambda t: str(t.get("aangemaakt") or ""), default=None)
