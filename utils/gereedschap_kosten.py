"""
Gereedschapskosten per order: berekening (zonder Streamlit, zodat het te testen is).

Boekingen: {"ordernummer", "code", "aantal", ...}; prijzen: {code: prijs per stuk}.
Een gereedschap zonder prijs telt niet mee in de kosten, maar wordt wel gemeld.
"""


def prijzen_van(rijen):
    """[{"code": "X", "prijs": 12.5}] -> {"X": 12.5}."""
    uit = {}
    for r in rijen or []:
        try:
            uit[str(r["code"])] = float(r["prijs"])
        except (KeyError, TypeError, ValueError):
            continue
    return uit


def kosten_per_order(boekingen, prijzen):
    """
    Per ordernummer: {"kosten", "stuks" (aantal geboekt), "boekingen", "zonder_prijs" (codes)}.
    """
    uit = {}
    for b in boekingen or []:
        order = str(b.get("ordernummer") or "").strip()
        if not order:
            continue
        regel = uit.setdefault(
            order, {"kosten": 0.0, "stuks": 0.0, "boekingen": 0, "zonder_prijs": set()}
        )
        aantal = float(b.get("aantal") or 0)
        regel["stuks"] += aantal
        regel["boekingen"] += 1
        prijs = prijzen.get(str(b.get("code")))
        if prijs is None:
            regel["zonder_prijs"].add(str(b.get("code")))
        else:
            regel["kosten"] += aantal * prijs
    return uit


def kosten_per_stuk(kosten, gereed):
    """Gereedschapskosten per gemaakt product; None als er nog niets gereed is."""
    if not gereed or gereed <= 0:
        return None
    return kosten / gereed
