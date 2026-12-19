import datetime as dt
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from data.bewerkingsplaatsen import groep_van, juiste_plaats
from data.werktijden import STANDAARD_TIJDEN
from utils.opslag import ONTHOUDEN, data_versie, laad_gegevens
from utils.vrije_dagen import laad_vrije_dagen
from utils.werktijd import rooster_minuten, werkdagen_in_minuten

AMS = ZoneInfo("Europe/Amsterdam")
VOORLOOP_DAGEN = (
    STANDAARD_TIJDEN["order_aanmaken_en_inkoop"] + STANDAARD_TIJDEN["wachten_op_materiaal"]
)

# Eén werkdag binnen het rooster: ma-do 06:00-22:45 min 2 uur pauze = 14,75 uur
WERKDAG_MINUTEN = 14.75 * 60

# Groepen waar het materiaal altijd op voorraad ligt: geen voorbereiding,
# de wachttijd loopt vanaf de startdatum (inproductiedatum) tot de 1e bewerking
GROEPEN_ZONDER_VOORBEREIDING = ["C"]


# ---------------- Weergave ----------------
def toon_tijd(minuten):
    """Minuten -> 'u:mm'."""
    if not minuten or minuten <= 0:
        return "0:00"
    uren = int(minuten // 60)
    rest = round(minuten % 60)
    if rest == 60:
        uren += 1
        rest = 0
    return f"{uren}:{rest:02d}"


def toon_dagen(minuten):
    """Minuten binnen het rooster -> werkdagen, bijv. '2,3 dg'."""
    if not minuten or minuten <= 0:
        return "0 dg"
    dagen = minuten / WERKDAG_MINUTEN
    return f"{dagen:.1f}".replace(".", ",") + " dg"


def toon_pce(p):
    return "-" if p is None else f"{p:.1f}".replace(".", ",") + "%"


def kleur_pce(p):
    if p is None:
        return "#777777"
    if p > 100:
        return "#b45309"
    if p >= 60:
        return "#2e7d32"
    if p >= 40:
        return "#ef8a17"
    return "#d32f2f"


def streamlit_kleur_pce(p):
    """Kleurnaam voor gekleurde tekst in Streamlit (bijv. in een uitklapkop)."""
    if p is None:
        return "gray"
    if p > 100:
        return "violet"
    if p >= 60:
        return "green"
    if p >= 40:
        return "orange"
    return "red"


# ---------------- Gegevens ophalen ----------------
def haal_alles(tabel, kolommen, datum_kolom=None, vanaf=None):
    """Supabase geeft maximaal 1000 regels per keer: daarom in stukken ophalen."""
    supabase = st.session_state.supabase
    alles = []
    van = 0
    stap = 1000
    while True:
        vraag = supabase.table(tabel).select(kolommen).order("id").range(van, van + stap - 1)
        if vanaf:
            vraag = vraag.gte(datum_kolom, vanaf)
        data = vraag.execute().data or []
        alles.extend(data)
        if len(data) < stap:
            break
        van += stap
    return alles


def lokale_tijd(waarde):
    """Tijd uit Supabase (UTC) -> Nederlandse tijd zonder tijdzone-label."""
    if not waarde:
        return None
    tijd = pd.to_datetime(waarde)
    if tijd.tzinfo is None:
        tijd = tijd.tz_localize("UTC")
    return tijd.tz_convert(AMS).tz_localize(None).to_pydatetime()


def geplande_cyclustijden():
    """Geplande cyclustijd in seconden per (productienummer, bewerkingsplaats) uit de weekbezetting.
    In de weekbezetting staat de cyclustijd in minuten."""
    data, _ = laad_gegevens("weekbezetting")
    uitkomst = {}
    for rij in data or []:
        try:
            minuten = float(rij.get("cyclustijd") or 0)
        except (TypeError, ValueError):
            continue
        if minuten > 0:
            sleutel = (str(rij.get("productienummer") or "").strip(), juiste_plaats(rij.get("plaats") or ""))
            uitkomst[sleutel] = minuten * 60
    return uitkomst


def _uren_per_order(naam, nummer_veld, uren_veld, plaats_veld):
    """Uren uit een lijst in 'gegevens' optellen: {ordernummer: {bewerkingsplaats: minuten}}."""
    data, _ = laad_gegevens(naam)
    uitkomst = {}
    for rij in data or []:
        nr = str(rij.get(nummer_veld) or "").strip()
        try:
            uren = float(rij.get(uren_veld) or 0)
        except (TypeError, ValueError):
            continue
        if not nr or uren <= 0:
            continue
        plaats = juiste_plaats(rij.get(plaats_veld) or "")
        per_plaats = uitkomst.setdefault(nr, {})
        per_plaats[plaats] = per_plaats.get(plaats, 0.0) + uren * 60
    return uitkomst


def werkelijke_uren():
    """Werkelijke (geboekte) minuten per order en bewerkingsplaats uit AO_TIJDR.
    Het calculatienummer is het ordernummer."""
    return _uren_per_order("geproduceerd", "calculatienummer", "uren", "bewerkingsplaats")


def geplande_uren():
    """Geplande minuten per order en bewerkingsplaats uit de weekbezetting (kolom Uren)."""
    return _uren_per_order("weekbezetting", "productienummer", "uren", "plaats")


def uren_van_order(uren, nr):
    """Zoekt de uren van een order: eerst het volledige nummer, anders het deel vóór de '/'."""
    return uren.get(nr) or uren.get(basis_nummer(nr)) or {}


def basis_nummer(nr):
    """'33285123/001' -> '33285123' (alles vóór de schuine streep, zonder spaties)."""
    return str(nr or "").split("/")[0].strip()


def lees_invoer(waarde):
    """'2026-06-19' of '19-06-2026' -> datetime (00:00), anders None."""
    tekst = str(waarde or "").strip()[:10]
    for vorm in ["%Y-%m-%d", "%d-%m-%Y"]:
        try:
            return dt.datetime.strptime(tekst, vorm)
        except ValueError:
            continue
    return None


def invoerdatums():
    """
    Datum invoer per productienummer (reserve als er geen inproductiedatum is).
    1. Eerst uit de huidige orders (laatste import OI_INPRO, veld 'ordernummer').
    2. Daarna uit de Supabase-tabel 'invoerdatums', waar de datums van alle eerdere
       imports bewaard blijven (ook van orders die al uit OI_INPRO zijn verdwenen).
    Elk nummer wordt ook onder het basisnummer (zonder /001) bewaard.
    """
    uitkomst = {}

    def zet(nr, datum):
        if not nr or not datum:
            return
        uitkomst.setdefault(nr, datum)
        uitkomst.setdefault(basis_nummer(nr), datum)

    # 1. Huidige orders
    data, _ = laad_gegevens("orders")
    for rij in data or []:
        nr = ""
        for naam in ["ordernummer", "productienummer", "productieNummer", "productie_nummer", "nr"]:
            if rij.get(naam):
                nr = str(rij[naam]).strip()
                break
        zet(nr, lees_invoer(rij.get("invoerdatum")))

    # 2. Bewaarde datums (per 1000 regels ophalen)
    try:
        supabase = st.session_state.supabase
        van = 0
        stap = 1000
        while True:
            data = (
                supabase.table("invoerdatums")
                .select("productienummer, invoerdatum")
                .order("productienummer")
                .range(van, van + stap - 1)
                .execute()
                .data
                or []
            )
            for rij in data:
                zet(str(rij.get("productienummer") or "").strip(), lees_invoer(rij.get("invoerdatum")))
            if len(data) < stap:
                break
            van += stap
    except Exception:
        # Tabel niet bereikbaar: dan alleen de huidige orders gebruiken
        pass

    return uitkomst


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _orderhistorie_datums(versie):
    """
    InProductieDatum en Productie gereed per productienummer uit de tabel 'orderhistorie',
    in één keer opgehaald en 15 minuten onthouden (de tabel is groot).
    'versie' (data_versie) zorgt dat na een wijziging in de app opnieuw wordt opgehaald.
    Geen try/except hier: bij een fout onthoudt Streamlit niets.
    Elk nummer wordt ook onder het basisnummer (zonder /001) bewaard.
    """
    supabase = st.session_state.supabase
    inproductie = {}
    gereed = {}
    van = 0
    stap = 1000
    while True:
        data = (
            supabase.table("orderhistorie")
            .select("productienummer, inproductiedatum, productie_gereed")
            .order("productienummer")
            .range(van, van + stap - 1)
            .execute()
            .data
            or []
        )
        for rij in data:
            nr = str(rij.get("productienummer") or "").strip()
            if not nr:
                continue
            for uitkomst, kolom in ((inproductie, "inproductiedatum"), (gereed, "productie_gereed")):
                datum = lees_invoer(rij.get(kolom))
                if datum:
                    uitkomst.setdefault(nr, datum)
                    uitkomst.setdefault(basis_nummer(nr), datum)
        if len(data) < stap:
            break
        van += stap
    return inproductie, gereed


def inproductiedatums():
    """
    InProductieDatum per productienummer uit de Supabase-tabel 'orderhistorie'
    (gevuld door de DO_ORDER-import op Beheer). Dit is de echte start van de order.
    Elk nummer wordt ook onder het basisnummer (zonder /001) bewaard.
    """
    try:
        return dict(_orderhistorie_datums(data_versie())[0])
    except Exception as fout:
        st.warning(
            "De inproductiedatums konden niet uit de tabel 'orderhistorie' worden gehaald "
            f"({fout}). De PCE gebruikt nu de datum invoer."
        )
        return {}


def productie_gereed_datums():
    """Datum 'Productie gereed' (DO_ORDER) per productienummer, uit de tabel 'orderhistorie'."""
    try:
        return dict(_orderhistorie_datums(data_versie())[1])
    except Exception:
        return {}


def inkoop_levertijden():
    """
    Inkoopdatums per basisnummer (zonder /001) uit de Supabase-tabel 'inkoop_levertijden'
    (gevuld door de import van het inkoopbestand TOTINKOOP.txt).
    Per nummer: inkoop_besteld, materiaal_klaar, verwacht, ontvangen en leverancier.
    Alleen regels met zowel 'inkoop_besteld' als 'materiaal_klaar' tellen mee.
    """
    uitkomst = {}
    try:
        supabase = st.session_state.supabase
        van = 0
        stap = 1000
        while True:
            data = (
                supabase.table("inkoop_levertijden")
                .select("productienummer, inkoop_besteld, verwacht, ontvangen, materiaal_klaar, leverancier")
                .order("productienummer")
                .range(van, van + stap - 1)
                .execute()
                .data
                or []
            )
            for rij in data:
                nr = basis_nummer(rij.get("productienummer"))
                besteld = lees_invoer(rij.get("inkoop_besteld"))
                klaar = lees_invoer(rij.get("materiaal_klaar"))
                if nr and besteld and klaar:
                    uitkomst.setdefault(
                        nr,
                        {
                            "inkoop_besteld": besteld,
                            "materiaal_klaar": klaar,
                            "verwacht": lees_invoer(rij.get("verwacht")),
                            "ontvangen": lees_invoer(rij.get("ontvangen")),
                            "leverancier": str(rij.get("leverancier") or ""),
                        },
                    )
            if len(data) < stap:
                break
            van += stap
    except Exception as fout:
        st.warning(
            "De inkoopdatums konden niet uit de tabel 'inkoop_levertijden' worden gehaald "
            f"({fout}). De PCE gebruikt nu de standaard voorbereiding van 6 dagen."
        )
    return uitkomst


def verdeel_machinetijd(alle_runs, vrije_dagen):
    """
    Als meerdere orders tegelijk op dezelfde machine lopen (bijv. huis en deksel bij Frezen),
    wordt de gezamenlijke tijd verdeeld naar verhouding van de cyclustijd.
    Elke run krijgt 'effectief' = zijn deel van de tijd binnen het rooster.
    """
    per_machine = {}
    for run in alle_runs:
        run["effectief"] = 0.0
        per_machine.setdefault(run["machine"], []).append(run)

    for runs in per_machine.values():
        momenten = sorted({run["start"] for run in runs} | {run["stop"] for run in runs})
        for begin, einde in zip(momenten, momenten[1:]):
            actief = [run for run in runs if run["start"] <= begin and run["stop"] >= einde]
            if not actief:
                continue
            minuten = rooster_minuten(begin, einde, vrije_dagen)
            if minuten <= 0:
                continue
            totaal_gewicht = sum(run["gewicht"] for run in actief)
            for run in actief:
                run["effectief"] += minuten * run["gewicht"] / totaal_gewicht


def tussen_minuten(van, tot, vrije_dagen):
    """Roostertijd tussen twee momenten; 0 als 'tot' niet ná 'van' ligt."""
    if van is None or tot is None or tot <= van:
        return 0.0
    return rooster_minuten(van, tot, vrije_dagen)


# ---------------- Berekening ----------------
def bereken_pce(vanaf=None, vrije_dagen=None):
    """
    Geeft per productieorder (nr -> gegevens) de PCE en alle stappen.
    PCE = bewerkingstijd / doorlooptijd x 100%.
    Doorlooptijd = voorbereiding + wachttijden + tijd op de machine.
    Startdatum van de order = InProductieDatum (DO_ORDER); is die er niet: datum invoer (OI_INPRO).
    Voorbereiding:
      met inkoopregel:  invoer order = startdatum -> inkoop besteld
                        wachten op materiaal = inkoop besteld -> materiaal klaar (levertijd)
                        1e wachttijd = materiaal klaar -> start 1e bewerking
      zonder inkoopregel: vaste standaardtijd (6 dagen), de rest is wachttijd
      Frezen (groep C): geen voorbereiding, alles vanaf de startdatum is wachttijd
    Wachttijden daarna: stop vorige bewerking -> start volgende bewerking
    Vrije dagen (uit Beheer) tellen niet mee, net als nacht en weekend.
    Lopen orders tegelijk op één machine, dan wordt die tijd verdeeld naar cyclustijd.
    """
    if vrije_dagen is None:
        vrije_dagen = laad_vrije_dagen()

    registraties = haal_alles(
        "afkeur_registraties",
        "id, productieordernr, artikelnummer, bewerkingsplaats, machine, "
        "aantal_goed, totaal_afkeur, insteltijd_min, cyclustijd_sec",
        "aangemaakt_op",
        vanaf,
    )
    starts = haal_alles(
        "order_starts",
        "id, productieordernr, artikelnummer, bewerkingsplaats, machine, "
        "gestart_op, gestopt_op, onbemand_uren",
        "gestart_op",
        vanaf,
    )

    # 1. Per bewerking (productieorder + geplande bewerkingsplaats): bewerkingstijd in minuten
    ops = {}
    werkelijke_cyclus = {}
    for r in registraties:
        plaats = juiste_plaats(r.get("bewerkingsplaats") or r.get("machine") or "")
        if not plaats:
            continue
        nr = str(r.get("productieordernr") or "").strip()
        sleutel = (nr, plaats)
        if r.get("cyclustijd_sec") is not None:
            werkelijke_cyclus[sleutel] = float(r["cyclustijd_sec"])
        if r.get("insteltijd_min") is None or r.get("cyclustijd_sec") is None:
            continue
        stuks = int(r.get("aantal_goed") or 0) + int(r.get("totaal_afkeur") or 0)
        if sleutel not in ops:
            ops[sleutel] = {
                "nr": nr,
                "plaats": plaats,
                "artikel": str(r.get("artikelnummer") or ""),
                "bewerking": 0.0,
                "runs": [],
            }
        # insteltijd (minuten) + cyclustijd (seconden per stuk) x alle onderdelen
        ops[sleutel]["bewerking"] += (
            float(r["insteltijd_min"]) + float(r["cyclustijd_sec"]) * stuks / 60
        )

    # 2. Alle runs (ook lopende en van andere orders) voor het verdelen van gedeelde machinetijd
    geplande_cyclus = geplande_cyclustijden()
    nu = dt.datetime.now(AMS).replace(tzinfo=None, second=0, microsecond=0)
    alle_runs = []
    for s in starts:
        if not s.get("gestart_op"):
            continue
        plaats = juiste_plaats(s.get("bewerkingsplaats") or s.get("machine") or "")
        nr = str(s.get("productieordernr") or "").strip()
        sleutel = (nr, plaats)
        start = lokale_tijd(s["gestart_op"])
        stop = lokale_tijd(s["gestopt_op"]) if s.get("gestopt_op") else nu
        if stop <= start:
            continue
        run = {
            "machine": juiste_plaats(s.get("machine") or plaats),
            "start": start,
            "stop": stop,
            "afgerond": bool(s.get("gestopt_op")),
            "onbemand_uren": float(s.get("onbemand_uren") or 0),
            # gewicht = cyclustijd in seconden: eerst werkelijk, anders gepland, anders gelijk
            "gewicht": werkelijke_cyclus.get(sleutel) or geplande_cyclus.get(sleutel) or 1.0,
        }
        alle_runs.append(run)
        o = ops.get(sleutel)
        if o and run["afgerond"]:
            o["runs"].append(run)

    verdeel_machinetijd(alle_runs, vrije_dagen)

    # 3. Tijd op de machine (verdeeld deel + onbemande uren) en gaten binnen één bewerking
    op_lijst = [o for o in ops.values() if o["runs"]]
    for o in op_lijst:
        o["runs"].sort(key=lambda run: run["start"])
        o["eerste_start"] = o["runs"][0]["start"]
        o["laatste_stop"] = max(run["stop"] for run in o["runs"])
        o["op_machine"] = 0.0
        o["gaten"] = 0.0
        for i, run in enumerate(o["runs"]):
            volledig = rooster_minuten(run["start"], run["stop"], vrije_dagen)
            aandeel = run["effectief"] / volledig if volledig > 0 else 1.0
            o["op_machine"] += run["effectief"] + run["onbemand_uren"] * 60 * aandeel
            if i > 0:
                o["gaten"] += rooster_minuten(
                    o["runs"][i - 1]["stop"], run["start"], vrije_dagen
                )

    # 4. Per productieorder: bewerkingen op volgorde van start aan elkaar koppelen
    per_order = {}
    for o in op_lijst:
        if o["nr"] not in per_order:
            per_order[o["nr"]] = {"nr": o["nr"], "artikel": o["artikel"], "ops": []}
        per_order[o["nr"]]["ops"].append(o)

    datum_inproductie = inproductiedatums()
    datum_invoer = invoerdatums()
    inkoop_per_nr = inkoop_levertijden()
    werkelijk = werkelijke_uren()
    gepland = geplande_uren()

    for po in per_order.values():
        po["ops"].sort(key=lambda o: o["eerste_start"])
        eerste_op = po["ops"][0]
        eerste = eerste_op["eerste_start"]

        # ---------- Startdatum: eerst InProductieDatum, anders datum invoer ----------
        inproductie = datum_inproductie.get(po["nr"]) or datum_inproductie.get(basis_nummer(po["nr"]))
        invoer = datum_invoer.get(po["nr"]) or datum_invoer.get(basis_nummer(po["nr"]))
        startdatum = inproductie or invoer
        po["inproductiedatum"] = inproductie
        po["echte_invoerdatum"] = invoer
        po["startbron"] = "InProductieDatum" if inproductie else ("Datum invoer" if invoer else "")

        # ---------- Inkoop bij deze order (koppelen op het deel vóór de "/") ----------
        zonder_voorbereiding = groep_van(eerste_op["plaats"]) in GROEPEN_ZONDER_VOORBEREIDING
        inkoop = inkoop_per_nr.get(basis_nummer(po["nr"]))
        po["inkoop"] = inkoop
        gebruik_inkoop = bool(inkoop) and not zonder_voorbereiding

        # Geen startdatum maar wel inkoop: dan begint de order bij 'inkoop besteld'
        if not startdatum and gebruik_inkoop:
            startdatum = inkoop["inkoop_besteld"]
            po["startbron"] = "Inkoop besteld"

        # 'invoerdatum' blijft bestaan zodat de PCE-pagina blijft werken: dit is de startdatum
        po["invoerdatum"] = startdatum

        # ---------- Voorbereiding en 1e wachttijd ----------
        standaard_voorloop = werkdagen_in_minuten(eerste, VOORLOOP_DAGEN, vrije_dagen)
        standaard_materiaal = werkdagen_in_minuten(
            eerste, STANDAARD_TIJDEN["wachten_op_materiaal"], vrije_dagen
        )

        if gebruik_inkoop and startdatum and startdatum < eerste:
            # Echte datums uit de inkoop. Alles blijft binnen startdatum -> 1e bewerking,
            # zodat er niets dubbel of negatief telt.
            besteld = min(max(inkoop["inkoop_besteld"], startdatum), eerste)
            klaar = min(max(inkoop["materiaal_klaar"], besteld), eerste)
            po["vooraf1"] = tussen_minuten(startdatum, besteld, vrije_dagen)  # invoer order
            po["vooraf2"] = tussen_minuten(besteld, klaar, vrije_dagen)  # wachten op materiaal
            po["voorloop"] = po["vooraf1"] + po["vooraf2"]
            wacht_eerste = tussen_minuten(klaar, eerste, vrije_dagen)
            po["met_invoerdatum"] = True
            po["voorbereiding_bron"] = "Inkoop"
        else:
            if startdatum and startdatum < eerste:
                # Tijd van de startdatum tot de 1e bewerking (binnen het rooster)
                sinds_start = rooster_minuten(startdatum, eerste, vrije_dagen)
                if zonder_voorbereiding:
                    # Frezen: materiaal ligt op voorraad, alles telt als wachttijd
                    voorloop = 0.0
                    wacht_eerste = sinds_start
                else:
                    # Voorbereiding is maximaal de standaardtijd; de rest is wachttijd
                    voorloop = min(standaard_voorloop, sinds_start)
                    wacht_eerste = sinds_start - voorloop
                po["met_invoerdatum"] = True
            elif startdatum:
                # Gestart op of vóór de startdatum: geen voorbereiding en geen wachttijd
                voorloop = 0.0
                wacht_eerste = 0.0
                po["met_invoerdatum"] = True
            else:
                # Geen startdatum bekend: standaard voorbereiding, 1e wachttijd onbekend (0)
                voorloop = 0.0 if zonder_voorbereiding else standaard_voorloop
                wacht_eerste = 0.0
                po["met_invoerdatum"] = False

            po["voorloop"] = voorloop
            po["vooraf2"] = min(standaard_materiaal, voorloop)
            po["vooraf1"] = max(0.0, voorloop - po["vooraf2"])
            if zonder_voorbereiding:
                po["voorbereiding_bron"] = "Geen (op voorraad)"
            else:
                po["voorbereiding_bron"] = "Standaard"

        # ---------- Wachttijden tussen de bewerkingen ----------
        vorige_stop = None
        for i, o in enumerate(po["ops"]):
            if i == 0:
                tussen = wacht_eerste
            else:
                # stoppen vorige bewerking tot starten van deze (binnen het rooster)
                tussen = (
                    rooster_minuten(vorige_stop, o["eerste_start"], vrije_dagen)
                    if vorige_stop and o["eerste_start"] > vorige_stop
                    else 0
                )
            # plus stilstand binnen deze bewerking zelf
            o["wacht_voor"] = tussen  # alleen de wachttijd vóór deze bewerking
            o["wacht"] = o["gaten"] + tussen
            if vorige_stop is None or o["laatste_stop"] > vorige_stop:
                vorige_stop = o["laatste_stop"]

        po["laatste_stop"] = max(o["laatste_stop"] for o in po["ops"])
        # Nacalculatie: gepland (weekbezetting) en werkelijk (AO_TIJDR), in minuten
        po_werkelijk = uren_van_order(werkelijk, po["nr"])
        po_gepland = uren_van_order(gepland, po["nr"])
        for o in po["ops"]:
            o["gepland_min"] = po_gepland.get(o["plaats"])
            o["werkelijk_min"] = po_werkelijk.get(o["plaats"])
            if o["werkelijk_min"]:
                o["bewerking"] = o["werkelijk_min"]
        po["gepland_min"] = sum(po_gepland.values()) if po_gepland else None
        po["werkelijk_min"] = sum(po_werkelijk.values()) if po_werkelijk else None
        po["bewerking"] = sum(o["bewerking"] for o in po["ops"])
        # Met werkelijke uren gebruikt de PCE die voor de hele order (ook voor plaatsen zonder start)
        po["bewerking_bron"] = "AO_TIJDR" if po["werkelijk_min"] else "Berekend"
        if po["werkelijk_min"]:
            po["bewerking"] = po["werkelijk_min"]
        po["op_machine"] = sum(o["op_machine"] for o in po["ops"])
        po["wacht"] = sum(o["wacht"] for o in po["ops"])

        po["doorlooptijd"] = po["op_machine"] + po["wacht"] + po["voorloop"]
        po["pce"] = (
            po["bewerking"] / po["doorlooptijd"] * 100 if po["doorlooptijd"] > 0 else None
        )

    return per_order