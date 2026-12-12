"""
Dashboard: grote, klikbare knoppen met een tekening, voor de werkvloer.

Order starten / Order stoppen -> machinegroep -> machine -> Productieplanning
met alleen die machine. Voorraad, Onderhoud en Storing openen direct de pagina.
De cijfers die eerst op het Dashboard stonden, staan nu op de pagina Kengetallen.

Snelheid: alle stappen (hoofdscherm, groepen, machines) staan in één keer in de
pagina. Welke stap zichtbaar is, bepaalt het stukje achter de # in de adresbalk
(CSS :target). Wisselen tussen stappen gebeurt dus op de telefoon zelf, zonder
de server. Alleen de laatste tik (machine of Voorraad/Onderhoud/Storing) gaat
naar de server.
"""

import html
from functools import cache

import streamlit as st

from components.dashboard_iconen import GROEN, ROOD, icoon_img, machine_img
from data.machines import machine_sleutel
from utils import kaart_stijl as ks
from utils.menu import pagina_kop
from utils.status import machines_stil_deze_week
from utils.tijden_opslag import aantal_bemet_aanpassen
from utils.startscherm import GROEP_SOORT, groepen, machines_in_groep

ACTIES = {
    "starten": ("Order starten", GROEN),
    "stoppen": ("Order stoppen", ROOD),
}
VAK = "dg_schermen"  # vak met de stappen na het hoofdscherm
GROEPEN = groepen()  # (letter, keuzetekst voor de planning, naam)


def _id(actie=None, letter=None):
    """Naam van een stap: dg-starten, dg-starten-A. Het hoofdscherm heeft geen naam."""
    return "-".join(["dg"] + [x for x in (actie, letter) if x])


def _sleutel(actie=None, letter=None):
    return "scherm_" + _id(actie, letter).replace("-", "_")


STAPPEN = (
    [(None, None)]
    + [(a, None) for a in ACTIES]
    + [(a, letter) for a in ACTIES for letter, _k, _n in GROEPEN]
)


def _stijl():
    """Opmaak van de kaarten en de regels die per stap alleen dat scherm tonen."""
    # Vak met alle stappen na het hoofdscherm: Streamlit zet het zelf op 1 pixel hoog (zie
    # onderaan); hier wordt het groot gemaakt zodra een stap gekozen is, anders weg.
    regels = [
        f".st-key-{VAK} {{height: auto !important; max-height: none !important; "
        "overflow: visible !important}}",
        f".stApp:not(:has(.dg-t:target)) [data-testid=\"stLayoutWrapper\"]:has(> .st-key-{VAK}) "
        "{display:none !important}",
    ]
    for actie, letter in STAPPEN:
        wikkel = f'[data-testid="stLayoutWrapper"]:has(> .st-key-{_sleutel(actie, letter)})'
        if actie is None:
            # Hoofdscherm: weg zodra een andere stap is gekozen
            regels.append(f".stApp:has(.dg-t:target) {wikkel} {{display:none !important}}")
        else:
            regels.append(f".stApp:not(:has(#{_id(actie, letter)}:target)) {wikkel} "
                          "{display:none !important}")
    return f"""
    <style>
    {chr(10).join(regels)}
    [class*="st-key-dt_"] {{ position: relative; }}
    [class*="st-key-dk_"] {{
        position: absolute !important; inset: 0 !important; z-index: 5;
        margin: 0 !important; width: 100% !important; height: 100% !important;
    }}
    [class*="st-key-dk_"] div, [class*="st-key-dk_"] button {{
        width: 100% !important; height: 100% !important; min-height: 0 !important;
    }}
    [class*="st-key-dk_"] button {{ opacity: 0; cursor: pointer; }}
    .dg-knop {{
        transition: border-color 0.15s, box-shadow 0.15s;
        -webkit-tap-highlight-color: transparent;
    }}
    a.dg-knop:hover, [class*="st-key-dt_"]:hover .dg-knop {{
        border-color: {ROOD} !important; box-shadow: 0 3px 10px rgba(0,0,0,0.15);
    }}
    a.dg-knop:active, [class*="st-key-dt_"]:active .dg-knop {{ transform: scale(0.98); }}
    .dg-kop {{ display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }}
    .dg-terug {{
        display: inline-flex; align-items: center; min-height: 48px; padding: 0 18px;
        border: 2px solid #ddd; border-radius: 10px; background: #fff;
        font-weight: 600; text-decoration: none !important; color: #222 !important;
    }}
    .dg-terug:hover {{ border-color: {ROOD}; }}
    .dg-titel {{ font-size: 1.5rem; font-weight: 700; color: {ROOD}; }}
    /* Ankers die de stap bepalen: onzichtbaar en vast, zodat de pagina niet scrolt */
    .dg-t {{ position: fixed; top: 0; left: 0; width: 0; height: 0; }}
    </style>
    """


def _rooster(kaarten, breedte):
    """Kaarten naast elkaar; op een smal scherm onder elkaar. De opmaak staat in het
    blok zelf (niet in de CSS), zodat het er meteen goed uitziet."""
    return (
        "<div style='display:grid; gap:1rem; grid-template-columns:"
        f"repeat(auto-fit, minmax(min(100%, {breedte}px), 1fr))'>" + "".join(kaarten) + "</div>"
    )


def _kaart_html(titel, uitleg, tekening, kleur="#222", href=None, menu=None):
    inhoud = (
        f"{tekening}"
        f"<div style='font-size:1.35rem; font-weight:700; color:{kleur}; margin-top:8px'>"
        f"{html.escape(titel)}</div>"
        f"<div style='font-size:0.9rem; color:#666'>{html.escape(uitleg)}</div>"
    )
    # De vorm staat in de kaart zelf (niet in de CSS), zodat de kaart er meteen goed uitziet
    # en niet verspringt als de opmaak een moment later binnenkomt.
    vorm = (
        f"display:block; box-sizing:border-box; border:2px solid {kleur}; border-radius:16px; "
        "background:#fff; padding:14px 10px 12px 10px; text-align:center; "
        "text-decoration:none; color:inherit"
    )
    if menu is not None:
        # Gewone link naar de pagina; het script hieronder klikt het menu van Streamlit aan
        return f"<a class='dg-knop' href='/{menu}' data-dg-menu='{menu}' style='{vorm}'>{inhoud}</a>"
    if href is not None:
        return f"<a class='dg-knop' href='#{href}' style='{vorm}'>{inhoud}</a>"
    return f"<div class='dg-knop' style='{vorm}'>{inhoud}</div>"


def _kop_html(terug, tekst):
    return (
        f"<div class='dg-kop'><a class='dg-terug' href='#{terug}'>← Terug</a>"
        f"<span class='dg-titel'>{html.escape(tekst)}</span></div>"
    )


@cache
def _icoon(naam, hoogte):
    return icoon_img(naam, hoogte)


@cache
def _machine(soort, kleur):
    return machine_img(soort, kleur)


def serverkaart(sleutel, titel, uitleg, tekening, kleur="#222"):
    """Kaart met een onzichtbare knop erover (tik gaat naar de server). True bij een tik."""
    with st.container(key=f"dt_{sleutel}"):
        st.html(_kaart_html(titel, uitleg, tekening, kleur))
        return st.button(titel, key=f"dk_{sleutel}")


def _naar(pagina):
    st.switch_page(pagina)


ks.pagina_stijl()
pagina_kop("paginas/startscherm.py")
# Order stoppen alleen voor wie dat mag (beheerder, of aangevinkt in Beheer > Gebruikers)
acties = {k: v for k, v in ACTIES.items() if k != "stoppen" or st.session_state.get("mag_stoppen", False)}
try:
    STIL = machines_stil_deze_week()  # storing/onderhoud deze week: lamp bij Order starten rood
except Exception:
    STIL = set()
# Opmaak plus de ankers die bepalen welke stap zichtbaar is (zie bovenaan). De ankers zijn
# vast gepositioneerd en leeg, zodat de pagina bij het wisselen niet scrolt.
st.html(_stijl() + "".join(f"<span class='dg-t' id='{_id(a, l)}'></span>" for a, l in STAPPEN if a in acties))

# ---------- Hoofdscherm ----------
# Eén blok in plaats van losse kaarten: dan laadt het in één keer en verschuift er niets.
# De drie onderste kaarten zijn links naar het menu van Streamlit (snel, zonder de server).
MENU_KAARTEN = [
    ("voorraad", "Voorraad", "Voorraad per artikel", "voorraad"),
    ("onderhoud", "Onderhoud", "Wekelijks onderhoud", "onderhoud"),
    ("storing", "Storing", "Storingen en gepland onderhoud", "storingen"),
]
MENU_SCRIPT = """
<script>
(function () {
    if (window.__dgMenu) return;
    window.__dgMenu = true;
    document.addEventListener("click", function (e) {
        var a = e.target.closest && e.target.closest("a[data-dg-menu]");
        if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
        var link = document.querySelector('[data-testid="stSidebarNavLink"][href$="/' + a.dataset.dgMenu + '"]');
        if (!link) return;  // lukt dat niet: dan werkt de gewone link
        e.preventDefault();
        // Op een telefoon klapt het menu bij deze klik open (bij een tik van de gebruiker zelf
        // klapt het dicht). Het menu blijft daarom onzichtbaar en wordt zo nodig weer gesloten.
        var kast = document.querySelector('[data-testid="stSidebar"]');
        var was = kast ? kast.dataset.collapsed : null;
        if (was === "true") kast.style.visibility = "hidden";
        link.click();
        if (was === "true") {
            var sluit = function () {
                if (kast.dataset.collapsed === "false") {
                    var knop = document.querySelector('[data-testid="stSidebarCollapseButton"] button')
                        || document.querySelector('[data-testid="stSidebarCollapseButton"]');
                    if (knop) knop.click();
                }
            };
            setTimeout(sluit, 60);
            setTimeout(function () { sluit(); kast.style.visibility = ""; }, 400);
        }
    });
})();
</script>
"""

with st.container(key=_sleutel()):
    st.html(
        _rooster(
            [_kaart_html(titel, "Kies machinegroep en machine", _icoon(actie, 130), kleur, href=_id(actie))
             for actie, (titel, kleur) in acties.items()],
            280,
        )
        + "<div style='height:1rem'></div>"
        + _rooster(
            [_kaart_html(titel, uitleg, _icoon(sleutel, 100), menu=menu)
             for sleutel, titel, uitleg, menu in MENU_KAARTEN],
            200,
        )
        + MENU_SCRIPT,
        unsafe_allow_javascript=True,
    )
    # Beheerder: hoeveel artikelen in Bemet aangepast moeten worden (Tijdsanalyse).
    # Onder de kaarten, zodat er bovenaan niets verspringt.
    if st.session_state.get("is_beheerder"):
        aantal = aantal_bemet_aanpassen(st.session_state.supabase, st.session_state.get("gebruiker", ""))
        if aantal:
            if st.button(
                f":red[**{aantal} artikel{'en' if aantal != 1 else ''}: tijden in Bemet aanpassen**]",
                icon=":material/warning:", key="bemet_aanpassen",
            ):
                _naar("paginas/tijden.py")

# ---------- Per actie: kies de machinegroep, en per groep: kies de machine ----------
# Het vak is met opzet 1 pixel hoog: de stappen erin zijn pas klaar als de opmaak er is.
# Zo zie je ze niet even groot opdoemen tijdens het laden (de opmaak komt iets later).
with st.container(height=1, border=False, key=VAK):
    for actie, (actie_titel, kleur) in acties.items():
        with st.container(key=_sleutel(actie)):
            st.html(
                _kop_html("", f"{actie_titel} · kies de machinegroep")
                + "<div style='height:1rem'></div>"
                + _rooster(
                    [_kaart_html(
                        naam, f"{len(machines_in_groep(letter))} machine"
                        + ("s" if len(machines_in_groep(letter)) != 1 else ""),
                        _machine(GROEP_SOORT[letter], kleur), href=_id(actie, letter),
                    ) for letter, _keuze, naam in GROEPEN],
                    220,
                )
            )

        for letter, keuze_groep, naam in GROEPEN:
            with st.container(key=_sleutel(actie, letter)):
                st.html(_kop_html(_id(actie), f"{actie_titel} · {naam} · kies de machine"))
                machines = machines_in_groep(letter)
                for start in range(0, len(machines), 4):
                    for kolom, (i, (plaats, machine, soort)) in zip(
                        st.columns(4), enumerate(machines[start:start + 4], start)
                    ):
                        with kolom:
                            if serverkaart(f"m_{actie}_{letter}_{i}", machine, plaats,
                                           _machine(soort, ROOD if actie == "starten"
                                                    and machine_sleutel(plaats, machine) in STIL else kleur)):
                                st.session_state.planning_keuze = {
                                    "groep": keuze_groep,
                                    "plaats": plaats,
                                    "machine": machine,
                                    "actie": actie,
                                }
                                _naar("paginas/planning.py")
