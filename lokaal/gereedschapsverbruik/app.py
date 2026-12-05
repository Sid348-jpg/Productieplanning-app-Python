"""
Gereedschapsverbruik (lokaal programma, los van de online app).

Leest de weekexport van de Gühring TM-kast in en laat zien hoeveel
gereedschap we verbruiken en wat het kost. Alles staat in één bestand op
deze computer (gegevens/verbruik.db, of het pad in GEREEDSCHAPSVERBRUIK_DB).

Starten: start.bat (Windows) of start.sh (Mac/Linux).
"""

import os
import time
from contextlib import closing

import altair as alt
import streamlit as st

import toegang as tg
import verbruik as vb

ROOD = "#D0323A"
GRIJS = "#8A8A8E"
# Getallen op de as in Nederlandse notatie (1.600 in plaats van 1,600)
GETAL_NL = "replace(format(datum.value, ',.0f'), ',', '.')"
DB_PAD = os.environ.get("GEREEDSCHAPSVERBRUIK_DB") or str(vb.STANDAARD_DB)
INSTELLINGEN = tg.instellingen_pad(DB_PAD)

st.set_page_config(page_title="Gereedschapsverbruik", page_icon="🔧", layout="wide")


@st.cache_data(ttl=60, show_spinner=False)
def tailscale_adres():
    return tg.tailscale_adres()


def conn():
    return closing(vb.verbinding(DB_PAD))


def aantal(waarde):
    return f"{waarde:,.0f}".replace(",", ".")


def staafgrafiek(df, x, y, titel_y, tooltip, horizontaal=False, sorteer=None):
    """Eén reeks balken in de huisstijl, met tooltip (geen legenda nodig)."""
    if horizontaal:
        grafiek = alt.Chart(df).mark_bar(color=ROOD, cornerRadiusEnd=4, size=16).encode(
            y=alt.Y(f"{x}:N", sort=sorteer or "-x", title=None,
                    axis=alt.Axis(labelLimit=170, labelOverlap=False)),
            x=alt.X(f"{y}:Q", title=titel_y, axis=alt.Axis(grid=True, gridOpacity=0.4, labelExpr=GETAL_NL,
                                                   tickMinStep=1)),
            tooltip=tooltip)
        hoogte = max(120, 34 * len(df))
    else:
        grafiek = alt.Chart(df).mark_bar(color=ROOD, cornerRadiusEnd=4).encode(
            x=alt.X(f"{x}:N", sort=sorteer, title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y(f"{y}:Q", title=titel_y, axis=alt.Axis(grid=True, gridOpacity=0.4, labelExpr=GETAL_NL,
                                                   tickMinStep=1)),
            tooltip=tooltip)
        hoogte = 260
    nul = alt.Chart().mark_rule(color=GRIJS).encode(
        **({"x": alt.datum(0)} if horizontaal else {"y": alt.datum(0)}))
    st.altair_chart(alt.layer(grafiek, nul, data=df).properties(height=hoogte),
                    width="stretch")


# Een iPhone zoomt in bij tikken in een veld met een letter kleiner dan 16 px
st.html("""<style>
@media (max-width: 700px), (pointer: coarse) { input, textarea { font-size: 16px !important; } }
</style>""")

# ---------------------------------------------------------------- toegang

OP_DEZE_COMPUTER = tg.is_lokaal(st.context.ip_address)

if not OP_DEZE_COMPUTER and not st.session_state.get("ingelogd"):
    st.subheader("🔧 Gereedschapsverbruik")
    if not tg.wachtwoord_ingesteld(INSTELLINGEN):
        st.warning("Toegang via het netwerk is nog niet ingesteld. Stel op de "
                   "laptop een wachtwoord in (tabblad **Telefoon**).")
        st.stop()
    with st.form("inloggen"):
        wachtwoord = st.text_input("Wachtwoord", type="password")
        if st.form_submit_button("Inloggen", type="primary"):
            if tg.controleer(INSTELLINGEN, wachtwoord):
                st.session_state["ingelogd"] = True
                st.rerun()
            time.sleep(1)  # raden langzamer maken
            st.error("Wachtwoord klopt niet.")
    st.stop()

# ---------------------------------------------------------------- kop

st.subheader("🔧 Gereedschapsverbruik")
st.caption("Weekexport van de Gühring TM-kast · gegevens staan alleen op de laptop")

with conn() as c:
    alle_weken = vb.weken(c)

namen = ["Overzicht", "Per gereedschap", "Inlezen", "Weken"]
if OP_DEZE_COMPUTER:
    namen.append("Telefoon")
tabs = st.tabs(namen)
tab_overzicht, tab_gereedschap, tab_inlezen, tab_weken = tabs[:4]


def kies_periode(sleutel):
    """Van-tot keuze over de ingelezen weken. Geeft (van, tot, label)."""
    labels = [vb.week_label(j, w) for j, w in zip(alle_weken["jaar"], alle_weken["week"])]
    if len(labels) == 1:
        st.caption(f"Periode: week {labels[0]}")
        van = tot = labels[0]
    else:
        van, tot = st.select_slider("Periode (week)", options=labels,
                                    value=(labels[0], labels[-1]), key=sleutel)
    deel = lambda l: tuple(int(x) for x in l.split("-"))
    label = f"week {van}" if van == tot else f"week {van} t/m {tot}"
    return deel(van), deel(tot), label


# ---------------------------------------------------------------- overzicht

with tab_overzicht:
    if alle_weken.empty:
        st.info("Nog geen weken ingelezen. Ga naar het tabblad **Inlezen**.")
    else:
        van, tot, periode = kies_periode("periode_overzicht")
        with conn() as c:
            regels = vb.verbruik(c, van, tot)
        k = vb.kerncijfers(regels)

        kol = st.columns(4)
        kol[0].metric("Kosten (netto)", vb.euro(k["kosten"], 0),
                      help="Uitnames min retouren, × prijs uit de export")
        kol[1].metric("Gemiddeld per week", vb.euro(k["kosten_per_week"], 0),
                      help=f"Over {k['weken']} ingelezen week/weken")
        kol[2].metric("Stuks uitgenomen", aantal(k["uitgenomen"]),
                      help=f"Retour: {aantal(k['retour'])} stuks")
        kol[3].metric("Verschillende gereedschappen", k["gereedschappen"])

        if k["weken"] > 1:
            st.subheader("Kosten per week")
            pw = vb.per_week(regels)
            pw["kosten_tekst"] = pw["kosten"].map(vb.euro)
            staafgrafiek(pw, "week_label", "kosten", "€", sorteer=None, tooltip=[
                alt.Tooltip("week_label:N", title="Week"),
                alt.Tooltip("kosten_tekst:N", title="Kosten"),
                alt.Tooltip("uitgenomen:Q", title="Stuks uit", format=",.0f"),
                alt.Tooltip("retour:Q", title="Retour", format=",.0f")])

        pg = vb.per_gereedschap(regels)
        st.subheader("Duurste gereedschappen")
        st.caption(f"Top 10 op kosten, {periode}")
        top = pg.head(10).copy()
        top["naam"] = top["omschrijving"] + " (" + top["artikel"] + ")"
        top["kosten_tekst"] = top["kosten"].map(vb.euro)
        top["aandeel_tekst"] = top["aandeel"].map(lambda p: f"{p:.0f}%")
        staafgrafiek(top, "naam", "kosten", "€", horizontaal=True,
                     sorteer=list(top["naam"]), tooltip=[
                         alt.Tooltip("naam:N", title="Gereedschap"),
                         alt.Tooltip("kosten_tekst:N", title="Kosten"),
                         alt.Tooltip("aandeel_tekst:N", title="Aandeel"),
                         alt.Tooltip("netto:Q", title="Stuks (netto)", format=",.0f")])

        st.subheader("Alle gereedschappen")
        zoek = st.text_input("Zoeken (kastnummer, omschrijving of leveranciersnummer)",
                             key="zoek_overzicht")
        tabel = pg
        if zoek:
            z = zoek.lower()
            tabel = pg[pg[["artikel", "omschrijving", "artikel_leverancier"]]
                       .apply(lambda r: z in " ".join(r).lower(), axis=1)]
        st.dataframe(
            tabel, hide_index=True, width="stretch",
            column_config={
                "artikel": "Kastnr",
                "omschrijving": st.column_config.TextColumn("Omschrijving", width="large"),
                "artikel_leverancier": "Leveranciersnr",
                "status": "Status",
                "uitgenomen": st.column_config.NumberColumn("Uit", format="%d"),
                "retour": st.column_config.NumberColumn("Retour", format="%d"),
                "netto": st.column_config.NumberColumn("Netto", format="%d"),
                "laatste_prijs": st.column_config.NumberColumn("Prijs (€)", format="localized"),
                "kosten": st.column_config.NumberColumn("Kosten (€)", format="localized"),
                "aandeel": st.column_config.ProgressColumn(
                    "Aandeel", format="%.0f%%", min_value=0, max_value=100),
                "weken": st.column_config.NumberColumn("Weken", format="%d",
                                                       help="In hoeveel weken uitgenomen"),
            })

        prijzen = vb.prijswijzigingen(regels)
        if not prijzen.empty:
            with st.expander(f"Prijs veranderd ({len(prijzen)})"):
                st.dataframe(prijzen, hide_index=True, width="stretch",
                             column_config={
                                 "artikel": "Kastnr", "omschrijving": "Omschrijving",
                                 "eerste_prijs": st.column_config.NumberColumn("Was (€)", format="localized"),
                                 "laatste_prijs": st.column_config.NumberColumn("Nu (€)", format="localized"),
                                 "verschil_pct": st.column_config.NumberColumn("Verschil", format="%+.1f%%")})

        st.download_button(
            "Excel downloaden",
            vb.excel([("Per gereedschap", pg), ("Per week", vb.per_week(regels)),
                      ("Alle regels", regels)]),
            file_name=f"gereedschapsverbruik {periode.replace('/', '-')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


# ---------------------------------------------------------------- per gereedschap

with tab_gereedschap:
    if alle_weken.empty:
        st.info("Nog geen weken ingelezen.")
    else:
        with conn() as c:
            regels = vb.verbruik(c)
        pg = vb.per_gereedschap(regels)
        keuzes = {f"{r.omschrijving} ({r.artikel})": r.artikel for r in pg.itertuples()}
        gekozen = st.selectbox("Gereedschap (duurste bovenaan, typ om te zoeken)",
                               list(keuzes))
        rij = pg[pg["artikel"] == keuzes[gekozen]].iloc[0]
        kol = st.columns(4)
        kol[0].metric("Kosten (alle weken)", vb.euro(rij["kosten"]))
        kol[1].metric("Stuks netto", aantal(rij["netto"]),
                      help=f"Uit {aantal(rij['uitgenomen'])}, retour {aantal(rij['retour'])}")
        kol[2].metric("Laatste prijs", vb.euro(rij["laatste_prijs"]))
        kol[3].metric("Leveranciersnr", rij["artikel_leverancier"] or "-")

        hist = vb.geschiedenis(regels, keuzes[gekozen])
        # Ingelezen weken zonder uitname van dit gereedschap tellen als 0
        hist = hist.set_index("week_label").reindex(
            [vb.week_label(j, w) for j, w in zip(alle_weken["jaar"], alle_weken["week"])])
        hist = hist.fillna({"aantal": 0, "kosten": 0, "status": ""}).reset_index()
        hist["kosten_tekst"] = hist["kosten"].map(vb.euro)
        st.subheader("Stuks per week")
        staafgrafiek(hist, "week_label", "aantal", "stuks", tooltip=[
            alt.Tooltip("week_label:N", title="Week"),
            alt.Tooltip("aantal:Q", title="Stuks", format=",.0f"),
            alt.Tooltip("kosten_tekst:N", title="Kosten")])
        st.dataframe(hist.drop(columns=["kosten_tekst"]), hide_index=True,
                     width="stretch", column_config={
                         "week_label": "Week",
                         "aantal": st.column_config.NumberColumn("Stuks", format="%d"),
                         "prijs": st.column_config.NumberColumn("Prijs (€)", format="localized"),
                         "kosten": st.column_config.NumberColumn("Kosten (€)", format="localized"),
                         "status": "Status"})


# ---------------------------------------------------------------- inlezen

with tab_inlezen:
    st.write("Kies de weekexport van de TM-kast (Excel). Controleer de week en "
             "klik op **Week opslaan**.")
    bestand = st.file_uploader("Weekexport (.xlsx)", type=["xlsx"])
    if bestand is not None:
        try:
            regels, totaal_export = vb.lees_export(bestand)
        except vb.ExportFout as fout:
            st.error(str(fout))
        else:
            jaar_voorstel, week_voorstel = vb.week_voor_export(bestand.name)
            kol = st.columns(2)
            jaar = kol[0].number_input("Jaar", 2020, 2100, jaar_voorstel, step=1,
                                       key=f"jaar_{bestand.name}")
            week = kol[1].number_input("Week", 1, 53, week_voorstel, step=1,
                                       key=f"week_{bestand.name}")
            st.caption("Voorstel: de week vóór de datum in de bestandsnaam.")

            fout_totaal = vb.controle_totaal(regels, totaal_export)
            if fout_totaal:
                st.warning(f"Let op: de regels tellen op tot {vb.euro(fout_totaal[0])}, "
                           f"de export noemt {vb.euro(fout_totaal[1])}.")
            st.write(f"**{len(regels)} regels**, totaal "
                     f"**{vb.euro(float(regels['kosten'].sum()))}**"
                     + (" (gelijk aan het totaal in de export)"
                        if totaal_export is not None and not fout_totaal else ""))
            st.dataframe(regels, hide_index=True, width="stretch", column_config={
                "locatie": "Locatie", "artikel": "Kastnr", "omschrijving": "Omschrijving",
                "artikel_leverancier": "Leveranciersnr",
                "prijs": st.column_config.NumberColumn("Prijs (€)", format="localized"),
                "status": "Status",
                "aantal": st.column_config.NumberColumn("Aantal", format="%d",
                                                        help="Negatief = retour"),
                "kosten": st.column_config.NumberColumn("Kosten (€)", format="localized")})

            with conn() as c:
                bestaat = vb.week_bestaat(c, jaar, week)
            vervangen = True
            if bestaat:
                st.warning(f"Week {vb.week_label(jaar, week)} is al ingelezen. "
                           "Opslaan vervangt die week (andere weken blijven staan).")
                vervangen = st.checkbox("Ja, week vervangen")
            if st.button("Week opslaan", type="primary", disabled=not vervangen):
                with conn() as c:
                    vb.sla_week_op(c, jaar, week, regels, bestand.name, totaal_export)
                st.success(f"Week {vb.week_label(jaar, week)} opgeslagen: "
                           f"{len(regels)} regels, {vb.euro(float(regels['kosten'].sum()))}.")
                st.rerun()


# ---------------------------------------------------------------- weken

with tab_weken:
    if alle_weken.empty:
        st.info("Nog geen weken ingelezen.")
    else:
        st.dataframe(
            alle_weken.sort_values(["jaar", "week"], ascending=False),
            hide_index=True, width="stretch", column_config={
                "jaar": st.column_config.NumberColumn("Jaar", format="%d"),
                "week": st.column_config.NumberColumn("Week", format="%d"),
                "bestandsnaam": "Bestand", "ingelezen_op": "Ingelezen op",
                "totaal_export": st.column_config.NumberColumn("Totaal export (€)", format="localized"),
                "regels": "Regels",
                "kosten": st.column_config.NumberColumn("Kosten (€)", format="localized")})
        with st.expander("Week verwijderen"):
            labels = [vb.week_label(j, w) for j, w in zip(alle_weken["jaar"], alle_weken["week"])]
            weg = st.selectbox("Week", labels[::-1])
            zeker = st.checkbox(f"Ja, week {weg} verwijderen")
            if st.button("Verwijderen", disabled=not zeker):
                j, w = (int(x) for x in weg.split("-"))
                with conn() as c:
                    vb.verwijder_week(c, j, w)
                st.success(f"Week {weg} verwijderd.")
                st.rerun()
        st.caption(f"Gegevensbestand: {DB_PAD}")


# ---------------------------------------------------------------- telefoon
# Alleen op de laptop zelf: wachtwoord instellen en de link voor de telefoon.

if OP_DEZE_COMPUTER:
    with tabs[4]:
        st.write("Open het programma op je telefoon (of een andere computer) via de "
                 "wifi. De laptop moet aan staan, dit programma moet draaien en de "
                 "telefoon moet op **hetzelfde netwerk** zitten.")
        st.subheader("1. Wachtwoord")
        with st.form("wachtwoord", clear_on_submit=True):
            nieuw = st.text_input("Nieuw wachtwoord", type="password")
            nog_eens = st.text_input("Nog een keer", type="password")
            if st.form_submit_button("Wachtwoord opslaan", type="primary"):
                if nieuw != nog_eens:
                    st.error("De twee wachtwoorden zijn niet gelijk.")
                else:
                    fout = tg.stel_wachtwoord_in(INSTELLINGEN, nieuw)
                    if fout:
                        st.error(fout)
                    else:
                        st.success("Wachtwoord opgeslagen.")
        ingesteld = tg.wachtwoord_ingesteld(INSTELLINGEN)
        st.caption("Ingesteld: de telefoon kan inloggen." if ingesteld else
                   "Nog niet ingesteld: de telefoon kan er nog niet in.")
        if ingesteld and st.button("Toegang via netwerk dichtzetten",
                                   help="Haalt het wachtwoord weg"):
            tg.wis_wachtwoord(INSTELLINGEN)
            st.rerun()

        st.subheader("2. Openen op de telefoon")
        adres = tg.netwerkadres()
        if not adres:
            st.warning("Geen netwerk gevonden. Zit de laptop op de wifi?")
        else:
            link = f"http://{adres}:{st.get_option('server.port')}"
            st.write(f"Scan de code met de camera van je telefoon, of typ **{link}** "
                     "in de browser.")
            qr = tg.qr_png(link)
            if qr:
                st.image(qr, width=220)
            st.caption("Lukt het niet? Windows vraagt de eerste keer of Python het "
                       "netwerk mag gebruiken: kies **Toestaan** (privénetwerken). "
                       "Op een gastnetwerk kunnen apparaten elkaar vaak niet bereiken. "
                       "Tip: zet de link op je beginscherm (Delen → Zet op beginscherm).")

        st.subheader("3. Van buiten het bedrijf (Tailscale)")
        ts = tailscale_adres()
        if ts:
            poort = st.get_option("server.port")
            link = f"http://{ts['naam'] or ts['ip']}:{poort}"
            st.write(f"Tailscale staat aan. Zet Tailscale ook aan op je telefoon en "
                     f"open **{link}** (werkt ook via 4G/5G).")
            qr = tg.qr_png(link)
            if qr:
                st.image(qr, width=220)
            if ts["naam"] and ts["ip"]:
                st.caption(f"Werkt de naam niet? Gebruik dan http://{ts['ip']}:{poort}")
        else:
            st.write("Tailscale is niet gevonden of staat uit op deze laptop. "
                     "Installeer het via https://tailscale.com/download, log in en "
                     "doe hetzelfde op je telefoon (zelfde account). Zie de "
                     "handleiding (README.md).")
