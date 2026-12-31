"""
Kaarten en tegels voor de Productieplanning (paginas/planning.py) in de nieuwe stijl
(utils/kaart_stijl.py): capaciteit per machinegroep of machine als kaart met balken,
en elke bewerking als tegel.
"""

from utils import kaart_stijl as ks
from utils.status import GEREED, GESTOPT, IN_PRODUCTIE, ONDERHOUD, STORING
from utils.tabel_stijl import PIL_PRIO, PIL_ROOD, PIL_STATUS

BLAUW = "#185fa5"
# Tekens vóór de status weg: de kleur van de pil zegt genoeg
_WEG = ["🟢 ", "🟠 ", "🟣 ", "✅ ", "🔴 ", "🔧 "]


def status_tekst(status):
    for teken in _WEG:
        status = status.replace(teken, "")
    return status


def bezetting_kleur(pct):
    """Kleur van de bezetting: rood boven 100%, oranje vanaf 85%, anders groen."""
    if pct > 100:
        return ks.ROOD
    if pct >= 85:
        return ks.ORANJE
    return ks.GROEN


def zwaarste_kleur(kleuren):
    """De 'ergste' kleur uit een lijst (rood > oranje > groen > grijs), voor de lamp."""
    for kleur in (ks.ROOD, ks.ORANJE, ks.GROEN):
        if kleur in kleuren:
            return kleur
    return ks.GRIJS


def machine_lamp(statussen, melding=False):
    """Lamp van een machine uit de statussen van haar bewerkingen:
    storing rood, onderhoud blauw, open melding (draait door) oranje,
    in productie groen, gestopt donkerblauw, anders grijs."""
    statussen = set(statussen)
    for status, kleur in ((STORING, ks.ROOD), (ONDERHOUD, BLAUW)):
        if status in statussen:
            return kleur
    if melding:
        return ks.ORANJE
    for status, kleur in ((IN_PRODUCTIE, ks.GROEN), (GESTOPT, ks.DONKERBLAUW)):
        if status in statussen:
            return kleur
    return ks.GRIJS


def robot_lamp(status, in_aanbouw=False):
    """Lamp van een robot: storing rood, onderhoud blauw, in aanbouw grijs, anders groen (werkt)."""
    lamp = machine_lamp([status])
    if lamp == ks.GRIJS and not in_aanbouw:
        return ks.GROEN
    return lamp


ROBOT_LAMP_UITLEG = {
    ks.ROOD: "lamp rood = storing",
    BLAUW: "lamp blauw = onderhoud",
    ks.GROEN: "lamp groen = werkt",
    ks.GRIJS: "lamp grijs = under construction (nog niet in gebruik)",
}

LAMP_UITLEG = {
    ks.ROOD: "lamp rood = storing",
    BLAUW: "lamp blauw = onderhoud",
    ks.GROEN: "lamp groen = in productie",
    ks.ORANJE: "lamp oranje = melding, draait door",
    ks.DONKERBLAUW: "lamp donkerblauw = order gestopt",
    ks.GRIJS: "lamp grijs = niets gestart",
}


def capaciteit_kaart(naam, soort, capa, reserve, achterstand, weken):
    """
    Kaart met de capaciteit van een machinegroep of machine.
    weken: [(label, uren, pct of None, stil, is_nu)]; pct None = geen capaciteit (reserve).
    """
    kleuren = []
    balken = ""
    for label, uren, pct, stil, nu in weken:
        if stil:
            kleuren.append(ks.GRIJS)
            balken += ks.week_balk(label, uren, None, ks.GRIJS, nu=nu, stil=True)
        elif pct is None:
            balken += ks.week_balk(label, uren, None, ks.GRIJS, nu=nu)
        else:
            kleur = bezetting_kleur(pct)
            kleuren.append(kleur)
            balken += ks.week_balk(label, uren, pct, kleur, nu=nu)
    if achterstand > 0:
        kleuren.append(ks.ROOD)
        badge = f"<span class='ks-badge rood'>Achterstand {ks.getal(achterstand)} u</span>"
    else:
        badge = "<span class='ks-badge groen'>Geen achterstand</span>"
    lamp = zwaarste_kleur(kleuren)
    sub = "Reservemachine (telt met 0 uur)" if reserve else f"Capaciteit {capa:.0f} u per week"
    return (f"<div class='ks-kaart' style='border-color:{lamp}'>"
            + ks.kaartkop(naam, sub, ks.machine_plaatje(soort, lamp), extra=badge)
            + balken + "</div>")


def order_tegel(regel, weken, huidige_label):
    """
    Tegel van één bewerking. regel: dict met artikel, productienr, omschrijving, status,
    prio, overgeslagen (lijst), start, achterstand (uren), naar_voren [(week, uren)],
    te_laat (uren). weken: [(label, uren)].
    """
    status = regel.get("status") or ""
    gereed = status == GEREED
    pillen = ""
    overgeslagen = regel.get("overgeslagen") or []
    if overgeslagen:
        tekst = "⚠ " + overgeslagen[0] + (f" +{len(overgeslagen) - 1}" if len(overgeslagen) > 1 else "")
        pillen += (f"<span title='{ks.e('Overgeslagen stap: ' + ', '.join(overgeslagen))}'>"
                   f"{ks.pil(tekst, *PIL_ROOD)}</span>")
    prio = regel.get("prio") or ""
    if prio and not gereed:
        pillen += ks.pil(prio, *PIL_PRIO.get(prio, ("#eceff1", "#455a64")))
    if status:
        tekst = status_tekst(regel.get("status_tekst") or status)
        pillen += ks.pil(tekst, *PIL_STATUS.get(status, ("#eceff1", "#455a64")))
    streep = PIL_STATUS.get(status, (None, "#d6d8dc"))[1]

    chips = ""
    if regel.get("achterstand", 0) > 0:
        chips += ks.chip(f"Achterstand {ks.getal(regel['achterstand'])} u", "rood")
    for label, uren in weken:
        if uren > 0:
            kort = label.replace(" (nu)", "")
            chips += ks.chip(f"{ks.e(kort)} · <b>{ks.getal(uren)} u</b>",
                             "nu" if label == huidige_label else "")
    for label, uren in regel.get("naar_voren") or []:
        kort = label.replace(" (nu)", "")
        chips += ks.chip(f"{ks.getal(uren)} u naar voren uit {ks.e(kort)}", "oranje")
    if regel.get("te_laat", 0) > 0:
        chips += ks.chip(f"Niet op tijd haalbaar: {ks.getal(regel['te_laat'])} u", "rood")
    if regel.get("start"):
        chips += ks.chip(f"Start volgend {ks.e(regel['start'])}")

    sub = ks.e(regel.get("omschrijving") or "")
    if regel.get("productienr"):
        sub += f" · order {ks.e(regel['productienr'])}"
    return (f"<div class='ks-tegel{' gereed' if gereed else ''}' style='border-left-color:{streep}'>"
            f"<div class='ks-tegelkop'><div><div class='ks-art'>{ks.e(regel.get('artikel'))}</div>"
            f"<div class='ks-sub'>{sub}</div></div><div class='ks-pillen'>{pillen}</div></div>"
            f"<div class='ks-chips'>{chips}</div></div>")
