# Assemblageplanning: de Bemet-export "Calc WerkVB" (CSV) lezen en als draaitabel indelen,
# met dezelfde regels als de Excel "Draaitabel Assemblage - planning montage".
# Zonder Streamlit, zodat het te testen is.
import csv
import datetime as dt
import html
import io

NAAM = "assemblage"  # naam in de Supabase-tabel 'gegevens'
NAAM_AFGEHANDELD = "assemblage_afgehandeld"  # idem: gereed of verzonden regels (voor de klantenapp)
AFGEHANDELD = {"D", "E", "X"}  # verzonden, gefactureerd, productie afgesloten
# Planning: te laat, deze week en zoveel weken erna
WEKEN_VOORUIT = {"gw": 4, "thg": 4}
# Planning THG: alleen artikelnummers die zo beginnen
THG_BEGIN = ("P.THG30.2.L", "P.THG30.3.L", "P.THG40.L", "P.THG30.R", "P.THG40.R",
             "P.THG25", "P.THG55", "P.THG76", "SP.THG24S", "SP.THG49S")
THG_NIET = "P.THG30.RB"  # valt onder P.THG30.R, maar hoort er niet bij
# Voor deze gebruikers opent de pagina op Planning THG in plaats van Planning GW
THG_EERST = ("marcin.kurian@degierdrivesystems.com",)
# Artikelnummers die niet gespoten worden: geen vinkje "Spuiten"
NIET_SPUITEN = ("P.KL300", "P.HO", "P.MW", "P.GWM", "P.GXP")
PM_KOLOMMEN = ["500 Ω", "1 kΩ", "2 kΩ", "5 kΩ", "10 kΩ"]
KOLOMMEN = [
    "Status", "Artikelnummer", "Omschrijving", "Geproduceerd", "Productie gereed", "Klantnaam",
    "Projectnummer", "Productienummer", "Leverdatum", "Seriegrootte",
]
DAGEN = ["ma", "di", "wo", "do", "vr", "za", "zo"]
# Vinkjes van de assemblage: (status in de database, kopje, kleur van de regel, tekstkleur)
STATUSSEN = [
    ("bouwen", "Bouw", "#B5D4F4", "#042C53"),
    ("spuiten", "Spuit", "#CECBF6", "#26215C"),
    ("afbouwen", "Afbouw", "#FAC775", "#412402"),
    ("klaar", "Gereed", "#C0DD97", "#173404"),
]
# Planning THG heeft er twee; "Start" wordt als 'bouwen' bewaard (de database kent die al)
STATUSSEN_THG = [
    ("bouwen", "Start", "#B5D4F4", "#042C53"),
    ("klaar", "Gereed") + next(s[2:] for s in STATUSSEN if s[0] == "klaar"),
]

KORT = [s[1] for s in STATUSSEN]  # kopjes boven de vinkjes


def _getal(tekst):
    try:
        return int(str(tekst).strip())
    except ValueError:
        return 0


def _datum(tekst):
    """'19-06-2026' -> '2026-06-19', anders ''."""
    try:
        return dt.datetime.strptime(str(tekst).strip(), "%d-%m-%Y").date().isoformat()
    except ValueError:
        return ""


# ---------- Welk artikel hoort bij welke planning ----------
def _uitgesloten(artikel):
    return (".BVM." in artikel or ".KAB." in artikel or artikel == "P.GXP10.DE.01"
            or artikel.startswith("P.LAK"))


def is_gw(artikel, omschrijving):
    """Motorreductoren (GW, GXP, HKK, KL300 0.8, ...)."""
    if _uitgesloten(artikel):
        return False
    return (
        artikel.startswith(("P.GW", "P.GXP", "P.HKK", "P.VDL.", "P.MW120"))
        or artikel == "P.HO16001100"
        or omschrijving.startswith(("TW1", "TW2", "KL300 0.8"))
        or (artikel.startswith(("P.FH.", "P.DL.", "P.CT.")) and omschrijving.startswith("GW"))
    )


def is_thg(artikel):
    groot = artikel.upper()
    return groot.startswith(THG_BEGIN) and not groot.startswith(THG_NIET) and not _uitgesloten(artikel)


def wordt_gespoten(artikel):
    return not artikel.upper().startswith(NIET_SPUITEN)


def is_lak(artikel):
    return artikel.startswith("P.LAK")


# ---------- Inlezen ----------
def _in_jaren(datum, vandaag):
    """
    Dit jaar en volgend jaar; het vorige jaar blijft erbij, anders verdwijnen rond de jaarwisseling
    orders die nog niet klaar zijn. Zonder datum telt mee.
    """
    return not datum or vandaag.year - 1 <= int(datum[:4]) <= vandaag.year + 1


def _lees_regels(tekst, vandaag=None):
    """
    De regels van de CSV-export, zonder herhaalde kopregels. Fout als kolommen ontbreken.
    vandaag: alleen de jaren van _in_jaren (op 'Productie gereed'); None = alles.
    """
    lezer = csv.DictReader(io.StringIO(tekst.lstrip("\ufeff")), delimiter=";")
    ontbreekt = [k for k in KOLOMMEN if k not in (lezer.fieldnames or [])]
    if ontbreekt:
        raise ValueError(
            "Dit is niet de Bemet-export met de calculaties (Calc WerkVB). "
            f"Kolommen die ontbreken: {', '.join(ontbreekt)}."
        )
    for r in lezer:
        r = {k: (v or "").strip() for k, v in r.items() if k}
        if r["Status"] == "Status" or not r["Artikelnummer"]:
            continue
        if vandaag is None or _in_jaren(_datum(r["Productie gereed"]), vandaag):
            yield r


def in_overzicht(artikel, omschrijving):
    """Hoort het artikel in Overzicht GW (met speciale lak) of Overzicht THG?"""
    return is_gw(artikel, omschrijving) or is_lak(artikel) or is_thg(artikel)


def _pm_tws(regel):
    """Tandwielset en potmeter, bijv. 'TWS 10,08 | 10 kΩ'."""
    pm = next((k for k in PM_KOLOMMEN if regel.get(k, "").lower() == "true"), "")
    return " | ".join(x for x in (regel.get("Tandwielset (TWS)", ""), pm) if x)


def lees_afgehandeld(tekst, vandaag=None):
    """
    Regels waar niets meer aan te maken is of die in Bemet afgehandeld zijn, van klanten die iets in de
    overzichten hebben (alle artikelen van die klanten). De planning gebruikt ze niet; de klantenapp weet
    hiermee of een order gereed of verzonden is.
    """
    regels = list(_lees_regels(tekst, vandaag))
    klanten = {r["Klantnaam"] for r in regels if in_overzicht(r["Artikelnummer"], r["Omschrijving"])}
    return [
        {"productienummer": r["Productienummer"], "artikelnummer": r["Artikelnummer"],
         "klant": r["Klantnaam"], "status": r["Status"], "project": r["Projectnummer"],
         "omschrijving": r["Omschrijving"], "aantal": _getal(r["Seriegrootte"]),
         "leverdatum": _datum(r["Leverdatum"]), "pm_tws": _pm_tws(r)}
        for r in regels
        if r["Klantnaam"] in klanten
        and (r["Status"] in AFGEHANDELD or _getal(r["Seriegrootte"]) == _getal(r["Geproduceerd"]))
    ]


def lees_calculatie_csv(tekst, vandaag=None):
    """
    De CSV-export uit Bemet (tekst, puntkomma's) -> de regels voor de planning: alles wat nog
    gemaakt moet worden (status niet D, E of X) en de gereed gemelde GW's.
    """
    orders = []
    for r in _lees_regels(tekst, vandaag):
        artikel = r["Artikelnummer"]
        aantal, gemaakt = _getal(r["Seriegrootte"]), _getal(r["Geproduceerd"])
        nog = aantal - gemaakt
        open_regel = nog != 0 and r["Status"] not in AFGEHANDELD
        gereed_gw = nog == 0 and is_gw(artikel, r["Omschrijving"])
        if not (open_regel or gereed_gw):
            continue
        orders.append({
            "artikelnummer": artikel,
            "omschrijving": r["Omschrijving"],
            "klant": r["Klantnaam"],
            "project": r["Projectnummer"],
            "productienummer": r["Productienummer"],
            "pm_tws": _pm_tws(r),
            "productie_gereed": _datum(r["Productie gereed"]),
            "leverdatum": _datum(r["Leverdatum"]),
            "nog": nog,
            "gemaakt": gemaakt,
        })
    if not orders:
        raise ValueError("Geen orders voor de assemblage gevonden in dit bestand.")
    return orders


# ---------- Indelen ----------
def maandag(datum):
    return datum - dt.timedelta(days=datum.weekday())


def _week_van(o):
    """Maandag van de week van 'Productie gereed' (None als er geen datum is)."""
    if not o["productie_gereed"]:
        return None
    return maandag(dt.date.fromisoformat(o["productie_gereed"]))


def planning_keuze(orders, soort, vandaag):
    """Open regels van 'gw' of 'thg' tot en met WEKEN_VOORUIT weken na deze week."""
    grens = maandag(vandaag) + dt.timedelta(weeks=WEKEN_VOORUIT[soort])
    past = (lambda o: is_gw(o["artikelnummer"], o["omschrijving"])) if soort == "gw" else (
        lambda o: is_thg(o["artikelnummer"]))
    return [o for o in orders
            if o["nog"] != 0 and past(o) and _week_van(o) and _week_van(o) <= grens]


def gereed_keuze(orders, vandaag, weken_terug):
    """Gereed gemelde GW's vanaf zoveel weken vóór deze week."""
    grens = maandag(vandaag) - dt.timedelta(weeks=weken_terug)
    return [o for o in orders
            if o["nog"] == 0 and is_gw(o["artikelnummer"], o["omschrijving"])
            and _week_van(o) and _week_van(o) >= grens]


def dag_kolom(o):
    """(sorteersleutel, kopje) van de dag, bijv. 'wk 1 · ma 04-01'."""
    week = _week_van(o)
    if not week or not o["leverdatum"]:
        return (dt.date.max, dt.date.max), "Zonder datum"
    dag = dt.date.fromisoformat(o["leverdatum"])
    return (week, dag), f"wk {week.isocalendar()[1]} · {DAGEN[dag.weekday()]} {dag:%d-%m}"


def week_kolom(o):
    """(sorteersleutel, kopje) van de week, bijv. 'wk 1-2027'."""
    week = _week_van(o)
    if not week:
        return dt.date.max, "Zonder datum"
    jaar, nummer, _ = week.isocalendar()
    return week, f"wk {nummer}-{jaar}"


# ---------- Vinkjes ----------
def sleutel(rij):
    """(productienummer, artikelnummer) van een tabelregel; None voor de totaalregel."""
    if "Artikelnummer" not in rij:
        return None
    return rij["Productienr."], rij["Artikelnummer"]


def nieuwe_status(huidig, wijziging, statussen=STATUSSEN):
    """
    wijziging: {kopje: True/False} van de aangetikte vinkjes. Er staat er altijd hooguit één
    aan; het aangevinkte vakje wint, uitvinken geeft None (geen status).
    """
    for status, kopje, _, _ in statussen:
        if wijziging.get(kopje) and status != huidig:
            return status
    for status, kopje, _, _ in statussen:
        if status == huidig and wijziging.get(kopje) is False:
            return None
    return huidig


def draaitabel(orders, rijvelden, kolom, waarde="nog"):
    """
    rijvelden: [(kopje, veld)]; kolom: dag_kolom of week_kolom.
    Geeft (kolomkopjes, rijen) met per rij de tekstvelden, de aantallen per kolom en
    'Totaal'; de laatste rij is het totaal per kolom.
    """
    koppen = {}
    rijen = {}
    for o in orders:
        sleutel, kop = kolom(o)
        koppen[kop] = sleutel
        rij = rijen.setdefault(tuple(o[veld] for _, veld in rijvelden), {})
        rij[kop] = rij.get(kop, 0) + o[waarde]
    kolommen = sorted(koppen, key=koppen.get)
    uit = []
    totaal = {kop: 0 for kop in kolommen}
    for sleutel in sorted(rijen, key=lambda s: tuple(str(x).lower() for x in s)):
        rij = {kopje: waarde_ for (kopje, _), waarde_ in zip(rijvelden, sleutel)}
        for kop, aantal in rijen[sleutel].items():
            rij[kop] = aantal
            totaal[kop] += aantal
        rij["Totaal"] = sum(rijen[sleutel].values())
        uit.append(rij)
    if uit:
        uit.append({rijvelden[0][0]: "Totaal", **totaal, "Totaal": sum(totaal.values())})
    return kolommen, uit


def vak_statussen(orders, rijvelden, kolom, statussen):
    """
    Voor de kleuren van de overzichten: {(tekstvelden van de regel, kolomkopje): status}.
    Alleen vakjes waarvan alle orders dezelfde status hebben.
    """
    vakken = {}
    for o in orders:
        vak = tuple(o[veld] for _, veld in rijvelden), kolom(o)[1]
        vakken.setdefault(vak, set()).add(statussen.get((o["productienummer"], o["artikelnummer"])))
    return {vak: min(s) for vak, s in vakken.items() if len(s) == 1 and None not in s}


# ---------- Tabel ----------
def tabel_html(namen, rijen, tekstkolommen, statussen=None, mag=False, soorten=STATUSSEN, kort=KORT, smal=False,
               vakken=None, gevolgd=None):
    """
    De vaste tabel als HTML. namen: kolomkopjes; de eerste 'tekstkolommen' zijn tekst, de rest
    aantallen. statussen (niet None): vinkjes vóór elke regel, in de kleur van de status.
    soorten/kort: welke vinkjes (GW of THG) en hun korte kopjes.
    smal: smalle aantalvakjes, met de leverdatum in het kopje op twee regels.
    vakken: uit vak_statussen; kleurt losse aantalvakjes (overzichten).
    gevolgd (niet None): artikelnummers zijn aan te tikken (venster met "Volg deze order"); 🔔 = gevolgd.
    """
    kleuren = {status: f' style="background:{vlak};color:{tekst}"' for status, _, vlak, tekst in STATUSSEN}

    def cel(tag, waarde, plek, stijl=""):
        soort = ' class="getal"' if plek >= tekstkolommen else ""
        inhoud = html.escape(str(waarde))
        if smal and tag == "th" and plek >= tekstkolommen:
            inhoud = inhoud.replace(" · ", "<br>")
        return f"<{tag}{soort}{stijl}>{inhoud}</{tag}>"

    kop = "".join(cel("th", naam, i) for i, naam in enumerate(namen))
    if statussen is not None:
        kop = "".join(f'<th class="vink" title="{naam}">{titel}</th>'
                      for (_, naam, _, _), titel in zip(soorten, kort)) + kop
    regels = []
    for nummer, rij in enumerate(rijen):
        totaal = nummer == len(rijen) - 1  # draaitabel zet het totaal onderaan
        velden = tuple(rij.get(naam) for naam in namen[:tekstkolommen])
        cellen = [
            cel("td", rij.get(naam, ""), i,
                "" if totaal or not vakken else kleuren.get(vakken.get((velden, naam)), ""))
            for i, naam in enumerate(namen)]
        if gevolgd is not None and not totaal and "Artikelnummer" in namen:
            artikel = html.escape(str(rij["Artikelnummer"]))
            bel = " 🔔" if sleutel(rij) in gevolgd else ""
            cellen[namen.index("Artikelnummer")] = (
                f'<td><button type="button" class="artikel" data-artikel="{nummer}">{artikel}</button>{bel}</td>')
        cellen = "".join(cellen)
        stijl = ""
        if statussen is not None:
            regel = None if totaal else sleutel(rij)
            gekozen = statussen.get(regel)
            vinkjes = ""
            for status, naam, vlak, tekst in soorten:
                if status == gekozen:
                    stijl = f' style="background:{vlak};color:{tekst}"'
                # Een eerder gezet vinkje blijft zichtbaar, zodat het uit te zetten is
                niet_nodig = (status == "spuiten" and status != gekozen
                              and regel is not None and not wordt_gespoten(regel[1]))
                vinkje = "" if regel is None or niet_nodig else (
                    f'<label><input type="checkbox" aria-label="{naam}" data-rij="{nummer}" data-status="{status}"'
                    f'{" checked" if status == gekozen else ""}{"" if mag else " disabled"}></label>')
                vinkjes += f'<td class="vink">{vinkje}</td>'
            cellen = vinkjes + cellen
        klasse = ' class="totaal"' if totaal else ""
        regels.append(f"<tr{klasse}{stijl}>{cellen}</tr>")
    klasse_tabel = ' class="smal"' if smal else ""
    return f"<table{klasse_tabel}><thead><tr>{kop}</tr></thead><tbody>{''.join(regels)}</tbody></table>"
