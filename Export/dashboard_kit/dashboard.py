"""
Dashboard met grote, klikbare kaarten met tekening (uit de Productieplanning-app).

Zelfde uiterlijk en dezelfde snelheid: alle stappen staan in één keer in de pagina en het
wisselen gebeurt in de browser (CSS :target), zonder de server. Zie README.md.

Gebruik (in een Streamlit-pagina):

    from dashboard_kit.dashboard import toon_dashboard
    toon_dashboard(acties=[...], groepen=[...], menu_kaarten=[...], bij_keuze=...)
"""

import html
from functools import cache

import streamlit as st

from dashboard_kit.iconen import GROEN, ROOD, icoon_img, machine_img

VAK = "dg_schermen"  # vak met de stappen na het hoofdscherm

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


def _id(actie=None, groep=None):
    """Naam van een stap: dg-starten, dg-starten-A. Het hoofdscherm heeft geen naam."""
    return "-".join(["dg"] + [x for x in (actie, groep) if x])


def _sleutel(actie=None, groep=None):
    return "scherm_" + _id(actie, groep).replace("-", "_")


def _stijl(stappen):
    """Opmaak van de kaarten en de regels die per stap alleen dat scherm tonen."""
    # Vak met alle stappen na het hoofdscherm: Streamlit zet het zelf op 1 pixel hoog; hier
    # wordt het groot gemaakt zodra een stap gekozen is, anders weg.
    regels = [
        f".st-key-{VAK} {{height: auto !important; max-height: none !important; "
        "overflow: visible !important}}",
        f".stApp:not(:has(.dg-t:target)) [data-testid=\"stLayoutWrapper\"]:has(> .st-key-{VAK}) "
        "{display:none !important}",
    ]
    for actie, groep in stappen:
        wikkel = f'[data-testid="stLayoutWrapper"]:has(> .st-key-{_sleutel(actie, groep)})'
        if actie is None:
            regels.append(f".stApp:has(.dg-t:target) {wikkel} {{display:none !important}}")
        else:
            regels.append(f".stApp:not(:has(#{_id(actie, groep)}:target)) {wikkel} "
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
    """Kaarten naast elkaar; op een smal scherm onder elkaar. De opmaak staat in het blok
    zelf (niet in de CSS), zodat het er meteen goed uitziet."""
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


def _serverkaart(sleutel, titel, uitleg, tekening, kleur="#222"):
    """Kaart met een onzichtbare knop erover (tik gaat naar de server). True bij een tik."""
    with st.container(key=f"dt_{sleutel}"):
        st.html(_kaart_html(titel, uitleg, tekening, kleur))
        return st.button(titel, key=f"dk_{sleutel}")


def toon_dashboard(acties, groepen, menu_kaarten, bij_keuze, woorden=None):
    """Toont het dashboard. Roep dit aan na st.set_page_config en de paginakop.

    acties: lijst met woordenboeken, de grote kaarten bovenaan, bijv.
        {"sleutel": "starten", "titel": "Order starten", "uitleg": "Kies station",
         "kleur": GROEN, "icoon": "starten"}          (icoon: starten, stoppen of eigen naam)
    groepen: lijst met woordenboeken, de eerste keuze (bijv. een hal of lijn), bijv.
        {"sleutel": "A", "naam": "Montage", "soort": "werkbank",
         "items": [{"code": "MON01", "naam": "Montage 1", "soort": "werkbank"}, ...]}
        (soort: een tekening uit machine_tekening, zie README)
    menu_kaarten: lijst met kleinere kaarten die direct een pagina openen, bijv.
        {"sleutel": "voorraad", "titel": "Voorraad", "uitleg": "Voorraad per artikel",
         "pagina": "voorraad", "icoon": "voorraad"}
        (pagina = de url-naam van de pagina, bijv. "voorraad" voor paginas/voorraad.py)
    bij_keuze: functie(actie, groep, item) die wordt aangeroepen als een item is gekozen.
        Zet hierin de keuze in st.session_state en roep st.switch_page(...) aan.
    woorden: eigen benamingen, bijv. {"groep": "hal", "item": "station", "items": "stations"}
    """
    w = {"groep": "groep", "item": "item", "items": "items"}
    w.update(woorden or {})
    stappen = (
        [(None, None)]
        + [(a["sleutel"], None) for a in acties]
        + [(a["sleutel"], g["sleutel"]) for a in acties for g in groepen]
    )
    # Opmaak plus de ankers die bepalen welke stap zichtbaar is. De ankers zijn vast
    # gepositioneerd en leeg, zodat de pagina bij het wisselen niet scrolt.
    st.html(_stijl(stappen) + "".join(
        f"<span class='dg-t' id='{_id(a, g)}'></span>" for a, g in stappen if a))

    # Hoofdscherm: één blok, zodat het in één keer laadt en niets verschuift.
    with st.container(key=_sleutel()):
        st.html(
            _rooster(
                [_kaart_html(a["titel"], a.get("uitleg", ""), _icoon(a["icoon"], 130),
                             a.get("kleur", "#222"), href=_id(a["sleutel"])) for a in acties],
                280,
            )
            + "<div style='height:1rem'></div>"
            + _rooster(
                [_kaart_html(m["titel"], m.get("uitleg", ""), _icoon(m["icoon"], 100), menu=m["pagina"])
                 for m in menu_kaarten],
                200,
            )
            + MENU_SCRIPT,
            unsafe_allow_javascript=True,
        )

    # De stappen na het hoofdscherm staan in een vak van 1 pixel hoog: de opmaak komt iets
    # later binnen dan de inhoud, en zonder dit lichten alle stappen even groot op.
    with st.container(height=1, border=False, key=VAK):
        for a in acties:
            kleur = a.get("kleur", "#222")
            with st.container(key=_sleutel(a["sleutel"])):
                st.html(
                    _kop_html("", f"{a['titel']} · kies de {w['groep']}")
                    + "<div style='height:1rem'></div>"
                    + _rooster(
                        [_kaart_html(
                            g["naam"],
                            f"{len(g['items'])} {w['item'] if len(g['items']) == 1 else w['items']}",
                            _machine(g["soort"], kleur), href=_id(a["sleutel"], g["sleutel"]),
                        ) for g in groepen],
                        220,
                    )
                )
            for g in groepen:
                with st.container(key=_sleutel(a["sleutel"], g["sleutel"])):
                    st.html(_kop_html(_id(a["sleutel"]),
                                      f"{a['titel']} · {g['naam']} · kies de {w['item']}"))
                    items = g["items"]
                    for start in range(0, len(items), 4):
                        for kolom, (i, item) in zip(
                            st.columns(4), enumerate(items[start:start + 4], start)
                        ):
                            with kolom:
                                if _serverkaart(f"m_{a['sleutel']}_{g['sleutel']}_{i}",
                                                item["naam"], item.get("code", ""),
                                                _machine(item["soort"], kleur)):
                                    bij_keuze(a["sleutel"], g, item)
