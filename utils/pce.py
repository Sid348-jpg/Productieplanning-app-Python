import datetime as dt
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from data.bewerkingsplaatsen import juiste_plaats
from data.werktijden import STANDAARD_TIJDEN
from utils.opslag import laad_gegevens
from utils.vrije_dagen import laad_vrije_dagen
from utils.werktijd import rooster_minuten, werkdagen_in_minuten

AMS = ZoneInfo("Europe/Amsterdam")
VOORLOOP_DAGEN = (
    STANDAARD_TIJDEN["order_aanmaken_en_inkoop"] + STANDAARD_TIJDEN["wachten_op_materiaal"]
)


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


# ---------------- Berekening ----------------
def bereken_pce(vanaf=None, vrije_dagen=None):
    """
    Geeft per productieorder (nr -> gegevens) de PCE en alle stappen.
    PCE = bewerkingstijd / doorlooptijd x 100%.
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
        nr = str(r.get("productieordernr") or "")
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
        nr = str(s.get("productieordernr") or "")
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

    for po in per_order.values():
        po["ops"].sort(key=lambda o: o["eerste_start"])
        vorige_stop = None
        for o in po["ops"]:
            # wachttijd = stoppen vorige bewerking tot starten van deze (binnen het rooster),
            # plus stilstand binnen deze bewerking zelf
            tussen = (
                rooster_minuten(vorige_stop, o["eerste_start"], vrije_dagen)
                if vorige_stop
                else 0
            )
            o["wacht"] = o["gaten"] + tussen
            if vorige_stop is None or o["laatste_stop"] > vorige_stop:
                vorige_stop = o["laatste_stop"]

        po["laatste_stop"] = max(o["laatste_stop"] for o in po["ops"])
        po["bewerking"] = sum(o["bewerking"] for o in po["ops"])
        po["op_machine"] = sum(o["op_machine"] for o in po["ops"])
        po["wacht"] = sum(o["wacht"] for o in po["ops"])

        # Standaardtijden vóór de eerste bewerking (teruggeteld vanaf de eerste start)
        eerste = po["ops"][0]["eerste_start"]
        po["voorloop"] = werkdagen_in_minuten(eerste, VOORLOOP_DAGEN, vrije_dagen)
        po["vooraf2"] = werkdagen_in_minuten(
            eerste, STANDAARD_TIJDEN["wachten_op_materiaal"], vrije_dagen
        )
        po["vooraf1"] = max(0, po["voorloop"] - po["vooraf2"])

        po["doorlooptijd"] = po["op_machine"] + po["wacht"] + po["voorloop"]
        po["pce"] = (
            po["bewerking"] / po["doorlooptijd"] * 100 if po["doorlooptijd"] > 0 else None
        )

    return per_order
