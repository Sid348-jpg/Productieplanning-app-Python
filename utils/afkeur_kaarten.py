"""
Non-conformiteiten (paginas/afkeur.py) in de nieuwe stijl (utils/kaart_stijl.py):
tellers bovenaan en per artikel een uitklapblok met een tegel per productieorder.
"""

from utils import kaart_stijl as ks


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
    """Tegel van één productieorder binnen een artikel (o: dict uit de berekening op de pagina).
    Het artikelnummer staat al in de kop van het uitklapblok; nooit doorgestreept."""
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
        chips += ks.chip(f"📄 <b>{len(o['meetrapporten'])} meetrapport(en)</b> · tik om te openen", "nu")
    elif o.get("regels"):
        chips += ks.chip("📄 Geen meetrapport · tik om bij te voegen")
    plaats = ", ".join(o["machines"])
    return (f"<div class='ks-tegel' style='border-left-color:{kleur}'>"
            f"<div class='ks-tegelkop'><div><div class='ks-art'>order {ks.e(o['productieordernr'])}</div>"
            f"<div class='ks-sub'>{ks.e(plaats) or 'onbekende machine'}</div></div>"
            f"<div class='ks-pillen'>{ks.pil(toon_procent(p) + ' afkeur', kleur, '#fff')}</div></div>"
            f"<div class='ks-chips'>{chips}</div></div>")


def artikel_label(artikel, orders, eenheid):
    """Kop van het uitklapblok van één artikel (markdown, dus _ en * ontsnapt)."""
    goed = sum(o["goed"] for o in orders)
    afkeur = sum(o["afkeur"] for o in orders)
    kosten = sum(o["kosten"] for o in orders)
    titel = (artikel or "(geen artikelnummer)").replace("_", "\\_").replace("*", "\\*")
    return (f"**{titel}** · {len(orders)} {eenheid} · afkeur {ks.getal(afkeur, 0)} "
            f"({toon_procent(procent(afkeur, goed))}) · {toon_euro(kosten)}")


def per_artikel(orders):
    """[(artikelnummer, orders)]: hoogste afkeurkosten eerst (dan meeste afkeur),
    binnen een artikel de nieuwste order eerst."""
    groepen = {}
    for o in orders:
        groepen.setdefault(o["artikelnummer"], []).append(o)
    return sorted(
        ((a, sorted(lijst, key=lambda o: o["sorteer"], reverse=True)) for a, lijst in groepen.items()),
        key=lambda paar: (-sum(o["kosten"] for o in paar[1]), -sum(o["afkeur"] for o in paar[1]), paar[0]),
    )
