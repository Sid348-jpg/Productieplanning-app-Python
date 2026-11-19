import datetime as dt
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from data.bewerkingsplaatsen import juiste_plaats
from data.werktijden import STANDAARD_TIJDEN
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


# ---------------- Berekening ----------------
def bereken_pce(vanaf=None, vrije_dagen=()):
    """
    Geeft per productieorder (nr -> gegevens) de PCE en alle stappen.
    PCE = bewerkingstijd / doorlooptijd x 100%.
    """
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
    for r in registraties:
        plaats = juiste_plaats(r.get("bewerkingsplaats") or r.get("machine") or "")
        if not plaats:
            continue
        if r.get("insteltijd_min") is None or r.get("cyclustijd_sec") is None:
            continue
        stuks = int(r.get("aantal_goed") or 0) + int(r.get("totaal_afkeur") or 0)
        nr = str(r.get("productieordernr") or "")
        sleutel = (nr, plaats)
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

    # 2. Afgeronde runs aan de bewerking koppelen
    for s in starts:
        if not s.get("gestopt_op"):
            continue
        plaats = juiste_plaats(s.get("bewerkingsplaats") or s.get("machine") or "")
        o = ops.get((str(s.get("productieordernr") or ""), plaats))
        if not o:
            continue
        o["runs"].append(
            {
                "start": lokale_tijd(s["gestart_op"]),
                "stop": lokale_tijd(s["gestopt_op"]),
                "onbemand_uren": float(s.get("onbemand_uren") or 0),
            }
        )

    # 3. Tijd op de machine (binnen het rooster + onbemande uren) en gaten binnen één bewerking
    op_lijst = [o for o in ops.values() if o["runs"]]
    for o in op_lijst:
        o["runs"].sort(key=lambda run: run["start"])
        o["eerste_start"] = o["runs"][0]["start"]
        o["laatste_stop"] = max(run["stop"] for run in o["runs"])
        o["op_machine"] = 0.0
        o["gaten"] = 0.0
        for i, run in enumerate(o["runs"]):
            o["op_machine"] += (
                rooster_minuten(run["start"], run["stop"], vrije_dagen)
                + run["onbemand_uren"] * 60
            )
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