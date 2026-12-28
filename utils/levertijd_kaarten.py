"""
Kaarten voor de pagina Levertijd berekenen (paginas/levertijd.py) in de nieuwe stijl
(utils/kaart_stijl.py), zoals het goedgekeurde ontwerp in tools/ontwerp_levertijd.
Zuivere functies: uitkomst van utils/levertijd.bereken erin, HTML eruit. Alle tekst die
van buiten komt gaat door ks.e().
"""

import datetime as dt

from data.bewerkingsplaatsen import omschrijving_van, volgorde_van
from utils import kaart_stijl as ks
from utils.levertijd import KNELPUNT_VANAF
from utils.startscherm import soort_van

BLAUW = "#185fa5"
GEPLAND = "#aab1b9"
MIN_WEKEN_TIJDLIJN = 8  # zoveel weken minstens in de tijdlijn, zoals in het ontwerp
MIN_WEKEN_BEZETTING = 7

# Kleur per stap (de eerste vier zoals in het ontwerp)
STAP_KLEUR = {
    "Draaien": BLAUW, "Vertanden": "#0b6f65", "Frezen": "#6d4aa8", "Wassen": "#5d7183",
    "Emag / Eisele": "#7a5200", "Brootsen": "#a03a6b", "Afpersen": "#3f6212",
}
UITBESTEDING_KLEUR = "#b85400"
ANDERE_KLEUR = "#455a64"

_DAGEN = ["ma", "di", "wo", "do", "vr", "za", "zo"]
_MAANDEN = ["jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec"]

PIL_GOED = ("#e3f4e8", "#1e6b35")
PIL_LATER = ("#fbeaea", "#8a1c22")
PIL_GRIJS = ("#eceff1", "#455a64")
PIL_GEEL = ("#fff3cd", "#664d03")

CSS = f"""
<style>
.st-key-ks_kaart_lt_bestand [data-testid="stText"] {{ font-size:13px; color:#666; }}
.lt-h {{ font-size:19px; font-weight:700; color:{ks.INKT}; line-height:1.3; margin-bottom:2px; }}
.lt-sub {{ font-size:13px; color:#666; margin-bottom:12px; }}
.lt-tegels .ks-teller {{ font-size:13px; color:#666; }}
.lt-tegels b {{ display:block; font-size:27px; line-height:1.3; color:{ks.INKT}; overflow-wrap:anywhere; }}
.lt-kop, .lt-order {{ display:grid; grid-template-columns:170px minmax(0,1fr) 200px; column-gap:16px; }}
.lt-kop .lt-weken {{ grid-column:2; }}
.lt-weken {{ display:grid; grid-template-columns:repeat(var(--n),minmax(0,1fr)); font-size:12px; color:#666;
    white-space:nowrap; }}
.lt-weken b {{ color:{ks.ROOD}; }}
.lt-order {{ border-top:1px solid #e3e5e8; padding:12px 0; align-items:center; font-size:13px; color:#444;
    grid-template-areas:"inf tijd uit"; }}
.lt-order:has(details[open]) {{ align-items:start; }}
.lt-inf {{ grid-area:inf; min-width:0; overflow-wrap:anywhere; }}
.lt-tijd {{ grid-area:tijd; min-width:0; }}
.lt-uit {{ grid-area:uit; }}
.lt-inf b {{ font-size:16px; color:{ks.INKT}; }}
.lt-inf span, .lt-uit > span:not(.ks-pil), .lt-uit > small {{ display:block; font-size:13px; color:#555; }}
.lt-uit strong {{ display:block; font-size:22px; line-height:1.25; color:{ks.INKT}; }}
.lt-uit .ks-pil {{ margin-top:4px; font-weight:700; }}
.lt-strook .lt-weken {{ display:none; }}
.lt-baan {{ position:relative; height:44px; background:#f7f8f9; border-radius:8px; }}
.lt-lijnen {{ position:absolute; inset:0; display:grid; grid-template-columns:repeat(var(--n),minmax(0,1fr)); }}
.lt-lijnen i {{ border-left:1px solid #dcdfe3; }}
.lt-blok {{ position:absolute; top:8px; height:28px; border-radius:6px; color:#fff; font-size:12px;
    line-height:28px; font-weight:600; text-align:center; white-space:nowrap; overflow:hidden;
    box-sizing:border-box; container-type:inline-size; }}
.lt-blok span {{ display:none; }}
@container (min-width:72px) {{ .lt-blok .kort {{ display:inline; }} }}
@container (min-width:150px) {{ .lt-blok .kort {{ display:none; }} .lt-blok .lang {{ display:inline; }} }}
.lt-mat {{ background:repeating-linear-gradient(45deg,#e4e6ea 0 6px,#f1f2f4 6px 12px); color:#444;
    border:1px solid #cfd3d8; line-height:26px; }}
.lt-lever {{ position:absolute; top:0; height:44px; width:4px; background:{ks.ROOD}; border-radius:2px;
    margin-left:-2px; }}
.lt-acties {{ display:flex; flex-wrap:wrap; gap:2px 22px; margin-top:6px; }}
.lt-acties em {{ font-style:normal; color:#777; }}
.lt-mist {{ background:#fff8e6; border:1px solid #f0dca0; border-radius:8px; padding:8px 12px; color:#664d03; }}
.lt-mist ul {{ margin:2px 0 0; padding-left:18px; }}
.lt-mist li {{ font-size:13px; margin:2px 0; }}
.lt-details {{ margin-top:6px; }}
.lt-details summary {{ cursor:pointer; color:{BLAUW}; font-weight:600; padding:4px 0; }}
.lt-schuif {{ overflow-x:auto; max-width:100%; }}
.lt-tijden {{ border-collapse:collapse; font-size:13px; }}
.lt-tijden th, .lt-tijden td {{ text-align:left; padding:3px 14px 3px 0; white-space:nowrap; border:none;
    border-bottom:1px solid #eceef0; }}
.lt-tijden td:last-child {{ white-space:normal; min-width:170px; }}
.lt-tijden th {{ color:#666; font-weight:400; }}
.lt-legenda {{ display:flex; flex-wrap:wrap; gap:6px 18px; font-size:13px; color:#444; margin-top:10px; }}
.lt-legenda i {{ display:inline-block; width:14px; height:12px; border-radius:3px; margin-right:6px;
    vertical-align:-1px; box-sizing:border-box; }}
.lt-twee {{ display:grid; grid-template-columns:minmax(0,1fr) 300px; gap:16px; align-items:stretch; }}
.lt-bezet {{ width:100%; min-width:calc(210px + var(--n) * 84px); border-collapse:separate; border-spacing:0; table-layout:fixed; }}
.lt-bezet th, .lt-bezet td {{ border:none; border-top:1px solid #eceef0; padding:7px 5px; font-size:12.5px;
    text-align:left; font-weight:400; vertical-align:middle; white-space:nowrap; }}
.lt-bezet thead th {{ color:#666; }}
.lt-bezet th:first-child {{ width:210px; position:sticky; left:0; background:#fff; z-index:1; padding-left:0; }}
.lt-machine {{ display:flex; gap:8px; align-items:center; font-size:13px; color:{ks.INKT}; }}
.lt-machine > div:last-child {{ min-width:0; overflow:hidden; text-overflow:ellipsis; }}
.lt-machine span {{ display:block; font-size:12px; color:#666; }}
.lt-plaatje {{ width:46px; flex:none; }}
.lt-bak {{ height:12px; background:#eef0f3; border:1px solid #dfe2e6; border-radius:99px; overflow:hidden;
    display:flex; margin-bottom:3px; position:relative; box-sizing:border-box; }}
.lt-bak i {{ height:100%; flex:none; }}
.lt-bak u {{ position:absolute; top:0; bottom:0; width:2px; background:{ks.ROOD}; }}
.lt-bezet em {{ font-style:normal; font-weight:600; color:{BLAUW}; margin-left:5px; }}
.lt-wip {{ display:grid; grid-template-columns:44px minmax(0,1fr) 30px; gap:8px; align-items:center; margin:11px 0;
    font-size:13px; color:{ks.INKT}; }}
.lt-wip .lt-bak {{ height:16px; margin:0; border-radius:5px; }}
.lt-let {{ font-size:13px; color:#664d03; background:#fff3cd; border-radius:8px; padding:6px 10px; margin-top:10px; }}
@media (max-width:1150px) {{ .lt-twee {{ grid-template-columns:minmax(0,1fr); }} }}
/* Telefoon en tablet: per order onder elkaar; de tijdlijn schuift binnen de kaart */
@media (max-width:900px) {{
    .lt-kop {{ display:none; }}
    .lt-tegels {{ grid-template-columns:repeat(2,minmax(0,1fr)); }}
    :is(.st-key-ks_kaart_lt_bestand, .st-key-lt_onder, .st-key-ks_kaart_lt_wip) [data-testid="stHorizontalBlock"] {{
        flex-wrap:wrap; }}
    :is(.st-key-ks_kaart_lt_bestand, .st-key-lt_onder, .st-key-ks_kaart_lt_wip) [data-testid="stColumn"] {{
        flex:1 1 100%; min-width:100%; }}
    .lt-order {{ grid-template-columns:minmax(0,1fr) auto; row-gap:10px; align-items:start;
        grid-template-areas:"inf uit" "tijd tijd"; }}
    .lt-strook {{ overflow-x:auto; padding-bottom:4px; }}
    .lt-strook .lt-weken {{ display:grid; margin-bottom:3px; }}
    .lt-strook > div {{ min-width:calc(var(--n) * 62px); }}
}}
@media (max-width:640px) {{
    .lt-order {{ grid-template-columns:minmax(0,1fr); grid-template-areas:"inf" "uit" "tijd"; }}
    .lt-tegels b {{ font-size:21px; }}
    .lt-bezet {{ min-width:calc(130px + var(--n) * 84px); }}
    .lt-bezet th:first-child {{ width:130px; white-space:normal; }}
    .lt-plaatje {{ display:none; }}
}}
</style>
"""


# ---------------- Hulpjes ----------------
def datum(d, vandaag=None):
    """Korte datum, bijv. 'vr 12 feb'; met jaartal als die ver weg of voorbij is."""
    if d is None:
        return "-"
    tekst = f"{_DAGEN[d.weekday()]} {d.day} {_MAANDEN[d.month - 1]}"
    if vandaag is not None and not 0 <= (d - vandaag).days <= 300 and d.year != vandaag.year:
        tekst += f" {d.year}"
    return tekst


def werkdagen(aantal):
    return f"{aantal} werkdag{'' if aantal == 1 else 'en'}"


def _dagen_tekst(dagen):
    """Werkdagen, met een decimaal als dat nodig is: '5 werkdagen', '1,5 werkdagen'."""
    return "1 werkdag" if dagen == 1 else f"{ks.getal(dagen, 0 if float(dagen).is_integer() else 1)} werkdagen"


def uren(waarde):
    """Uren zonder decimalen; heel kleine aantallen met één."""
    waarde = waarde or 0
    return ks.getal(waarde, 1 if 0 < waarde < 1 else 0)


def week_van(d):
    jaar, week, _ = d.isocalendar()
    return f"{jaar}-{week:02d}"


def week_naam(week):
    """'2027-02' -> 'wk 2'."""
    return f"wk {int(week.split('-')[1])}"


def _maandag(week):
    jaar, nummer = week.split("-")
    return dt.date.fromisocalendar(int(jaar), int(nummer), 1)


def plek(d, weken, eind=False):
    """
    Plaats van een datum in de tijdlijn in procenten; elke week telt vijf werkdagen.
    eind=True: het einde van die dag. Zaterdag en zondag vallen op het einde van de week.
    """
    dagen = (d - _maandag(weken[0])).days
    werkdag = dagen // 7 * 5 + min(dagen % 7 + (1 if eind else 0), 5)
    return max(0.0, min(100.0, 100 * werkdag / (5 * len(weken))))


def _tot_en_met(alle, laatste, minstens):
    """De weken tot en met de laatste week die nodig is, en altijd minstens een vast aantal."""
    nodig = [i + 1 for i, w in enumerate(alle) if laatste and w <= laatste]
    return alle[:max(minstens, max(nodig, default=0))]


def weken_tijdlijn(uitkomst):
    laatste = max((week_van(o["leverdatum"]) for o in uitkomst["orders"] if o.get("leverdatum")), default=None)
    return _tot_en_met(uitkomst["weken"], laatste, MIN_WEKEN_TIJDLIJN)


def weken_bezetting(uitkomst):
    """Weken voor de bezetting en de WIP: tot de laatste week met iets nieuws erin."""
    nieuw = {w for per_week in uitkomst["bezetting"].values() for w, c in per_week.items() if c.get("nieuw")}
    nieuw |= {w for w, c in uitkomst["wip"].items() if c.get("nieuw")}
    return _tot_en_met(uitkomst["weken"], max(nieuw, default=None), MIN_WEKEN_BEZETTING)


def machine_uren(orders):
    return sum(s.get("uren") or 0 for o in orders for s in o.get("stappen") or [] if s.get("soort") == "machine")


def _legenda(items):
    """items: [(stijl van het blokje, tekst)]."""
    return "<div class='lt-legenda'>" + "".join(
        f"<span><i style='{stijl}'></i>{ks.e(tekst)}</span>" for stijl, tekst in items) + "</div>"


def _kop(titel, sub):
    return (f"<div class='lt-h' role='heading' aria-level='2'>{ks.e(titel)}</div>"
            f"<div class='lt-sub'>{ks.e(sub)}</div>")


# ---------------- Kengetallen ----------------
def tegels_html(uitkomst):
    """De vier kengetallen; zonder orders alleen wat over de huidige planning gaat."""
    kpi = uitkomst["kpi"]
    heeft_orders = bool(uitkomst["orders"])
    zonder = "nog geen orders ingelezen"
    knelpunt = kpi.get("knelpunt")
    tot = kpi.get("knelpunt_tot_week")
    wip_max = uitkomst.get("wip_max")
    grens = f"{100 * KNELPUNT_VANAF:.0f}%"
    # Op tijd kan alleen bij orders met een gewenste datum
    zonder_datum = kpi["totaal"] - kpi["met_datum"]
    op_tijd = "orders op de gewenste datum" + (f" ({zonder_datum} zonder gewenste datum)" if zonder_datum else "")
    tegels = [
        ("Op tijd haalbaar", f"{kpi['op_tijd']} van {kpi['met_datum']}" if heeft_orders else "-",
         op_tijd if heeft_orders else zonder),
        ("Knelpunt", f"{knelpunt} {omschrijving_van(knelpunt)}".strip() if knelpunt else "Geen",
         f"boven {grens} tot en met week {int(tot.split('-')[1])}" if knelpunt and tot
         else f"geen machine boven {grens}"),
        ("Wachttijd op de vloer",
         f"{kpi['wacht_voorstel']} dag{'' if kpi['wacht_voorstel'] == 1 else 'en'}" if heeft_orders else "-",
         f"bij direct starten {kpi['wacht_direct']} dagen (alle orders samen)" if heeft_orders else zonder),
        ("WIP, hoogste week", f"{kpi['wip_hoogste']} order{'' if kpi['wip_hoogste'] == 1 else 's'}",
         f"maximaal {wip_max}" if wip_max is not None else "maximum nog niet bepaald"),
    ]
    return "<div class='ks-tegels lt-tegels'>" + "".join(
        f"<div class='ks-teller'>{ks.e(naam)}<b>{ks.e(waarde)}</b>{ks.e(sub)}</div>" for naam, waarde, sub in tegels
    ) + "</div>"


# ---------------- Voorstel per order ----------------
def _blok(blok, weken, vandaag):
    links = plek(blok["start"], weken)
    breedte = max(plek(blok["eind"], weken, eind=True) - links, 0.4)
    periode = f"{datum(blok['start'], vandaag)} t/m {datum(blok['eind'], vandaag)}"
    stap, plaats = blok.get("stap") or "", blok.get("plaats") or ""
    if blok["soort"] == "materiaal":
        klasse, kleur, kort, lang, titel = "lt-blok lt-mat", "", "materiaal", "materiaal", "Wachten op materiaal"
    elif blok["soort"] == "uitbesteding":
        naam = stap or plaats
        klasse, kleur, kort, lang, titel = "lt-blok", UITBESTEDING_KLEUR, naam, f"Uitbesteding · {naam}", \
            f"Uitbesteding {naam}"
    else:
        klasse, kleur = "lt-blok", STAP_KLEUR.get(stap, ANDERE_KLEUR)
        kort = f"{plaats} · {uren(blok.get('uren'))} u"
        lang = f"{stap} · {kort}" if stap else kort
        titel = lang
    achter = f";background:{kleur}" if kleur else ""
    return (f"<div class='{klasse}' title='{ks.e(titel)}, {ks.e(periode)}' "
            f"style='left:{links:.2f}%;width:{breedte:.2f}%{achter}'>"
            f"<span class='kort'>{ks.e(kort)}</span><span class='lang'>{ks.e(lang)}</span></div>")


def _weken_html(weken):
    # Veel weken: niet elke week een naam, anders lopen ze in elkaar over
    stap = 1 if len(weken) <= 16 else 2
    return f"<div class='lt-weken' style='--n:{len(weken)}'>" + "".join(
        f"<span>{f'<b>{week_naam(w)} (nu)</b>' if i == 0 else (week_naam(w) if i % stap == 0 else '')}</span>"
        for i, w in enumerate(weken)) + "</div>"


def _materiaal_tekst(order, vandaag):
    if order.get("materiaal_bestellen"):
        return f"Materiaal bestellen: <b>{datum(order['materiaal_bestellen'], vandaag)}</b>"
    if order.get("materiaal_op_voorraad"):
        return "Materiaal op voorraad"
    return "Materiaal gerekend als op voorraad"


def _tijden_html(order):
    """Uitklapregel met de gebruikte tijden: hoeveel dagen, uit hoeveel waarnemingen en welke bron."""
    normen = order.get("gebruikte_normen")
    if not normen:
        return ""
    voorrang = "<div>Eerst ingepland: order met een 2e bewerking of uitbesteding.</div>" if order.get("voorrang") else ""
    rijen = "".join(
        f"<tr><td>{ks.e(n['wat'])}</td><td>{_dagen_tekst(n['dagen'])}</td>"
        f"<td>{ks.e(n['aantal'])}</td><td>{ks.e(n['bron'])}</td></tr>" for n in normen)
    return ("<details class='lt-details'><summary>Gebruikte tijden</summary>"
            f"{voorrang}<div class='lt-schuif'><table class='lt-tijden'><tr><th>Tijd</th><th>Duur</th><th>Waarnemingen</th><th>Bron</th></tr>"
            f"{rijen}</table></div></details>")


def order_html(order, weken, vandaag):
    """Eén order: gegevens, tijdlijn en voorgestelde leverdatum, of wat er nog ontbreekt."""
    artikel, nummer = order.get("artikel"), order.get("order")
    regels = [order.get("omschrijving"), f"{ks.getal(order.get('aantal') or 0, 0)} stuks"]
    inf = (f"<div class='lt-inf'><b>{ks.e(artikel or nummer)}</b>"
           f"<span>{' · '.join(ks.e(r) for r in regels if r)}</span>"
           + (f"<span>Order {ks.e(nummer)}</span>" if artikel and nummer else "")
           + (f"<span>Bemet rekent {werkdagen(order['bemet_werkdagen'])}</span>" if order.get("bemet_werkdagen") else "")
           + (f"<span>Uren uit {order['eerdere_orders']} eerdere order{'' if order['eerdere_orders'] == 1 else 's'}</span>"
              if order.get("eerdere_orders") else "")
           + f"<span>Gewenst: {datum(order['gewenst'], vandaag) if order.get('gewenst') else 'geen datum'}</span></div>")
    tijden = _tijden_html(order)

    if order.get("status") != "ok":
        if order.get("status") == "onvolledig":
            pil, kop = "Gegevens ontbreken", "Geen datum berekend. Dit ontbreekt nog:"
        else:
            pil, kop = "Past niet", "Geen datum berekend:"
        punten = "".join(f"<li>{ks.e(t)}</li>" for t in [*(order.get("ontbreekt") or []), order.get("reden")] if t)
        return (f"<div class='lt-order'>{inf}<div class='lt-tijd'><div class='lt-mist'><b>{kop}</b>"
                f"{f'<ul>{punten}</ul>' if punten else ''}</div>{tijden}</div>"
                f"<div class='lt-uit'><small>Voorgestelde leverdatum</small><strong>Geen datum</strong>"
                f"{ks.pil(pil, *PIL_GEEL)}</div></div>")

    lijnen = "<i></i>" * len(weken)
    blokken = "".join(_blok(b, weken, vandaag) for b in order["blokken"])
    lever = f"<div class='lt-lever' style='left:{plek(order['leverdatum'], weken, eind=True):.2f}%'></div>"
    strook = (f"<div class='lt-strook' style='--n:{len(weken)}'>{_weken_html(weken)}"
              f"<div class='lt-baan'><div class='lt-lijnen' style='--n:{len(weken)}'>{lijnen}</div>{blokken}{lever}</div></div>")

    acties = [
        _materiaal_tekst(order, vandaag),
        f"Eerste machine starten: <b>{datum(order['eerste_start'], vandaag)}</b>" if order.get("eerste_start") else "",
        f"Wachttijd op de vloer: <b>{werkdagen(order['wacht_voorstel'])}</b> "
        f"<em>(direct starten: {order['wacht_direct']})</em>",
    ]
    if order.get("wip_verschoven"):
        acties.append(f"Start <b>{werkdagen(abs(order['wip_verschoven']))}</b> "
                      f"{'later' if order['wip_verschoven'] > 0 else 'eerder'} door de maximale WIP"
                      f" ({ks.e(' en '.join(order.get('wip_vol') or []))})")

    later = order.get("dagen_later")
    if later is None:
        pil = ks.pil("Geen gewenste datum", *PIL_GRIJS)
    elif later <= 0:
        pil = ks.pil("Op tijd haalbaar", *PIL_GOED)
    else:
        pil = ks.pil(f"{later} dag{'' if later == 1 else 'en'} later dan gewenst", *PIL_LATER)
    uit = (f"<div class='lt-uit'><small>Voorgestelde leverdatum</small>"
           f"<strong>{datum(order['leverdatum'], vandaag)}</strong>"
           f"<span>levertijd {werkdagen(order['levertijd_werkdagen'])}</span>{pil}</div>")
    return (f"<div class='lt-order'>{inf}<div class='lt-tijd'>{strook}<div class='lt-acties'>"
            + "".join(f"<span>{a}</span>" for a in acties if a) + f"</div>{tijden}</div>{uit}</div>")


def overig_html(orders, vandaag):
    """Kaart met de orders die niet door de verspaning gaan: alleen tonen, geen leverdatum."""
    rijen = "".join(
        f"<tr><td>{ks.e(o.get('artikel'))}</td><td>{ks.e(o.get('omschrijving'))}</td>"
        f"<td>{ks.getal(o.get('aantal') or 0, 0)}</td>"
        f"<td>{datum(o['gewenst'], vandaag) if o.get('gewenst') else 'geen datum'}</td>"
        f"<td>{werkdagen(o['bemet_werkdagen']) if o.get('bemet_werkdagen') else '-'}</td></tr>" for o in orders)
    return ("<div class='ks-kaart'>"
            + _kop("Niet via verspaning", "Deze orders gaan niet door de verspaning en krijgen hier geen leverdatum.")
            + "<div class='lt-schuif'><table class='lt-tijden'><tr><th>Artikel</th><th>Omschrijving</th><th>Aantal</th>"
            f"<th>Gewenst</th><th>Bemet rekent</th></tr>{rijen}</table></div></div>")


def voorstel_html(uitkomst):
    """Kaart 'Voorstel per order' met de tijdlijn per week."""
    weken = weken_tijdlijn(uitkomst)
    blokken = [b for o in uitkomst["orders"] if o.get("status") == "ok" for b in o["blokken"]]
    legenda = []
    if any(b["soort"] == "materiaal" for b in blokken):
        legenda.append(("background:repeating-linear-gradient(45deg,#e4e6ea 0 3px,#f8f8f9 3px 6px);"
                        "border:1px solid #cfd3d8", "Wachten op materiaal"))
    stappen = {b.get("stap") or "Andere machine" for b in blokken if b["soort"] == "machine"}
    volgorde = list(STAP_KLEUR)
    for stap in sorted(stappen, key=lambda s: (volgorde.index(s) if s in volgorde else 99, s)):
        legenda.append((f"background:{STAP_KLEUR.get(stap, ANDERE_KLEUR)}", stap))
    if any(b["soort"] == "uitbesteding" for b in blokken):
        legenda.append((f"background:{UITBESTEDING_KLEUR}", "Uitbesteding"))
    if blokken:
        legenda.append((f"background:{ks.ROOD};width:4px", "Voorgestelde leverdatum"))
    return ("<div class='ks-kaart'>"
            + _kop("Voorstel per order", "Een order start pas als de volgende machine bijna vrij is. "
                                         "Zo ligt er minder op de vloer te wachten.")
            + (f"<div class='lt-kop'>{_weken_html(weken)}</div>" if blokken else "")
            + "".join(order_html(o, weken, uitkomst["vandaag"]) for o in uitkomst["orders"])
            + (_legenda(legenda) if legenda else "") + "</div>")


# ---------------- Machinebezetting en WIP ----------------
def _cel(cel):
    capa, gepland, nieuw = (cel.get(k) or 0 for k in ("capaciteit", "gepland", "nieuw"))
    if capa <= 0:
        tekst = f"{uren(gepland)} u gepland" if gepland else "geen capaciteit"
        return f"<td><div class='lt-bak'><i class='ks-stil'></i></div><span style='color:#666'>{tekst}</span></td>"
    pct = 100 * (gepland + nieuw) / capa
    # Een half procent speling, zodat afronden geen rode 100% geeft
    kleur = "#b3202a" if pct >= 100.5 else ("#9a4d00" if pct >= 85 else "#1e6b35")
    deel = min(100 * gepland / capa, 100)
    erbij = min(100 * nieuw / capa, 100 - deel)
    extra = f"<em>+{uren(nieuw)} u</em>" if nieuw >= .05 else ""
    return (f"<td title='{uren(gepland)} u gepland, {uren(nieuw)} u nieuw, {uren(capa)} u beschikbaar'>"
            f"<div class='lt-bak'><i style='width:{deel:.1f}%;background:{GEPLAND}'></i>"
            f"<i style='width:{erbij:.1f}%;background:{BLAUW}'></i></div>"
            f"<b style='color:{kleur}'>{pct:.0f}%</b>{extra}</td>")


def bezetting_html(uitkomst):
    """Kaart met per machine en week de geplande uren en de nieuwe orders erbij."""
    weken = weken_bezetting(uitkomst)
    heeft_orders = bool(uitkomst["orders"])
    knelpunt = uitkomst["kpi"].get("knelpunt")
    rijen, te_vol = "", False
    for plaats in sorted(uitkomst["bezetting"], key=volgorde_van):
        per_week = uitkomst["bezetting"][plaats]
        hoogste = max((c.get("capaciteit") or 0 for c in per_week.values()), default=0)
        cellen = [per_week.get(w) or {} for w in weken]
        te_vol = te_vol or any(
            (c.get("gepland") or 0) > 1.005 * (c.get("capaciteit") or 0) for c in cellen)
        lamp = ks.ORANJE if plaats == knelpunt else ks.GROEN
        rijen += (f"<tr><th><div class='lt-machine'><div class='lt-plaatje'>"
                  f"{ks.machine_plaatje(soort_van(plaats), lamp)}</div>"
                  f"<div><b>{ks.e(plaats)} {ks.e(omschrijving_van(plaats))}</b>"
                  f"<span>max {uren(hoogste)} u per week</span></div></div></th>"
                  f"{''.join(_cel(c) for c in cellen)}</tr>")
    koppen = "".join(f"<th>{week_naam(w)}</th>" for w in weken)
    items = [(f"background:{GEPLAND}", "Al gepland")]
    if heeft_orders:
        items.append((f"background:{BLAUW}", "Nieuwe orders"))
    let_op = ("<div class='lt-let'>Boven 100%: er is al meer gepland dan er in die week past. De app rekent dat "
              "deze uren doorschuiven naar de weken erna.</div>") if te_vol else ""
    titel = "Machinebezetting met deze orders erbij" if heeft_orders else "Machinebezetting nu"
    inhoud = (f"<div class='lt-schuif'><table class='lt-bezet' style='--n:{len(weken)}'><thead><tr><th></th>{koppen}"
              f"</tr></thead><tbody>{rijen}</tbody></table></div>{_legenda(items)}{let_op}"
              if rijen else "<div class='lt-sub'>Er zijn geen machines met capaciteit gevonden.</div>")
    return ("<div class='ks-kaart' style='margin:0;min-width:0'>"
            + _kop(titel, "De app plant nooit meer dan de maximale capaciteit per week.") + inhoud + "</div>")


def _wip_deel(wip, maximum, weken, met_nieuw, naam):
    """Balk per week met het aantal orders; een streep bij het maximum als dat is ingesteld."""
    aantallen = [((wip.get(w) or {}).get("gepland") or 0, (wip.get(w) or {}).get("nieuw") or 0) for w in weken]
    schaal = 1.1 * max([g + n for g, n in aantallen] + [maximum or 0, 1])
    streep = f"<u style='left:{100 * maximum / schaal:.1f}%'></u>" if maximum is not None else ""
    rijen = "".join(
        f"<div class='lt-wip'><span>{week_naam(w)}</span><div class='lt-bak'>"
        f"<i style='width:{100 * g / schaal:.1f}%;background:{GEPLAND}'></i>"
        f"<i style='width:{100 * n / schaal:.1f}%;background:{BLAUW}'></i>{streep}</div><b>{g + n}</b></div>"
        for w, (g, n) in zip(weken, aantallen))
    items = [(f"background:{GEPLAND}", "Al gepland")]
    if met_nieuw:
        items.append((f"background:{BLAUW}", "Nieuw"))
    if maximum is not None:
        items.append((f"background:{ks.ROOD};width:3px", f"Maximum {maximum}"))
    zonder = ("" if maximum is not None else
              f"<div class='lt-let'>Maximum voor {ks.e(naam)} nog niet bepaald: er geldt nu geen grens.</div>")
    return rijen + _legenda(items) + zonder


def wip_html(uitkomst):
    """Kaart met het aantal orders op de vloer per week: de hele hal en Vertanden."""
    weken, met_nieuw = weken_bezetting(uitkomst), bool(uitkomst["orders"])
    return ("<div class='ks-kaart' style='margin:0;min-width:0'>"
            + _kop("WIP op de vloer", "Aantal gestarte orders per week")
            + _wip_deel(uitkomst["wip"], uitkomst.get("wip_max"), weken, met_nieuw, "de hele hal")
            + "<div style='height:22px'></div>"
            + _kop("Waarvan voor Vertanden", "Gestarte orders die nog vertand moeten worden")
            + _wip_deel(uitkomst.get("wip_vertanden") or {}, uitkomst.get("wip_vertanden_max"), weken, met_nieuw,
                        "Vertanden")
            + "</div>")


def onder_html(uitkomst):
    return f"<div class='lt-twee'>{bezetting_html(uitkomst)}{wip_html(uitkomst)}</div>"
