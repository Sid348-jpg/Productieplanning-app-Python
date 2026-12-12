"""
Non-conformiteiten (paginas/afkeur.py) in de nieuwe stijl (utils/kaart_stijl.py):
tellers bovenaan en per bewerkingsplaats een kaart met een tegel per order.
"""

from utils import kaart_stijl as ks
from utils.startscherm import soort_van


def procent(afkeur, goed):
    totaal = afkeur + goed
    return afkeur / totaal * 100 if totaal > 0 else 0.0


def toon_procent(p):
    return f"{p:.1f}".replace(".", ",") + "%"


def toon_euro(bedrag):
    return f"€ {ks.getal(bedrag, 2)}"


def kleur_voor(p):
    """Groen onder 5%, oranje 5-10%, rood vanaf 10% afkeur."""
    if p < 5:
        return ks.GROEN
    if p < 10:
        return ks.ORANJE
    return ks.ROOD


def tellers_html(aantal, eenheid, goed, afkeur, kosten):
    p = procent(afkeur, goed)

    def teller(titel, waarde, kleur, sub):
        return (f"<div class='ks-teller' style='border-color:{kleur}'><div class='ks-sub'>{titel}</div>"
                f"<div class='ks-groot' style='color:{kleur}'>{waarde}</div><div class='ks-sub'>{sub}</div></div>")
    return ("<div class='ks-tegels'>"
            + teller("Geproduceerd", ks.getal(goed + afkeur, 0), ks.INKT, f"{aantal} {ks.e(eenheid)}")
            + teller("Goed", ks.getal(goed, 0), ks.GROEN, "onderdelen")
            + teller("Afkeur", toon_procent(p), kleur_voor(p), f"{ks.getal(afkeur, 0)} onderdelen")
            + teller("Afkeurkosten", toon_euro(kosten), ks.ROOD if kosten else ks.GRIJS, "kostprijs × afkeur")
            + "</div>")


def order_tegel(o):
    """Tegel van één order (o: dict uit de berekening op de pagina)."""
    p = procent(o["afkeur"], o["goed"])
    kleur = kleur_voor(p)
    chips = (ks.chip(f"Goed <b>{ks.getal(o['goed'], 0)}</b>")
             + ks.chip(f"Afkeur <b>{ks.getal(o['afkeur'], 0)}</b>", "rood" if o["afkeur"] else "")
             + ks.chip(f"Kosten {toon_euro(o['kosten'])}"))
    for naam, aantal in o["oorzaken"].items():
        chips += ks.chip(f"{ks.e(naam)}: {aantal}")
    if o["operators"]:
        chips += ks.chip(f"Operator {ks.e(', '.join(o['operators']))}")
    if o["meetrapporten"]:
        chips += ks.chip(f"📄 {len(o['meetrapporten'])} meetrapport(en)")
    return (f"<div class='ks-tegel{' gereed' if o['gereed'] else ''}' style='border-left-color:{kleur}'>"
            f"<div class='ks-tegelkop'><div><div class='ks-art'>{ks.e(o['artikelnummer'])}</div>"
            f"<div class='ks-sub'>order {ks.e(o['productieordernr'])}</div></div>"
            f"<div class='ks-pillen'>{ks.pil(toon_procent(p) + ' afkeur', kleur, '#fff')}</div></div>"
            f"<div class='ks-chips'>{chips}</div></div>")


def machine_kaart(plaats, naam, orders):
    """Kaart per bewerkingsplaats: tekening (lamp = afkeur van de machine) en de orders."""
    goed = sum(o["goed"] for o in orders)
    afkeur = sum(o["afkeur"] for o in orders)
    p = procent(afkeur, goed)
    kleur = kleur_voor(p)
    sub = (f"{len(orders)} order(s) · {ks.getal(goed + afkeur, 0)} gemaakt · "
           f"<b style='color:{kleur}'>{toon_procent(p)} afkeur</b>")
    plaatje = ks.machine_plaatje(soort_van(plaats), kleur) if plaats else ""
    return (f"<div class='ks-kaart' style='border-color:{kleur}'>"
            + ks.kaartkop(naam, sub, plaatje, klein=True)
            + "".join(order_tegel(o) for o in orders) + "</div>")
