"""
Overzicht van de pagina Gereedschap testen: filters en tabelregels.

Los van Streamlit, zodat het met gewone tests te controleren is.
"""

from utils import gereedschap_berekening as bk
from utils import gereedschap_opslag as op

# Filters: (veld in de test, label in de app)
FILTERS = [
    ("bewerking", "Bewerking"),
    ("soort_bewerking", "Soort bewerking"),
    ("artikelnummer", "Artikelnummer"),
    ("leverancier", "Leverancier"),
    ("gereedschap_type", "Type gereedschap"),
    ("operator", "Operator"),
]

# Scorekolommen in de tabel: kolomnaam in bk.SCORE_KOLOMMEN -> veldnaam
SCORE_VELDEN = {
    "Standtijd": "score_standtijd",
    "Kosten/stuk": "score_kosten",
    "Tijd": "score_tijd",
    "Q": "score_q",
}


def filter_opties(tests, veld):
    """Alle waarden die bij dit veld voorkomen (voor de keuzelijst)."""
    return op.unieke_waarden(tests, veld)


def filter_tests(tests, gekozen):
    """Alleen de tests die bij alle gekozen filters passen.

    gekozen: {veld: [waarden]}; een lege lijst betekent "alles".
    """
    def past(t):
        for veld, waarden in gekozen.items():
            if waarden and str(t.get(veld) or "").strip() not in waarden:
                return False
        return True

    return [t for t in tests if past(t)]


def tabel_regels(tests, alle_tests):
    """Eén regel per test voor de tabel. alle_tests is nodig om de benchmark
    te vinden, ook als die zelf weggefilterd is."""
    regels = []
    for t in tests:
        bm = op.benchmark_van(alle_tests, t)
        regel = {
            "id": t.get("id"),
            "leverancier": t.get("leverancier") or "",
            "benchmark": "✓" if t.get("is_benchmark") else "",
        }
        for naam, pct in bk.score(t, bm).items():
            regel[SCORE_VELDEN[naam]] = pct
        regel.update({
            "gereedschap": t.get("gereedschap") or t.get("gereedschap_type") or "",
            "bewerking": t.get("bewerking") or "",
            "soort": t.get("soort_bewerking") or "",
            "artikelnummer": t.get("artikelnummer") or "",
            "datum": t.get("datum") or "",
            "gereedschap_type": t.get("gereedschap_type") or "",
            "operator": t.get("operator") or "",
            "materiaal": t.get("materiaal") or "",
            "machine": t.get("bewerkingsplaats") or "",
            "vergeleken_met": op.benchmark_label(bm) if bm else "",
            "stuks_per_snijkant": bk.stuks_per_snijkant(t),
            "tijd_sec": bk.bewerkingstijd_sec(t),
            "q": bk.spaanvolume_q(t),
            "kosten_per_stuk": bk.kosten_per_stuk(t),
            "seriegrootte": bk.getal(t.get("seriegrootte")),
            "kosten_per_serie": bk.kosten_per_serie(t),
        })
        regels.append(regel)
    return regels


def dashboard_cijfers(tests, vandaag):
    """Cijfers voor de tegel op het dashboard: (tests deze maand, totaal,
    regel over de beste test). De beste test = grootste daling in kosten per
    stuk t.o.v. zijn eigen benchmark (afgerond minstens 1% goedkoper)."""
    maand = vandaag.strftime("%Y-%m")
    deze_maand = sum(1 for t in tests if str(t.get("datum") or "")[:7] == maand)
    beste, beste_pct = None, None
    for t in tests:
        bm = op.benchmark_van(tests, t)
        pct = bk.score(t, bm)["Kosten/stuk"] if bm else None
        if pct is not None and round(pct) < 0 and (beste_pct is None or pct < beste_pct):
            beste, beste_pct = t, pct
    if beste is None:
        regel = "Nog geen test goedkoper dan de benchmark"
    else:
        regel = f"Beste: {beste.get('leverancier') or '-'} {round(beste_pct)}% kosten/stuk"
    return deze_maand, len(tests), regel


# ---------------- Overzicht als kaarten (nieuwe stijl, utils/kaart_stijl.py) ----------------
ZONDER_BENCHMARK = "zonder"
_SCORE_WAARDE = {
    "Standtijd": (bk.stuks_per_snijkant, "{} st/snijkant", 0),
    "Kosten/stuk": (bk.kosten_per_stuk, "€ {}", 3),
    "Tijd": (bk.bewerkingstijd_sec, "{} sec", 1),
    "Q": (bk.spaanvolume_q, "{} cm³/min", 1),
}


def groepen(tests, alle_tests):
    """
    Tests per vergelijking: [(benchmark of None, [tests])]. Per groep eerst de benchmark
    (als die zichtbaar is), dan de tests die ermee vergeleken worden, in de volgorde van
    'tests' (nieuwste eerst). Tests zonder benchmark komen samen in de laatste groep.
    alle_tests is nodig om de benchmark te vinden, ook als die zelf weggefilterd is.
    """
    volgorde, per_groep, bm_van = [], {}, {}
    for t in tests:
        if t.get("is_benchmark"):
            sleutel, bm = str(t.get("id")), t
        else:
            bm = op.benchmark_van(alle_tests, t)
            sleutel = str(bm.get("id")) if bm else ZONDER_BENCHMARK
        if sleutel not in per_groep:
            per_groep[sleutel] = []
            volgorde.append(sleutel)
            bm_van[sleutel] = bm
        per_groep[sleutel].append(t)
    for sleutel in volgorde:
        per_groep[sleutel].sort(key=lambda t: not t.get("is_benchmark"))
    volgorde.sort(key=lambda s: s == ZONDER_BENCHMARK)
    return [(bm_van[s], per_groep[s]) for s in volgorde]


def groep_titel(bm):
    if bm is None:
        return "Zonder benchmark", "Deze tests zijn nog niet met een benchmark vergeleken"
    delen = [bm.get("bewerking"), bm.get("soort_bewerking"), bm.get("artikelnummer")]
    sub = f"Benchmark: {bm.get('leverancier') or '-'} · {bm.get('gereedschap') or bm.get('gereedschap_type') or '-'}"
    if bm.get("materiaal"):
        sub += f" · materiaal {bm['materiaal']}"
    return " · ".join(str(d) for d in delen if d) or "Benchmark", sub


def _waarde_tekst(naam, test):
    functie, opmaak, decimalen = _SCORE_WAARDE[naam]
    waarde = functie(test)
    if waarde is None:
        return "-"
    tekst = f"{waarde:,.{decimalen}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return opmaak.format(tekst)


def score_blokjes(test, alle_tests):
    """De 4 scores als blokjes: verschil met de benchmark (groen = beter, rood = slechter)
    en daaronder de echte waarde. De benchmark zelf toont 'basis'."""
    bm = None if test.get("is_benchmark") else op.benchmark_van(alle_tests, test)
    scores = bk.score(test, bm) if bm else {}
    html = ""
    for naam, _, hoger_beter in bk.SCORE_KOLOMMEN:
        pct = scores.get(naam)
        achter, kleur, groot = "#f4f5f7", "#555", "-"
        if test.get("is_benchmark"):
            groot = "basis"
        elif pct is not None:
            afgerond = round(pct)
            groot = f"{'▲' if afgerond > 0 else '▼' if afgerond < 0 else ''} {afgerond:+d}%".strip()
            if afgerond != 0:
                beter = (afgerond > 0) == hoger_beter
                achter, kleur = ("#e3f4e8", "#1e6b35") if beter else ("#f8d7da", "#842029")
        html += (f"<div class='ks-score' style='background:{achter}'><div class='ks-sub'>{naam}</div>"
                 f"<div class='pct' style='color:{kleur}'>{groot}</div>"
                 f"<div class='ks-sub'>{_waarde_tekst(naam, test)}</div></div>")
    return f"<div class='ks-scores'>{html}</div>"


def test_tegel(test, alle_tests, logo_link=None):
    """Tegel van één test: logo, leverancier en code, de 4 scores en datum/operator/machine."""
    from utils import kaart_stijl as ks
    lev = test.get("leverancier") or "-"
    if logo_link:
        logo = (f"<img src='{ks.e(logo_link)}' alt='' style='width:42px;height:42px;object-fit:contain;"
                "border-radius:10px;background:#fff;border:1px solid #e3e5e8;flex:none'>")
    else:
        logo = (f"<div style='width:42px;height:42px;border-radius:12px;background:#5b6b7a;color:#fff;"
                "font-weight:800;display:flex;align-items:center;justify-content:center;flex:none;"
                f"border:1.5px solid {ks.INKT}'>{ks.e(lev[:1].upper())}</div>")
    code = test.get("gereedschap") or "-"
    sub = " · ".join(str(x) for x in (test.get("gereedschap_type"), test.get("omschrijving")) if x)
    badge = ks.pil("Benchmark · huidig", ks.INKT, "#fff") if test.get("is_benchmark") else ""
    datum = str(test.get("datum") or "")
    if len(datum) >= 10:
        datum = f"{datum[8:10]}-{datum[5:7]}-{datum[0:4]}"
    chips = "".join(ks.chip(ks.e(x)) for x in (datum, test.get("operator"), test.get("bewerkingsplaats")) if x)
    streep = ks.INKT if test.get("is_benchmark") else "#d6d8dc"
    achter = "#fafafa" if test.get("is_benchmark") else "#fff"
    return (f"<div class='ks-tegel' style='border-left-color:{streep};background:{achter}'>"
            f"<div class='ks-tegelkop'><div style='display:flex;gap:12px;align-items:center'>{logo}"
            f"<div><div class='ks-art'>{ks.e(lev)} · {ks.e(code)}</div><div class='ks-sub'>{ks.e(sub)}</div></div></div>"
            f"<div class='ks-pillen'>{badge}</div></div>"
            f"{score_blokjes(test, alle_tests)}<div class='ks-chips'>{chips}</div></div>")
