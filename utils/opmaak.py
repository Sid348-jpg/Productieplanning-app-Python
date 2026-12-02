# Getallen en bedragen netjes in Nederlandse notatie.


def getal_nl(waarde, decimalen=0):
    """1234.5 -> '1.234,5' (punt voor duizendtallen, komma voor decimalen)."""
    if waarde is None:
        return "-"
    tekst = f"{waarde:,.{decimalen}f}"
    return tekst.replace(",", "#").replace(".", ",").replace("#", ".")


def euro(waarde, decimalen=2):
    """1234.5 -> '€ 1.234,50'; None -> '-'."""
    if waarde is None:
        return "-"
    teken = "-" if waarde < 0 else ""
    return f"{teken}€ {getal_nl(abs(waarde), decimalen)}"
