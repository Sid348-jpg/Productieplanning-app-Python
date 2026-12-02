import pandas as pd
import streamlit as st

from data.bewerkingsplaatsen import (
    BEWERKINGSPLAATSEN,
    GROEP_NAMEN,
    juiste_plaats,
    volgorde_van,
)
from utils.opmaak import euro, getal_nl
from utils.finance_opslag import bewaar_finance, datum_tekst, laad_finance, laad_planning
from utils.tarief import (
    ALGEMENE_VELDEN,
    KOSTENPOSTEN,
    MACHINE_VELDEN,
    OVERHEAD_METHODES,
    OVERHEAD_VELDEN,
    PERIODES_PER_JAAR,
    PERSONEEL_VELDEN,
    VOORBEELD_ALGEMEEN,
    VOORBEELD_MACHINE,
    VOORBEELD_PERSOON,
    WINST_VELDEN,
    bereken,
    bereken_alle,
    gewerkte_uren_per_plaats,
    inkomen,
    laatste_weken,
    loon_per_groep,
    loonkosten_persoon,
    overhead_methode,
)

OPSLAG_NAAM = "machine_tarieven"
AANTAL_WEKEN = 52  # gewerkte uren van de laatste 52 weken (AO_TIJDR)

BRON_TEKST = {
    "handmatig": "Handmatig",
    "capaciteit": "WeekCapa",
    "onbekend": "Onbekend",
}

# Machinegroepen voor de loonkosten; '' = bewerkingsplaatsen zonder groep
LOON_GROEPEN = list(GROEP_NAMEN.keys()) + [""]


def groep_label(groep):
    return f"{groep} - {GROEP_NAMEN[groep]}" if groep in GROEP_NAMEN else "Zonder groep"


def getal_invoer(label, veld, bewaard, eenheid):
    """Getalvak voor één algemeen veld, met de opgeslagen waarde als begin."""
    kleine_stap = veld == "stroomprijs_kwh"
    return st.number_input(
        f"{label} ({eenheid})",
        min_value=0.0,
        value=float(bewaard.get(veld) or 0),
        step=0.01 if kleine_stap else 1.0,
        format="%.4f" if kleine_stap else "%.2f",
        key=f"alg_{veld}_{st.session_state.tarief_teller}",
    )


if "tarief_teller" not in st.session_state:
    st.session_state.tarief_teller = 0
teller = st.session_state.tarief_teller

# Financiële gegevens: alleen voor de afgesproken e-mailadressen (zie app.py)
if not st.session_state.get("heeft_finance_toegang"):
    st.error("Je hebt geen toegang tot deze pagina.")
    st.stop()

st.title("Machine-uurtarief")

data, bijgewerkt, fout = laad_finance(OPSLAG_NAAM)
if fout:
    st.warning(
        "De tabel finance_gegevens is nog niet te lezen in Supabase "
        "(eenmalig aanmaken met sql/finance_gegevens.sql). "
        "Je kunt wel rekenen, maar nog niet opslaan."
    )
opgeslagen = data or {}
opgeslagen_algemeen = opgeslagen.get("algemeen", {})
opgeslagen_personeel = opgeslagen.get("personeel", [])
opgeslagen_machines = opgeslagen.get("machines", {})
if bijgewerkt:
    st.caption(f"Laatst opgeslagen: {datum_tekst(bijgewerkt)}")

with st.expander("ℹ️ Hoe wordt het uurtarief berekend?"):
    st.markdown(
        """
**Machine-uurtarief = alle kosten van de machine per jaar ÷ productieve uren per jaar**

| Kostenpost | Berekening |
|---|---|
| Afschrijving | (aanschafprijs − restwaarde) ÷ levensduur |
| Rente | (aanschafprijs + restwaarde) ÷ 2 × rente % |
| Ruimte | vloeroppervlak × kosten per m² per jaar |
| Energie | vermogen × gemiddelde belasting % × productieve uren × stroomprijs |
| Onderhoud, gereedschap, verzekering, overig | bedrag per jaar zoals ingevuld |

**Productieve uren:** handmatig ingevuld, of anders
WeekCapa × werkweken per jaar × verwachte benutting %.

**Operator per uur** = loonkosten per uur van de machinegroep × operator per
machine-uur (bijv. 0,5 als één operator twee machines bedient, 0 bij onbemand).

**Loonkosten per medewerker** (tab Personeel):
- basisloon = bruto 4-wekensalaris × 13
- ploegentoeslag = basisloon × ploegentoeslag %
- vakantiegeld = basisloon × vakantiegeld % (alleen over het basisloon)
- werkgeverslasten = (basisloon + ploegentoeslag + vakantiegeld) × werkgeverslasten %
- per uur = totaal ÷ productieve uren van die medewerker
  (zonder vakantie, ziekte, feestdagen en pauzes)

**Loonkosten per groep** = totale loonkosten van de medewerkers in de groep ÷ hun totale
productieve uren.

**Overhead** (kantoor, werkvoorbereiding, inkoop, kwaliteit, management, IT):
- als percentage bovenop machine + operator, en/of
- als bedrag per jaar, verdeeld over de productieve uren van alle ingevulde machines.

**Integrale kostprijs per uur** = machine-uurtarief + operator + overhead.

**Verkooptarief** (optioneel) = integrale kostprijs × (1 + winstopslag %).

**Verwachte waarde** = productieve uren × integrale kostprijs (of verkooptarief als dat aan staat).
**Gerealiseerde waarde** = geboekte uren van de laatste 52 weken (AO_TIJDR) × hetzelfde tarief.
"""
    )
    voorbeeld_loon = loonkosten_persoon(VOORBEELD_PERSOON)["per_uur"]
    voorbeeld = bereken(VOORBEELD_MACHINE, VOORBEELD_ALGEMEEN, loon_per_uur=voorbeeld_loon)
    st.markdown("**Rekenvoorbeeld met verzonnen cijfers** (machine van € 300.000, 2.800 uur):")
    st.dataframe(
        pd.DataFrame(
            [
                {"Kostenpost": label, "Per jaar": euro(voorbeeld["kosten"][veld], 0)}
                for veld, label in KOSTENPOSTEN
                if voorbeeld["kosten"][veld]
            ]
            + [{"Kostenpost": "Totaal", "Per jaar": euro(voorbeeld["totaal_kosten"], 0)}]
        ),
        hide_index=True,
    )
    st.markdown(
        f"Machine-uurtarief: **{euro(voorbeeld['machine_tarief'])}** per uur · "
        f"operator (€ 3.000 per 4 weken, 10% ploeg, 8% vakantiegeld, 30% lasten, "
        f"1.500 uur): "
        f"**{euro(voorbeeld_loon)}** per uur · "
        f"samen: **{euro(voorbeeld['kostprijs_tarief'])}** per uur (zonder overhead)"
    )

opslaan = st.button("💾 Opslaan", type="primary", disabled=bool(fout))

tab_algemeen, tab_personeel, tab_machines, tab_uitkomst = st.tabs(
    [
        "1. Algemene gegevens",
        "2. Personeel",
        "3. Gegevens per bewerkingsplaats",
        "4. Uitkomst",
    ]
)

# ---------------- 1. Algemene gegevens ----------------
with tab_algemeen:
    st.caption("Deze gegevens gelden voor alle bewerkingsplaatsen.")
    algemeen = {}
    kolommen = st.columns(2)
    for i, (veld, label, eenheid) in enumerate(ALGEMENE_VELDEN):
        with kolommen[i % 2]:
            algemeen[veld] = getal_invoer(label, veld, opgeslagen_algemeen, eenheid)

    st.subheader("Overhead")
    methodes = list(OVERHEAD_METHODES)
    algemeen["overhead_methode"] = st.radio(
        "Hoe wil je de overhead verwerken?",
        methodes,
        index=methodes.index(overhead_methode(opgeslagen_algemeen)),
        format_func=lambda m: OVERHEAD_METHODES[m],
        key=f"alg_overhead_methode_{teller}",
    )
    kolommen = st.columns(2)
    for i, (veld, label, eenheid) in enumerate(OVERHEAD_VELDEN):
        nodig = algemeen["overhead_methode"] in (
            ("procent", "beide") if veld == "opslag_algemene_kosten_procent" else ("bedrag", "beide")
        )
        with kolommen[i % 2]:
            if nodig:
                algemeen[veld] = getal_invoer(label, veld, opgeslagen_algemeen, eenheid)
            else:
                # Niet gebruikt bij deze keuze, maar wel bewaren
                algemeen[veld] = float(opgeslagen_algemeen.get(veld) or 0)

    st.subheader("Verkooptarief (optioneel)")
    algemeen["verkooptarief_tonen"] = st.toggle(
        "Verkooptarief met winstopslag tonen",
        value=bool(opgeslagen_algemeen.get("verkooptarief_tonen")),
        help="Voor een eigen product is de integrale kostprijs meestal genoeg; "
        "de winst zit dan in de verkoopprijs van het product.",
        key=f"alg_verkooptarief_tonen_{teller}",
    )
    for veld, label, eenheid in WINST_VELDEN:
        if algemeen["verkooptarief_tonen"]:
            algemeen[veld] = getal_invoer(label, veld, opgeslagen_algemeen, eenheid)
        else:
            algemeen[veld] = float(opgeslagen_algemeen.get(veld) or 0)

# ---------------- 2. Personeel ----------------
with tab_personeel:
    st.caption(
        "Zet per machinegroep de medewerkers erin. De app rekent per medewerker de "
        "loonkosten per jaar en per productief uur uit, en daarna per groep. "
        "Productieve uren = de uren dat iemand echt werkt (zonder vakantie, ziekte, "
        "feestdagen en pauzes). Rijen toevoegen met + onder de tabel; verwijderen door de "
        "rij te selecteren en op het prullenbakje te klikken."
    )
    groep_labels = [groep_label(g) for g in LOON_GROEPEN]
    label_naar_groep = dict(zip(groep_labels, LOON_GROEPEN))

    personeel_rijen = []
    for persoon in opgeslagen_personeel:
        rij = {
            "naam": persoon.get("naam", ""),
            "groep": groep_label(persoon.get("groep", "")),
        }
        for veld, _, _ in PERSONEEL_VELDEN:
            waarde = persoon.get(veld)
            rij[veld] = float(waarde) if waarde not in (None, "") else None
        personeel_rijen.append(rij)
    personeel_tabel = pd.DataFrame(
        personeel_rijen, columns=["naam", "groep"] + [v for v, _, _ in PERSONEEL_VELDEN]
    )

    personeel_kolommen = {
        "naam": st.column_config.TextColumn("Naam of personeelsnummer", required=True),
        "groep": st.column_config.SelectboxColumn(
            "Machinegroep", options=groep_labels, required=True
        ),
    }
    for veld, label, eenheid in PERSONEEL_VELDEN:
        personeel_kolommen[veld] = st.column_config.NumberColumn(
            f"{label} ({eenheid})", min_value=0.0, format="%.2f"
        )
    personeel_bewerkt = st.data_editor(
        personeel_tabel,
        column_config=personeel_kolommen,
        hide_index=True,
        num_rows="dynamic",
        width="stretch",
        key=f"personeel_editor_{teller}",
    )

    personeel = []
    for rij in personeel_bewerkt.to_dict("records"):
        naam = str(rij.get("naam") or "").strip()
        if not naam or pd.isna(rij.get("naam")):
            continue
        persoon = {"naam": naam, "groep": label_naar_groep.get(rij.get("groep"), "")}
        for veld, _, _ in PERSONEEL_VELDEN:
            waarde = rij.get(veld)
            if waarde is not None and not pd.isna(waarde):
                persoon[veld] = float(waarde)
        personeel.append(persoon)

    per_groep = loon_per_groep(personeel)
    loon_per_uur = {groep: regel["per_uur"] for groep, regel in per_groep.items()}

    if personeel:
        st.subheader("Loonkosten per medewerker")
        regels = []
        for persoon in personeel:
            k = loonkosten_persoon(persoon)
            regels.append(
                {
                    "Naam": persoon["naam"],
                    "Groep": groep_label(persoon["groep"]),
                    f"Basisloon (× {PERIODES_PER_JAAR})": k["basisloon"],
                    "Ploegentoeslag": k["ploegentoeslag"],
                    "Vakantiegeld": k["vakantiegeld"],
                    "Werkgeverslasten": k["werkgeverslasten"],
                    "Totaal per jaar": k["totaal"],
                    "Productieve uren": k["uren"],
                    "Per uur": k["per_uur"],
                }
            )
        bedrag = st.column_config.NumberColumn(format="€ %.2f")
        st.dataframe(
            pd.DataFrame(regels),
            hide_index=True,
            width="stretch",
            column_config={
                "Naam": st.column_config.TextColumn(pinned=True),
                f"Basisloon (× {PERIODES_PER_JAAR})": bedrag,
                "Ploegentoeslag": bedrag,
                "Vakantiegeld": bedrag,
                "Werkgeverslasten": bedrag,
                "Totaal per jaar": bedrag,
                "Productieve uren": st.column_config.NumberColumn(format="%.0f"),
                "Per uur": bedrag,
            },
        )
        zonder_uren = [p["naam"] for p in personeel if loonkosten_persoon(p)["uren"] <= 0]
        if zonder_uren:
            st.warning(
                "Geen productieve uren ingevuld (telt niet mee in de groep): "
                + ", ".join(zonder_uren)
            )

    st.subheader("Loonkosten per machinegroep")
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Machinegroep": groep_label(groep),
                    "Medewerkers": per_groep.get(groep, {}).get("aantal", 0),
                    "Loonkosten per jaar": euro(per_groep.get(groep, {}).get("totaal", 0), 0),
                    "Productieve uren": getal_nl(per_groep.get(groep, {}).get("uren", 0)),
                    "Loonkosten per uur": euro(loon_per_uur.get(groep)),
                }
                for groep in LOON_GROEPEN
            ]
        ),
        hide_index=True,
        width="stretch",
    )

# ---------------- 3. Gegevens per bewerkingsplaats ----------------
with tab_machines:
    filter_kolom, overig_kolom = st.columns([2, 1])
    with filter_kolom:
        groep_opties = ["alle"] + list(GROEP_NAMEN.keys())
        gekozen_groep = st.selectbox(
            "Machinegroep",
            groep_opties,
            format_func=lambda g: "Alle groepen" if g == "alle" else groep_label(g),
        )
    with overig_kolom:
        st.write("")
        zonder_groep = st.checkbox("Ook plaatsen zonder groep", value=False)

    plaatsen = [
        b
        for b in BEWERKINGSPLAATSEN
        if (b["groep"] or zonder_groep)
        and (gekozen_groep == "alle" or b["groep"] == gekozen_groep)
    ]
    plaatsen.sort(key=lambda b: volgorde_van(b["plaats"]))

    rijen = []
    for b in plaatsen:
        bewaard = opgeslagen_machines.get(b["plaats"], {})
        rij = {
            "Plaats": b["plaats"],
            "Omschrijving": b["omschrijving"],
            "WeekCapa": b["week_capa"],
        }
        for veld, _, _ in MACHINE_VELDEN:
            waarde = bewaard.get(veld)
            rij[veld] = float(waarde) if waarde not in (None, "") else None
        rijen.append(rij)

    kolom_instellingen = {
        "Plaats": st.column_config.TextColumn("Plaats", disabled=True, pinned=True),
        "Omschrijving": st.column_config.TextColumn("Omschrijving", disabled=True),
        "WeekCapa": st.column_config.NumberColumn("WeekCapa (uur/week)", disabled=True),
    }
    for veld, label, eenheid in MACHINE_VELDEN:
        kolom_instellingen[veld] = st.column_config.NumberColumn(
            f"{label} ({eenheid})", min_value=0.0, format="%.2f"
        )

    st.caption(
        "Vul per bewerkingsplaats de gegevens in. Je kunt ook een blok uit Excel plakken "
        "(selecteer een cel en Ctrl+V). Lege vakjes tellen als 0. "
        "Laat 'Productieve uren' leeg om WeekCapa × werkweken × benutting te gebruiken. "
        "Klik op Opslaan voordat je een andere machinegroep kiest."
    )
    bewerkt = st.data_editor(
        pd.DataFrame(rijen),
        column_config=kolom_instellingen,
        hide_index=True,
        num_rows="fixed",
        width="stretch",
        key=f"tarief_editor_{teller}_{gekozen_groep}_{zonder_groep}",
    )

# Alle machines samenvoegen: opgeslagen waarden + wat nu in de tabel staat
machines = {plaats: dict(waarden) for plaats, waarden in opgeslagen_machines.items()}
for rij in bewerkt.to_dict("records"):
    waarden = {}
    for veld, _, _ in MACHINE_VELDEN:
        waarde = rij.get(veld)
        if waarde is not None and not pd.isna(waarde):
            waarden[veld] = float(waarde)
    machines[rij["Plaats"]] = waarden

if opslaan:
    try:
        bewaar_finance(
            OPSLAG_NAAM,
            {
                "algemeen": algemeen,
                "personeel": personeel,
                "machines": {p: w for p, w in machines.items() if w},
            },
        )
        st.session_state.tarief_teller += 1
        st.success("Opgeslagen.")
        st.rerun()
    except Exception as e:
        st.error(f"Opslaan mislukt: {e}")

# ---------------- 4. Uitkomst ----------------
with tab_uitkomst:
    geproduceerd, _ = laad_planning("geproduceerd")
    weken = laatste_weken(geproduceerd, AANTAL_WEKEN)
    geboekt = gewerkte_uren_per_plaats(geproduceerd, weken, omzetten=juiste_plaats)

    info = {b["plaats"]: b for b in BEWERKINGSPLAATSEN}
    uitkomsten, overhead_per_uur, totaal_uren = bereken_alle(machines, algemeen, loon_per_uur, info)
    volgorde = sorted(uitkomsten, key=volgorde_van)
    verkoop_aan = bool(algemeen.get("verkooptarief_tonen"))
    tarief_naam = "verkooptarief" if verkoop_aan else "integrale kostprijs"

    if not uitkomsten:
        st.info(
            "Nog geen gegevens ingevuld. Vul eerst de algemene gegevens (tab 1), de "
            "personeel (tab 2) en de gegevens per bewerkingsplaats (tab 3) in."
        )
    else:
        regels = []
        for plaats in volgorde:
            u = uitkomsten[plaats]
            geboekte_uren = geboekt.get(plaats, 0.0)
            regel = {
                "Plaats": plaats,
                "Omschrijving": info[plaats]["omschrijving"],
                "Productieve uren": u["uren"],
                "Bron uren": BRON_TEKST[u["uren_bron"]],
                "Kosten per jaar": u["totaal_kosten"],
                "Machine-uurtarief": u["machine_tarief"],
                "Operator per uur": u["operator_per_uur"],
                "Overhead per uur": (
                    (u["overhead_procent_per_uur"] or 0) + (u["overhead_bedrag_per_uur"] or 0)
                    if u["integrale_kostprijs"] is not None
                    else None
                ),
                "Integrale kostprijs per uur": u["integrale_kostprijs"],
            }
            if verkoop_aan:
                regel["Verkooptarief"] = u["verkoop_tarief"]
            regel["Verwachte waarde"] = u["verwachte_waarde"]
            regel["Geboekte uren"] = geboekte_uren
            regel["Gerealiseerde waarde"] = inkomen(geboekte_uren, u["waarde_tarief"])
            regels.append(regel)

        tabel = pd.DataFrame(regels)
        k1, k2, k3 = st.columns(3)
        k1.metric("Machinekosten per jaar", euro(tabel["Kosten per jaar"].sum(), 0))
        k2.metric("Verwachte waarde per jaar", euro(tabel["Verwachte waarde"].dropna().sum(), 0))
        k3.metric(
            f"Gerealiseerde waarde ({len(weken)} weken)",
            euro(tabel["Gerealiseerde waarde"].dropna().sum(), 0),
        )
        st.caption(
            f"Waarde = uren × {tarief_naam}."
            + (
                f" Overheadbedrag: {euro(overhead_per_uur)} per machine-uur "
                f"({euro(algemeen.get('overhead_per_jaar'), 0)} ÷ {getal_nl(totaal_uren)} uur)."
                if overhead_methode(algemeen) in ("bedrag", "beide")
                else ""
            )
            + (
                ""
                if weken
                else " Geen geboekte uren gevonden: importeer AO_TIJDR via Beheer (importeren)."
            )
        )

        bedrag = st.column_config.NumberColumn(format="€ %.2f")
        heel_bedrag = st.column_config.NumberColumn(format="€ %.0f")
        st.dataframe(
            tabel,
            hide_index=True,
            width="stretch",
            column_config={
                "Plaats": st.column_config.TextColumn(pinned=True),
                "Productieve uren": st.column_config.NumberColumn(format="%.0f"),
                "Kosten per jaar": heel_bedrag,
                "Machine-uurtarief": bedrag,
                "Operator per uur": bedrag,
                "Overhead per uur": bedrag,
                "Integrale kostprijs per uur": bedrag,
                "Verkooptarief": bedrag,
                "Verwachte waarde": heel_bedrag,
                "Geboekte uren": st.column_config.NumberColumn(format="%.1f"),
                "Gerealiseerde waarde": heel_bedrag,
            },
        )

        # Opbouw van één bewerkingsplaats
        st.subheader("Opbouw per bewerkingsplaats")
        gekozen = st.selectbox(
            "Bewerkingsplaats",
            volgorde,
            format_func=lambda p: f"{p} - {info[p]['omschrijving']}",
        )
        u = uitkomsten[gekozen]
        for melding in u["waarschuwingen"]:
            st.warning(melding)

        metrics = st.columns(4 if verkoop_aan else 3)
        metrics[0].metric("Machine-uurtarief", euro(u["machine_tarief"]))
        metrics[1].metric("Machine + operator", euro(u["kostprijs_tarief"]))
        metrics[2].metric("Integrale kostprijs per uur", euro(u["integrale_kostprijs"]))
        if verkoop_aan:
            metrics[3].metric("Verkooptarief", euro(u["verkoop_tarief"]))

        uren = u["uren"]
        opbouw = [
            {
                "Kostenpost": label,
                "Per jaar": euro(u["kosten"][veld]),
                "Per uur": euro(u["kosten"][veld] / uren) if uren else "-",
            }
            for veld, label in KOSTENPOSTEN
        ]
        opbouw.append(
            {
                "Kostenpost": "Totaal machine",
                "Per jaar": euro(u["totaal_kosten"]),
                "Per uur": euro(u["machine_tarief"]),
            }
        )
        opbouw.append(
            {
                "Kostenpost": f"Operator ({groep_label(info[gekozen]['groep'])})",
                "Per jaar": euro(u["operator_per_uur"] * uren) if uren else "-",
                "Per uur": euro(u["operator_per_uur"]),
            }
        )
        if u["overhead_procent_per_uur"]:
            opbouw.append(
                {
                    "Kostenpost": "Overhead (percentage)",
                    "Per jaar": euro(u["overhead_procent_per_uur"] * uren),
                    "Per uur": euro(u["overhead_procent_per_uur"]),
                }
            )
        if u["overhead_bedrag_per_uur"]:
            opbouw.append(
                {
                    "Kostenpost": "Overhead (bedrag per jaar, verdeeld)",
                    "Per jaar": euro(u["overhead_bedrag_per_uur"] * uren),
                    "Per uur": euro(u["overhead_bedrag_per_uur"]),
                }
            )
        opbouw.append(
            {
                "Kostenpost": "Integrale kostprijs",
                "Per jaar": euro(u["integrale_kostprijs"] * uren) if uren else "-",
                "Per uur": euro(u["integrale_kostprijs"]),
            }
        )
        st.dataframe(pd.DataFrame(opbouw), hide_index=True)
        st.caption(
            f"Productieve uren: {getal_nl(uren)} per jaar "
            f"({BRON_TEKST[u['uren_bron']].lower()}"
            + (
                f": {info[gekozen]['week_capa']} uur/week × "
                f"{getal_nl(algemeen.get('werkweken_per_jaar'))} weken × "
                f"{getal_nl(algemeen.get('benutting_procent'))}%"
                if u["uren_bron"] == "capaciteit"
                else ""
            )
            + ")"
        )
