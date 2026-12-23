import datetime as dt
import html

import pandas as pd
import streamlit as st
from st_keyup import st_keyup

from data.bewerkingsplaatsen import BEWERKINGSPLAATSEN, GROEP_NAMEN, groep_van, juiste_plaats, volgorde_van
from components.machine_tekening import tekening_img
from utils import kaart_stijl as ks
from utils.menu import pagina_kop
from utils.startscherm import soort_van
from utils.tijden import (
    BEMET_GRENS_DIRECT,
    BEMET_GRENS_OP_RIJ,
    GRENS_GROEN,
    GRENS_ORANJE,
    bewerking,
    kleur_verschil,
    nieuw_naar_oud,
    per_artikel,
    verschil_procent,
)
from utils.tijden_opslag import bewaar_aangepast, tijden_regels_en_signalen

PERIODES = {
    "Laatste maand": 30,
    "Laatste 3 maanden": 92,
    "Laatste 12 maanden": 365,
    "Alles": None,
}
STANDAARD_PERIODE = "Laatste 12 maanden"
LAATSTE_ORDERS = 3  # zoveel laatste registraties als kaartje bovenaan
NIEUWSTE_IN_VENSTER = 3  # zoveel registraties direct in het venster, de rest onder een uitklapregel
EERSTE_ARTIKELEN = 3  # zoveel artikelkaartjes direct zichtbaar, de rest onder 'Meer artikelen'
PER_KEER = 30  # zoveel artikelkaartjes per keer (knop 'Toon meer' voor de rest)
LAMP = {"groen": "#2e7d32", "oranje": "#ef8a00", "rood": "#D0323A", None: "#8a8d93"}
LABEL_KLEUR = {"groen": "green", "oranje": "orange", "rood": "red"}
SOORT_NAAM = {"instel": ("Insteltijd", "min"), "cyclus": ("Cyclustijd", "sec/stuk")}
KLEUREN = {
    "groen": "background:#d1e7dd; color:#0f5132",
    "oranje": "background:#fff3cd; color:#664d03",
    "rood": "background:#f8d7da; color:#842029; font-weight:bold",
}


def getal(waarde, decimalen=1):
    if waarde is None:
        return "-"
    return f"{waarde:.{decimalen}f}".replace(".", ",")


def verschil_cel(procent):
    if procent is None:
        return "<td class='rechts'>-</td>"
    stijl = KLEUREN.get(kleur_verschil(procent), "")
    teken = "+" if procent > 0 else ""
    return f"<td class='rechts' style='{stijl}'>{teken}{getal(procent, 0)}%</td>"


def procent_tekst(procent):
    if procent is None:
        return "-"
    return f"{'+' if procent > 0 else ''}{getal(procent, 0)}%"


def procent_label(procent):
    """Verschil in kleur voor een label (uitklapvak): :red[+30%]."""
    kleur = LABEL_KLEUR.get(kleur_verschil(procent))
    return f":{kleur}[{procent_tekst(procent)}]" if kleur else procent_tekst(procent)


def datum_tekst(waarde):
    try:
        return pd.to_datetime(waarde, utc=True).tz_convert("Europe/Amsterdam").strftime("%d-%m-%Y")
    except Exception:
        return ""


if not st.session_state.get("is_beheerder"):
    st.error("Deze pagina is alleen voor de beheerder.")
    st.stop()

ks.pagina_stijl()
pagina_kop("paginas/tijden.py")

if bevestiging := st.session_state.pop("tijden_bevestiging", None):
    st.success(bevestiging, icon=":material/check_circle:")

supabase = st.session_state.supabase
try:
    regels, signalen = tijden_regels_en_signalen(supabase, st.session_state.gebruiker)
except Exception as fout:
    st.error(f"Laden mislukt: {fout}")
    st.stop()

if not regels:
    st.info("Er zijn nog geen registraties met een ingevulde insteltijd of cyclustijd.")
    st.stop()

stijl = """
<style>
.tijd-wrap { max-height: 620px; overflow: auto; border: 1px solid #ddd; }
.tijd { border-collapse: collapse; min-width: 760px; width: 100%; font-size: 13px; background: #fff; }
.tijd th, .tijd td { border: 1px solid #ddd; padding: 5px 7px; }
.tijd th { position: sticky; top: 0; background: #f6f7f9; z-index: 1; text-align: left; }
.tijd .rechts { text-align: right; }
.tijd .info { color: #777; font-size: 12px; }
.tijd td { white-space: nowrap; }
.tijd-blokken { display: none; }
.tijd-blok { border: 1px solid #ddd; border-radius: 8px; background: #fff; padding: 8px 10px;
             margin-bottom: 6px; font-size: 13px; color: #444; line-height: 1.4; }
.tijd-blok b { color: #222; }
/* Telefoon: blokjes in plaats van een brede tabel */
@media (max-width: 640px) {
  .tijd-wrap { display: none; }
  .tijd-blokken { display: block; }
}
</style>
"""


def tabel_html(lijst):
    """Registraties (nieuw naar oud) als tabel."""
    kop = (
        "<tr><th rowspan='2'>Datum</th><th rowspan='2'>Order</th><th rowspan='2'>Machine</th>"
        "<th rowspan='2'>Insteller</th><th rowspan='2'>Operator</th>"
        "<th colspan='3'>Insteltijd (min)</th><th colspan='3'>Cyclustijd (sec/stuk)</th></tr>"
        "<tr><th>Werkelijk</th><th>Gepland</th><th>Verschil</th>"
        "<th>Werkelijk</th><th>Gepland</th><th>Verschil</th></tr>"
    )
    html_rijen = ""
    for r in lijst:
        html_rijen += (
            "<tr>"
            f"<td>{datum_tekst(r['datum'])}</td>"
            f"<td>{html.escape(r['productieordernr'])}</td>"
            f"<td>{html.escape(r['machine'])}</td>"
            f"<td>{html.escape(r['insteller'])}</td>"
            f"<td class='info'>{html.escape(r['operator'])}</td>"
            f"<td class='rechts'>{getal(r['instel'])}</td>"
            f"<td class='rechts'>{getal(r['plan_instel'])}</td>"
            f"{verschil_cel(verschil_procent(r['instel'], r['plan_instel']))}"
            f"<td class='rechts'>{getal(r['cyclus'])}</td>"
            f"<td class='rechts'>{getal(r['plan_cyclus'])}</td>"
            f"{verschil_cel(verschil_procent(r['cyclus'], r['plan_cyclus']))}"
            "</tr>"
        )
    blokken = "".join(
        "<div class='tijd-blok'>"
        f"<b>{datum_tekst(r['datum'])}</b> · {html.escape(r['productieordernr'])} · {html.escape(r['machine'])}<br>"
        f"{html.escape(r['insteller'])} <span style='color:#888'>· {html.escape(r['operator'])}</span><br>"
        f"{blok_tijd(r, 'instel')} · {blok_tijd(r, 'cyclus')}"
        "</div>"
        for r in lijst
    )
    return (
        f"{stijl}<div class='tijd-wrap'><table class='tijd'>{kop}{html_rijen}</table></div>"
        f"<div class='tijd-blokken'>{blokken}</div>"
    )


def blok_tijd(r, soort):
    naam, eenheid = {"instel": ("Instel", "min"), "cyclus": ("Cyclus", "s")}[soort]
    procent = verschil_procent(r[soort], r[f"plan_{soort}"])
    return (
        f"{naam} {getal(r[soort])} / {getal(r[f'plan_{soort}'])} {eenheid} "
        f"<b style='color:{LAMP[kleur_verschil(procent)]}'>{procent_tekst(procent)}</b>"
    )


def aangepast_knop(artikel, plek, soort, signaal, sleutel):
    """Advies voor Bemet met de knop 'Aangepast in Bemet'."""
    naam, eenheid = SOORT_NAAM[soort]
    tekst, knop = st.columns([5, 2], vertical_alignment="center")
    tekst.markdown(
        f"**{naam}**: gepland {getal(signaal['gepland'])} {eenheid}, laatste keer "
        f"{procent_label(signaal['verschil'])}. Advies Bemet: **{getal(signaal['advies'])} {eenheid}** "
        f"(middelste van de laatste {signaal['aantal']})."
    )
    if knop.button("Aangepast in Bemet", key=sleutel, icon=":material/check:", width="stretch"):
        try:
            bewaar_aangepast(supabase, artikel, plek, soort, signaal["gepland"], signaal["advies"])
        except Exception as fout:
            st.error(f"Opslaan mislukt: {fout}")
        else:
            # Het venster sluit; na het opnieuw laden volgt de groene bevestiging
            st.session_state.tijden_bevestiging = f"**{artikel}** ({plek}): {naam.lower()} staat als aangepast in Bemet."
            st.rerun()


def bemet_blok(artikel, plek, voorvoegsel):
    for soort, signaal in signalen.get((artikel, plek), {}).items():
        aangepast_knop(artikel, plek, soort, signaal, f"{voorvoegsel}_{soort}_{artikel}_{plek}")


@st.dialog("Artikel", width="large")
def artikel_venster(rij):
    artikel, plek = rij["artikelnummer"], rij["bewerkingsplaats"]
    st.markdown(f"**{artikel}** · werkplek {plek} · {rij['aantal']}x gemaakt · nieuw naar oud")
    bemet_blok(artikel, plek, "venster")
    nieuwste, ouder = rij["regels"][:NIEUWSTE_IN_VENSTER], rij["regels"][NIEUWSTE_IN_VENSTER:]
    st.html(tabel_html(nieuwste))
    if ouder:
        with st.expander(f"Oudere registraties ({len(ouder)})", icon=":material/history:"):
            st.html(tabel_html(ouder))


# Kaartjes in de stijl van Wekelijks onderhoud: rand, achtergrond, lamp en knop in de kleur
# van het grootste verschil; grijs = geen geplande tijd bekend. Plaatje links, tekst rechts,
# zodat een kaartje ook op een telefoon laag blijft.
st.markdown(
    "<style>"
    + "".join(
        f"[class*='st-key-tk_{naam}_'] {{border:2px solid {kleur} !important; border-radius:12px !important;"
        f"background:color-mix(in srgb, {kleur} 9%, #ffffff); gap:0.5rem; padding:10px !important}}"
        f"[class*='st-key-tb_{naam}_'] button {{background:{kleur}; border-color:{kleur}; color:#fff;"
        f"min-height:2.2rem; padding:0.2rem 0.6rem}}"
        f"[class*='st-key-tb_{naam}_'] button:hover {{filter:brightness(1.08); color:#fff; border-color:{kleur}}}"
        f"[class*='st-key-tb_{naam}_'] button p {{color:#fff}}"
        for naam, kleur in [(k or "grijs", v) for k, v in LAMP.items()]
    )
    + f"[class*='st-key-tijd_bemet'] details {{border:2px solid {LAMP['rood']} !important;"
    f"border-radius:12px !important; background:color-mix(in srgb, {LAMP['rood']} 9%, #ffffff)}}"
    f"[class*='st-key-tijd_bemet'] summary, [class*='st-key-tijd_bemet'] summary p {{color:#842029}}"
    + "</style>",
    unsafe_allow_html=True,
)


def kaart_kleur(regel):
    verschillen = [verschil_procent(regel[s], regel[f"plan_{s}"]) for s in ("instel", "cyclus")]
    verschillen = [v for v in verschillen if v is not None]
    return kleur_verschil(max(verschillen)) if verschillen else None


def tijd_regel(regel, soort):
    naam, eenheid = {"instel": ("Instel", "min"), "cyclus": ("Cyclus", "s")}[soort]
    procent = verschil_procent(regel[soort], regel[f"plan_{soort}"])
    kleur = LAMP[kleur_verschil(procent)]
    return (
        f"<div>{naam} {getal(regel[soort])} / {getal(regel[f'plan_{soort}'])} {eenheid} "
        f"<b style='color:{kleur}'>{procent_tekst(procent)}</b></div>"
    )


def kaart_html(plaats, lamp, titel, regels_html):
    """Plaatje van de machine links, tekst rechts."""
    return (
        "<div style='display:flex; gap:10px; align-items:center'>"
        f"<div style='flex:0 0 78px'>{tekening_img(soort_van(juiste_plaats(plaats)), lamp)}</div>"
        "<div style='min-width:0; font-size:13px; color:#444; line-height:1.35'>"
        f"<div style='font-weight:600; font-size:15px; color:#222'>{html.escape(titel)}</div>"
        f"{regels_html}</div></div>"
    )


alle_bewerkingen = {bewerking(rij["laatste"]): rij for rij in per_artikel(regels)}
bemet_label = "<div style='font-weight:700; color:#842029'>⚠ Bemet aanpassen</div>"

# ---------------- Laatste orders ----------------
st.subheader(f"Laatste {LAATSTE_ORDERS} orders")
for kolom, (i, regel) in zip(
    st.columns(LAATSTE_ORDERS), enumerate(nieuw_naar_oud(regels)[:LAATSTE_ORDERS])
):
    kleur = kaart_kleur(regel)
    naam = kleur or "grijs"
    with kolom.container(border=True, key=f"tk_{naam}_o{i}"):
        st.html(kaart_html(
            regel["bewerkingsplaats"], LAMP[kleur], regel["artikelnummer"],
            f"<div style='color:#666'>{datum_tekst(regel['datum'])} · {html.escape(regel['machine'])}"
            f" · {html.escape(regel['insteller'])}</div>"
            + tijd_regel(regel, "instel") + tijd_regel(regel, "cyclus")
            + (bemet_label if bewerking(regel) in signalen else ""),
        ))
        if st.button("Bekijk historie", key=f"tb_{naam}_o{i}", width="stretch"):
            artikel_venster(alle_bewerkingen[bewerking(regel)])

# ---------------- Aanpassen in Bemet (één openklapbaar rood kaartje) ----------------
if signalen:
    aantal_bemet = len({artikel for artikel, _ in signalen})
    with st.expander(
        f"**Aanpassen in Bemet – {aantal_bemet} {'artikel' if aantal_bemet == 1 else 'artikelen'}**",
        icon=":material/warning:", key="tijd_bemet",
    ):
        st.caption(
            f"2x op rij meer dan {BEMET_GRENS_OP_RIJ}% of 1x meer dan {BEMET_GRENS_DIRECT}% afwijking "
            "(sneller of langzamer). Open voor het advies en de knop 'Aangepast in Bemet'."
        )
        for i, ((artikel, plek), per_soort) in enumerate(signalen.items()):
            delen = []
            for soort, signaal in per_soort.items():
                naam_soort, eenheid = {"instel": ("Instel", "min"), "cyclus": ("Cyclus", "s")}[soort]
                delen.append(
                    f"{naam_soort} {getal(signaal['gepland'])} → **{getal(signaal['advies'])}** {eenheid} "
                    f"{procent_label(signaal['verschil'])}"
                )
            tekst, knop = st.columns([5, 2], vertical_alignment="center")
            tekst.markdown(f"**{artikel}** · {plek} · " + " · ".join(delen))
            if knop.button("Openen", key=f"tb_rood_b{i}", width="stretch"):
                artikel_venster(alle_bewerkingen[(artikel, plek)])

# ---------------- Zoeken en filters (in één kaartje) ----------------
st.subheader("Alle artikelnummers")
with st.container(key="ks_kaart_tijd_filters"):
    zoekterm = st_keyup(
        "Zoek artikelnummer", placeholder="Zoek op (een deel van) het artikelnummer", debounce=300,
        key="zoek_tijden", label_visibility="collapsed",
    )
    with st.expander("Filters", icon=":material/tune:"):
        periode_kolom, groep_kolom, machine_kolom = st.columns(3)
        periode = periode_kolom.selectbox("Periode", list(PERIODES), index=list(PERIODES).index(STANDAARD_PERIODE))
        groep_letters = sorted({groep_van(r["machine"]) for r in regels} - {""})
        gekozen_groep = groep_kolom.selectbox(
            "Machinegroep",
            ["alle"] + groep_letters,
            format_func=lambda g: "Alle groepen" if g == "alle" else f"{g} - {GROEP_NAMEN.get(g, g)}",
        )
        machines = sorted(
            {juiste_plaats(r["machine"]) for r in regels if r["machine"]}
            & {b["plaats"] for b in BEWERKINGSPLAATSEN if gekozen_groep in ("alle", b["groep"])},
            key=volgorde_van,
        )
        omschrijving_per = {b["plaats"]: b["omschrijving"] for b in BEWERKINGSPLAATSEN}
        gekozen_machine = machine_kolom.selectbox(
            "Machine",
            ["alle"] + machines,
            format_func=lambda p: "Alle machines" if p == "alle" else f"{p} - {omschrijving_per.get(p, '')}",
        )
        insteller_kolom, operator_kolom = st.columns(2)
        instellers = sorted({r["insteller"] for r in regels}, key=str.lower)
        gekozen_insteller = insteller_kolom.selectbox(
            "Insteller", ["alle"] + instellers, format_func=lambda o: "Alle instellers" if o == "alle" else o
        )
        operators = sorted({r["operator"] for r in regels}, key=str.lower)
        gekozen_operator = operator_kolom.selectbox(
            "Operator", ["alle"] + operators, format_func=lambda o: "Alle operators" if o == "alle" else o
        )

dagen = PERIODES[periode]
vanaf = (
    pd.Timestamp(dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=dagen)) if dagen else None
)


def past(regel):
    if vanaf is not None:
        try:
            if pd.to_datetime(regel["datum"], utc=True) < vanaf:
                return False
        except Exception:
            return False
    machine = juiste_plaats(regel["machine"])
    if gekozen_groep != "alle" and groep_van(machine) != gekozen_groep:
        return False
    if gekozen_machine != "alle" and machine != gekozen_machine:
        return False
    if gekozen_insteller != "alle" and regel["insteller"] != gekozen_insteller:
        return False
    if gekozen_operator != "alle" and regel["operator"] != gekozen_operator:
        return False
    if zoekterm and zoekterm.lower() not in regel["artikelnummer"].lower():
        return False
    return True


gefilterd = [r for r in regels if past(r)]
if not gefilterd:
    st.info("Geen registraties voor deze keuze.")
    st.stop()

zonder_plan = sum(1 for r in gefilterd if r["plan_instel"] is None and r["plan_cyclus"] is None)
if zonder_plan:
    st.caption(f"{zonder_plan} van de {len(gefilterd)} registraties zonder geplande tijd.")

# ---------------- Alle artikelnummers (kaartjes) ----------------
artikelen = per_artikel(gefilterd)
st.caption(
    f"{len(artikelen)} kaartjes (artikel per werkplek), laatst gemaakt bovenaan. Kleur = gemiddeld verschil: groen tot "
    f"{GRENS_GROEN}%, oranje tot {GRENS_ORANJE}%, rood meer dan {GRENS_ORANJE}% langzamer."
)


def gemiddeld_regel(rij, soort):
    naam = {"instel": "Instel", "cyclus": "Cyclus"}[soort]
    procent = rij[f"verschil_{soort}"]
    return (
        f"<div>{naam} gem. <b style='color:{LAMP[kleur_verschil(procent)]}'>"
        f"{procent_tekst(procent)}</b></div>"
    )


def artikel_kaartjes(lijst, eerste=0):
    """Artikelkaartjes, 3 per rij; eerste = volgnummer van het eerste kaartje (voor unieke sleutels)."""
    for start in range(0, len(lijst), 3):
        for kolom, (i, rij) in zip(st.columns(3), enumerate(lijst[start:start + 3], eerste + start)):
            artikel = rij["artikelnummer"]
            verschillen = [v for v in (rij["verschil_instel"], rij["verschil_cyclus"]) if v is not None]
            kleur = kleur_verschil(max(verschillen)) if verschillen else None
            naam = kleur or "grijs"
            with kolom.container(border=True, key=f"tk_{naam}_a{i}"):
                st.html(kaart_html(
                    rij["laatste"]["bewerkingsplaats"], LAMP[kleur], artikel or "(geen artikelnummer)",
                    f"<div style='color:#666'>{html.escape(rij['bewerkingsplaats'])} · "
                    f"laatst {datum_tekst(rij['laatste']['datum'])} · {rij['aantal']}x</div>"
                    + gemiddeld_regel(rij, "instel") + gemiddeld_regel(rij, "cyclus")
                    + (bemet_label if bewerking(rij["laatste"]) in signalen else ""),
                ))
                if st.button("Openen", key=f"tb_{naam}_a{i}", width="stretch"):
                    artikel_venster(rij)


def meer_knop(aantal_tonen):
    if len(artikelen) > aantal_tonen:
        if st.button(f"Toon meer ({len(artikelen) - aantal_tonen} over)", icon=":material/expand_more:",
                     key="tijden_meer", width="stretch"):
            st.session_state.tijden_aantal = aantal_tonen + PER_KEER
            st.rerun()


aantal_tonen = st.session_state.get("tijden_aantal", PER_KEER)
zoekt = bool(zoekterm) or (periode, gekozen_groep, gekozen_machine, gekozen_insteller, gekozen_operator) != (
    STANDAARD_PERIODE, "alle", "alle", "alle", "alle"
)
if zoekt:
    # Zoeken of filteren: alle resultaten direct (per 30)
    artikel_kaartjes(artikelen[:aantal_tonen])
    meer_knop(aantal_tonen)
else:
    # Standaard: de laatste 3 artikelen, de rest onder een uitklapregel
    artikel_kaartjes(artikelen[:EERSTE_ARTIKELEN])
    rest = artikelen[EERSTE_ARTIKELEN:]
    if rest:
        with st.expander(f"Meer artikelen ({len(rest)})", icon=":material/expand_more:", key="tijden_rest"):
            artikel_kaartjes(rest[:aantal_tonen - EERSTE_ARTIKELEN], EERSTE_ARTIKELEN)
            meer_knop(aantal_tonen)
