import os
import time
from datetime import datetime, timedelta
from pathlib import Path

import streamlit as st
from supabase import ClientOptions, create_client
from streamlit_cookies_controller import CookieController
from streamlit_cookies_controller.cookie_controller import _cookie_controller

from utils.venster_stijl import VENSTER_STIJL
from utils.menu import menu_indeling, titel_van
from utils import gebruikers
from utils.toegang import heeft_toegang, kies_startpagina
from utils.inlog import TokenKetting, geldige_sessie, inlog_bijhouden

# Stopwatch: het moment waarop de server begint met deze klik
START_KLIK = time.perf_counter()

MAP = Path(__file__).parent  # de map waarin app.py staat
LOGO = "assets/logo.png"  # het volledige De Gier-logo
ICOON = "assets/icon-512.png"  # de G, voor het tabblad van de browser
KASSEN = MAP / "static" / "kassen.jpg"  # de achtergrondfoto
ROOD = "#D0323A"  # het rood uit het De Gier-logo
ROOD_RGB = "208,50,58"
LETTERTYPE = "'Segoe UI', 'Segoe UI Web', Roboto, 'Helvetica Neue', Arial, sans-serif"

# Achtergrond: hoe sterk de witte waas en de rode gloed zijn (0 = niets, 1 = helemaal)
WITTE_WAAS = 0.78
RODE_GLOED_ONDER = 0.75
RODE_GLOED_BOVEN = 0.25

heeft_logo = os.path.exists(LOGO)
heeft_icoon = os.path.exists(ICOON)

st.set_page_config(
    page_title="Productieplanning De Gier",
    page_icon=ICOON if heeft_icoon else (LOGO if heeft_logo else "🏭"),
    layout="wide",
)

# De kassenfoto als los bestand (uit de map static).
# De browser haalt hem één keer op en onthoudt hem; hij gaat niet meer bij elke klik mee.
if KASSEN.exists():
    ACHTERGROND_FOTO = 'url("app/static/kassen.jpg") center / cover no-repeat fixed'
    # Telefoon en tablet: foto met een vaste hoogte bovenaan. "cover" en "fixed" werken
    # daar niet goed: op Streamlit Cloud groeit de app op een iPhone mee met de inhoud,
    # waardoor de foto tijdens het laden steeds opnieuw werd geschaald (verspringen).
    ACHTERGROND_FOTO_MOBIEL = 'url("app/static/kassen.jpg") center top / auto 900px no-repeat'
else:
    ACHTERGROND_FOTO = "#ffffff"
    ACHTERGROND_FOTO_MOBIEL = "#ffffff"

# Telefoon en tablet: hoogte van de foto en de rode gloed (vast, zie hierboven) en de kleur
# eronder (zelfde kleur als de onderkant van de gloed, zodat je geen rand ziet).
ACHTERGROND_HOOGTE_MOBIEL = "900px"
ONDERKLEUR_MOBIEL = "rgb(194,75,81)"

# Logo linksboven in het menu (als het bestand er is)
if heeft_logo:
    st.logo(LOGO, size="large", icon_image=ICOON if heeft_icoon else LOGO)

# Opmaak: lettertype, kassenfoto met rode gloed, rode accenten, vensters in het midden.
# Met st.html neemt een blok met alleen opmaak geen ruimte in op de pagina.
st.html(
    f"""
    <style>
    .stApp, .stApp p, .stApp label, .stApp h1, .stApp h2, .stApp h3,
    .stApp button, .stApp input, .stApp textarea, .stApp table {{
        font-family: {LETTERTYPE};
    }}
    [data-testid="stAppViewContainer"] {{
        background:
            linear-gradient(rgba(255,255,255,{WITTE_WAAS}), rgba(255,255,255,{WITTE_WAAS})),
            linear-gradient(to top,
                rgba({ROOD_RGB},{RODE_GLOED_ONDER}) 0%,
                rgba({ROOD_RGB},{RODE_GLOED_BOVEN}) 70%,
                rgba({ROOD_RGB},{RODE_GLOED_BOVEN}) 100%),
            {ACHTERGROND_FOTO};
    }}
    [data-testid="stHeader"] {{
        background: transparent;
    }}
    /* Rode streep rechts van het menu. Als schaduw binnen het menu, niet als rand:
       een rand nam ook bij het ingeklapte menu (telefoon) 3 pixels ruimte in, waardoor
       de pagina tijdens het laden opzij schoof. */
    [data-testid="stSidebar"] {{
        box-shadow: inset -3px 0 0 {ROOD};
    }}
    /* Menu: hoofdkopjes in De Gier-rood met een dun lijntje eronder */
    [data-testid="stNavSectionHeader"] {{
        color: {ROOD} !important;
        font-size: 0.72rem !important;
        font-weight: 700 !important;
        letter-spacing: 0.09em;
        text-transform: uppercase;
        border-bottom: 1px solid rgba({ROOD_RGB},0.25);
        margin: 0.9rem 0.5rem 0.25rem 0.5rem;
        padding: 0 0 0.2rem 0 !important;
    }}
    [data-testid="stNavSectionHeader"] * {{
        color: {ROOD} !important;
        font-size: inherit !important;
        font-weight: inherit !important;
    }}
    /* Actieve pagina: wit vlak met een rood streepje links */
    [data-testid="stSidebarNavLink"][aria-current="page"] {{
        background: #ffffff;
        border-left: 3px solid {ROOD};
    }}
    [data-testid="stSidebarNavLink"][aria-current="page"] span {{
        font-weight: 600;
    }}
    [data-testid="stSidebarHeader"] img {{
        height: 3.5rem !important;
        max-width: 100% !important;
    }}
    h1 {{
        border-bottom: 3px solid {ROOD};
        padding-bottom: 6px;
        overflow-wrap: normal;
        word-break: normal;
        hyphens: none;
    }}
    h2, h3 {{
        color: {ROOD};
    }}
    /* Het cookie-onderdeel (inlog onthouden) is onzichtbaar, maar nam ruimte in.
       Als het daarna verdween, sprong de hele pagina omhoog. Nu altijd verborgen. */
    /* Tijdens het herladen niet vaag worden (dat zag eruit als knipperen).
       Rechtsboven blijft het teken zichtbaar dat de app bezig is. */
    [data-stale="true"] {{
        opacity: 1 !important;
        transition: none !important;
    }}
    .st-key-cookie_vak,
    [data-testid="stLayoutWrapper"]:has(> .st-key-cookie_vak),
    .st-key-cookie_lees,
    [data-testid="stLayoutWrapper"]:has(> .st-key-cookie_lees) {{
        display: none !important;
    }}
    div[data-baseweb="modal"] > div,
    div[data-baseweb="modal"] > div > div {{
        align-items: center !important;
        justify-content: center !important;
    }}
    [role="dialog"] {{
        margin: auto !important;
        top: auto !important;
        bottom: auto !important;
        max-height: 90vh !important;
        overflow-y: auto !important;
        border-radius: 10px !important;
        border-top: 4px solid {ROOD};
    }}

    /* ---------- Knoppen: indrukken ---------- */
    /* Een schaduw als rand onder de knop; bij indrukken zakt de knop daarin.
       Schaduw en verschuiven nemen geen ruimte in, dus de pagina verspringt niet. */
    :is([data-testid^="stBaseButton-primary"], [data-testid^="stBaseButton-secondary"],
        [data-testid^="stBaseButton-segmented_control"], [data-testid^="stBaseButton-pills"],
        [data-testid^="stBaseLinkButton-"]):not(:disabled, [disabled]) {{
        box-shadow: 0 4px 0 rgba(0,0,0,0.25);
        transition: transform 0.05s, box-shadow 0.05s;
    }}
    :is([data-testid^="stBaseButton-primary"], [data-testid^="stBaseButton-secondary"],
        [data-testid^="stBaseButton-segmented_control"], [data-testid^="stBaseButton-pills"],
        [data-testid^="stBaseLinkButton-"]):not(:disabled, [disabled]):active {{
        transform: translateY(4px);
        box-shadow: 0 0 0 rgba(0,0,0,0.25);
    }}
    /* ---------- Knoppen in pop-ups (venster op pc, paneel op telefoon en tablet) ----------
       Pilvorm, grote vette tekst. Hoofdknop blauw, tweede actie blauwgroen,
       order stoppen oranje; annuleren, terug, nee en verwijderen blijven wit. */
    :is([role="dialog"], .st-key-venster_paneel) :is([data-testid^="stBaseButton-primary"], [data-testid^="stBaseButton-secondary"], [data-testid^="stBaseLinkButton-"]):not([data-testid="stFileUploader"] *, .st-key-venster_paneel_sluiten *) {{
        min-height: 60px;
        border-radius: 30px;
    }}
    :is([role="dialog"], .st-key-venster_paneel) :is([data-testid^="stBaseButton-primary"], [data-testid^="stBaseButton-secondary"], [data-testid^="stBaseLinkButton-"]):not([data-testid="stFileUploader"] *, .st-key-venster_paneel_sluiten *) p {{
        font-size: 22px;
        font-weight: 800;
    }}
    :is([role="dialog"], .st-key-venster_paneel) :is([data-testid^="stBaseButton-primary"], [data-testid^="stBaseButton-secondary"], [data-testid^="stBaseLinkButton-"]):not([data-testid="stFileUploader"] *, .st-key-venster_paneel_sluiten *):not(:disabled, [disabled]) {{
        box-shadow: 0 4px 10px rgba(0,0,0,0.25);
    }}
    :is([role="dialog"], .st-key-venster_paneel) :is([data-testid^="stBaseButton-primary"], [data-testid^="stBaseButton-secondary"], [data-testid^="stBaseLinkButton-"]):not([data-testid="stFileUploader"] *, .st-key-venster_paneel_sluiten *):not(:disabled, [disabled]):active {{
        box-shadow: none;
    }}
    :is([role="dialog"], .st-key-venster_paneel) [data-testid^="stBaseButton-primary"] {{
        background: #1257c0;
        border-color: #1257c0;
        color: #ffffff;
    }}
    :is([role="dialog"], .st-key-venster_paneel) :is([class*="st-key-mv_"] [data-testid="stBaseButton-secondary"],
        .st-key-groen_voorraad button, .st-key-oa_prio_opslaan button,
        .st-key-ap_regel_erbij button, .st-key-groen_mail a) {{
        background: #0b6f65;
        border-color: #0b6f65;
        color: #ffffff;
    }}
    :is([role="dialog"], .st-key-venster_paneel) :is([class*="st-key-knop_stop_"], [class*="st-key-stop_nee_"], .st-key-mv_stoppen) button {{
        background: #b85400;
        border-color: #b85400;
        color: #ffffff;
    }}
    :is([role="dialog"], .st-key-venster_paneel) :is([data-testid^="stBaseButton-primary"], :is([class*="st-key-mv_"] [data-testid="stBaseButton-secondary"],
        .st-key-groen_voorraad button, .st-key-oa_prio_opslaan button,
        .st-key-ap_regel_erbij button, .st-key-groen_mail a),
        :is([class*="st-key-knop_stop_"], [class*="st-key-stop_nee_"], .st-key-mv_stoppen) button):not(:disabled, [disabled]):hover {{
        filter: brightness(0.9);
        color: #ffffff;
    }}
    :is([role="dialog"], .st-key-venster_paneel) [data-testid^="stBaseButton-primary"]:disabled {{
        opacity: 0.6;
    }}
    /* Nog niet aan te tikken (niets gekozen): wel helemaal gekleurd, alleen bleker.
       !important, anders maakt Streamlit een uitgeschakelde knop wit. */
    .st-key-groen_voorraad button:disabled, .st-key-groen_mail a[disabled],
    .st-key-groen_mail a:disabled {{
        background: #0b6f65 !important;
        border-color: #0b6f65 !important;
        color: #ffffff !important;
        opacity: 0.6;
    }}

    /* ---------- Telefoon en kleine tablet (smaller dan 700 pixels) ---------- */
    @media (max-width: 700px) {{
        /* Witte balk bovenin, zodat het logo niet over de inhoud valt */
        [data-testid="stHeader"] {{
            background: rgba(255,255,255,0.95);
            border-bottom: 2px solid {ROOD};
        }}
        /* Titels kleiner, zodat ze op één regel passen */
        h1 {{
            font-size: 1.8rem !important;
        }}
        h2 {{
            font-size: 1.4rem !important;
        }}
        h3 {{
            font-size: 1.2rem !important;
        }}
        /* Logo op het inlogscherm kleiner */
        .st-key-inlog img {{
            max-width: 180px !important;
            height: auto !important;
        }}
        /* Minder witruimte aan de zijkanten */
        .block-container {{
            padding-left: 0.8rem !important;
            padding-right: 0.8rem !important;
        }}
    }}

    /* ---------- Telefoon en tablet (aanraakscherm) ---------- */
    @media (pointer: coarse) {{
        /* Achtergrond met een vaste hoogte, zodat hij niet verspringt als de pagina
           tijdens het laden langer wordt. */
        [data-testid="stAppViewContainer"] {{
            background:
                linear-gradient(rgba(255,255,255,{WITTE_WAAS}), rgba(255,255,255,{WITTE_WAAS})),
                linear-gradient(to top,
                    rgba({ROOD_RGB},{RODE_GLOED_ONDER}) 0%,
                    rgba({ROOD_RGB},{RODE_GLOED_BOVEN}) 70%,
                    rgba({ROOD_RGB},{RODE_GLOED_BOVEN}) 100%)
                    center top / 100% {ACHTERGROND_HOOGTE_MOBIEL} no-repeat,
                {ACHTERGROND_FOTO_MOBIEL},
                {ONDERKLEUR_MOBIEL};
        }}
    }}
    /* Een iPhone zoomt automatisch in als je tikt in een invoerveld met een
       letter kleiner dan 16 pixels; daardoor leek het scherm te verspringen. */
    @media (max-width: 700px), (pointer: coarse) {{
        input, textarea {{
            font-size: 16px !important;
        }}
    }}
    </style>
    """
)

# Grote, duidelijke letters en velden in alle pop-ups
st.html(VENSTER_STIJL)

# iPhone en iPad: niet automatisch inzoomen als je in een veld tikt.
# De zoekbalken (st_keyup) hebben een eigen, afgeschermde opmaak met een letter van
# 15 pixels; de regel hierboven kan daar niet bij. Zelf zoomen met twee vingers
# blijft op iPhone en iPad gewoon werken. Andere telefoons zoomen niet vanzelf in.
st.html(
    """
    <script>
    (function () {
        var ios = /iPhone|iPad|iPod/.test(navigator.userAgent)
            || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
        var meta = document.querySelector('meta[name="viewport"]');
        if (ios && meta && meta.content.indexOf("maximum-scale") === -1) {
            meta.content = meta.content + ", maximum-scale=1";
        }
    })();
    // Venster (st.dialog) in beeld houden. Op Streamlit Cloud groeit het kader van de app op
    // iPhone en iPad mee met de inhoud; een venster stond dan midden op de héle pagina (vaak
    // buiten beeld) en schoof mee als het langer of korter werd (bijv. Stop order, Ja/Nee).
    // Nu opent het in het zichtbare stuk, met de bovenkant op een vaste plek. Groeit het
    // kader niet mee (pc, gewone browser), dan gebeurt er niets.
    // Toetsenbord open (bijv. PO-nummer intikken): dan is het zichtbare stuk maar half zo hoog.
    // Die hoogte nemen we niet over (anders viel de helft van het venster weg zodra het
    // toetsenbord dichtging); als het toetsenbord dichtgaat, wordt het venster opnieuw geplaatst.
    (function () {
        if (window.__dgVensterInBeeld) return;
        window.__dgVensterInBeeld = true;
        var vasteHoogte = 0;
        function typt() {
            var a = document.activeElement;
            return !!a && (a.tagName === "INPUT" || a.tagName === "TEXTAREA" || a.isContentEditable);
        }
        function inBeeld(opnieuw) {
            var kader, ouder;
            try { kader = window.frameElement; ouder = window.parent; } catch (e) { return; }
            if (!kader || !ouder) return;
            var bezig = typt();
            if (!bezig || !vasteHoogte) vasteHoogte = ouder.innerHeight;
            if (bezig && opnieuw) return;  // tijdens typen niet verschuiven
            var schermHoogte = vasteHoogte;
            var vak = kader.getBoundingClientRect();
            if (vak.height <= schermHoogte + 50) return;
            document.querySelectorAll('[role="dialog"]').forEach(function (venster) {
                if (venster.dataset.dgInBeeld && !opnieuw) return;
                var laag = venster.parentElement;
                while (laag && laag !== document.body && getComputedStyle(laag).position !== "fixed") {
                    laag = laag.parentElement;
                }
                if (!laag || laag === document.body) return;
                venster.dataset.dgInBeeld = "1";
                laag.style.top = Math.max(0, Math.min(-vak.top, vak.height - schermHoogte)) + "px";
                laag.style.bottom = "auto";
                laag.style.height = schermHoogte + "px";
                venster.style.setProperty("margin", "16px auto", "important");
                venster.style.setProperty("max-height", (schermHoogte - 32) + "px", "important");
            });
        }
        new MutationObserver(function () { inBeeld(false); }).observe(document.body, { childList: true, subtree: true });
        var wacht = null;
        function later() {
            clearTimeout(wacht);
            wacht = setTimeout(function () { inBeeld(true); }, 300);
        }
        document.addEventListener("focusout", later, true);
        try {
            window.parent.addEventListener("resize", later);
            if (window.parent.visualViewport) window.parent.visualViewport.addEventListener("resize", later);
        } catch (e) {}
    })();
    // Velden "PO-nummer": op telefoon en tablet meteen het cijfertoetsenbord
    // (PO-nummers zijn alleen cijfers). Ook voor velden die later verschijnen (vensters).
    (function () {
        if (window.dgPoToetsenbord) return;
        window.dgPoToetsenbord = true;
        function zet() {
            document.querySelectorAll('input[aria-label="PO-nummer"]:not([inputmode])').forEach(function (v) {
                v.setAttribute("inputmode", "numeric");
                v.setAttribute("pattern", "[0-9]*");
            });
        }
        zet();
        new MutationObserver(zet).observe(document.body, { childList: true, subtree: true });
    })();
    // Beginscherm-icoon: het De Gier-logo in plaats van het Streamlit-logo.
    // Op Streamlit Cloud draait de app in een kader; Safari leest het icoon van de
    // buitenste pagina. Lukt dat niet (ander domein), dan gebeurt er niets.
    // Het plaatje wordt hier opgehaald en ingebakken (data-adres): iOS kan het adres
    // van de app op Streamlit Cloud zelf niet ophalen en toonde dan een zwarte "S".
    (function () {
        var docs = [document];
        try { if (window.top.document !== document) docs.push(window.top.document); } catch (e) {}
        if (docs.every(function (d) { return d.querySelector('link[data-dg-icoon]'); })) return;
        var adres = new URL("app/static/apple-touch-icon.png", document.baseURI).href;
        function zet(icoon) {
            docs.forEach(function (d) {
                if (d.querySelector('link[data-dg-icoon]')) return;
                d.querySelectorAll('link[rel="apple-touch-icon"], link[rel="apple-touch-icon-precomposed"]')
                    .forEach(function (l) { l.remove(); });
                var l = d.createElement("link");
                l.rel = "apple-touch-icon";
                l.href = icoon;
                l.setAttribute("data-dg-icoon", "1");
                d.head.appendChild(l);
            });
        }
        fetch(adres).then(function (r) {
            if (!r.ok) throw new Error(r.status);
            return r.blob();
        }).then(function (b) {
            var lezer = new FileReader();
            lezer.onload = function () { zet(lezer.result); };
            lezer.readAsDataURL(b);
        }).catch(function () { zet(adres); });
    })();
    // Tegel voor Android en Windows (app installeren): die lezen naam en plaatjes uit het
    // manifest. Dat van Streamlit wordt vervangen, ook in de buitenste pagina als dat mag.
    (function () {
        var docs = [document];
        try { if (window.top.document !== document) docs.push(window.top.document); } catch (e) {}
        var adres = new URL("app/static/manifest.json", document.baseURI).href;
        docs.forEach(function (d) {
            if (d.querySelector('link[data-dg-manifest]')) return;
            d.querySelectorAll('link[rel="manifest"]').forEach(function (l) { l.remove(); });
            var l = d.createElement("link");
            l.rel = "manifest";
            l.crossOrigin = "use-credentials";
            l.href = adres;
            l.setAttribute("data-dg-manifest", "1");
            d.head.appendChild(l);
        });
    })();
    </script>
    """,
    unsafe_allow_javascript=True,
)

COOKIE_NAAM = "pp_inlog"
DAGEN_ONTHOUDEN = 30

# Het inlog-cookie lezen we met st.context.cookies; het cookie-onderdeel gebruiken we
# alleen om het cookie te bewaren of te wissen. Zonder deze regel haalt het onderdeel
# bij het openen eerst alle cookies op en start het de pagina daarna nog een keer
# (het dashboard werd dan twee keer opgebouwd).
if "cookies" not in st.session_state:
    st.session_state["cookies"] = dict(st.context.cookies)
cookies = CookieController(key="cookies")

if "supabase" not in st.session_state:
    st.session_state.supabase = create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"],
        # Niet stil op de achtergrond verversen: dan krijgt het cookie het nieuwe
        # token niet mee en is de gebruiker na een herstart (telefoon) uitgelogd.
        # Het verversen gebeurt in inlog_bijhouden (utils/inlog.py).
        options=ClientOptions(auto_refresh_token=False),
    )
supabase = st.session_state.supabase


@st.cache_resource
def token_ketting():
    """Gedeeld door alle tabbladen: welk verversingstoken al gebruikt is (utils/inlog.py)."""
    return TokenKetting()


if "gebruiker" not in st.session_state:
    st.session_state.gebruiker = None
if "uitgelogd" not in st.session_state:
    st.session_state.uitgelogd = False
if "nieuw_token" not in st.session_state:
    st.session_state.nieuw_token = None
if "cookie_geprobeerd" not in st.session_state:
    st.session_state.cookie_geprobeerd = False
if "onthouden" not in st.session_state:
    st.session_state.onthouden = False
if "cookie_token" not in st.session_state:
    st.session_state.cookie_token = None

COOKIE_WACHT_SECONDEN = 5


@st.fragment(run_every=1)
def _wacht_op_cookie():
    """Geeft het cookie-onderdeel geen antwoord, dan na een paar seconden het inlogscherm."""
    if time.time() - st.session_state.cookie_wacht_start > COOKIE_WACHT_SECONDEN:
        st.session_state.cookie_geprobeerd = True
        st.rerun()


def lees_cookie_in_browser():
    """Lees het inlog-cookie via het cookie-onderdeel in de browser.

    Streamlit Community Cloud haalt cookies weg voordat ze bij de app komen, dus daar is
    st.context.cookies leeg. Het onderdeel leest het cookie in de browser en start de
    pagina opnieuw zodra het antwoord er is; tot dan tonen we alleen een korte melding
    (zo bouwt geen pagina twee keer op).
    """
    with st.container(key="cookie_lees"):
        gelezen = _cookie_controller(method="getAll", key="cookie_lezen", default=None)
    if gelezen is None:
        st.session_state.setdefault("cookie_wacht_start", time.time())
        st.caption("Inloggen...")
        _wacht_op_cookie()
        st.stop()
    return (gelezen or {}).get(COOKIE_NAAM)


# Automatisch inloggen met een onthouden inlog
if (
    st.session_state.gebruiker is None
    and not st.session_state.uitgelogd
    and not st.session_state.cookie_geprobeerd
):
    token = st.context.cookies.get(COOKIE_NAAM) or lees_cookie_in_browser()
    st.session_state.cookie_geprobeerd = True
    if token:
        try:
            # Heeft een ander tabblad dit token al gebruikt, dan nemen we diens sessie over
            sessie = geldige_sessie(supabase, token, token_ketting())
            st.session_state.gebruiker = sessie.user.email
            st.session_state.onthouden = True
            st.session_state.cookie_token = token
            if sessie.refresh_token != token:
                st.session_state.nieuw_token = sessie.refresh_token
        except Exception:
            pass


def uitloggen():
    try:
        supabase.auth.sign_out({"scope": "local"})
    except Exception:
        pass
    st.session_state.gebruiker = None
    st.session_state.uitgelogd = True
    st.session_state.cookie_token = None
    st.session_state.nieuw_token = None
    st.session_state.pop("cookie_verloopt", None)
    # Voorstel van Levertijd berekenen: niet voor de volgende die in deze browser inlogt
    st.session_state.pop("lt_orders", None)
    st.session_state.pop("lt_resultaat", None)
    st.rerun()


def inlogscherm():
    links, midden, rechts = st.columns([1, 1, 1])
    with midden:
        with st.container(key="inlog"):
            if heeft_logo:
                st.image(LOGO, width=260)
            st.title("Productieplanning")
            with st.form("inloggen"):
                naam = st.text_input(
                    "Naam (voor @degierdrivesystems.com)",
                    placeholder="voornaam.achternaam",
                    autocomplete="username",
                )
                wachtwoord = st.text_input(
                    "Wachtwoord", type="password", autocomplete="current-password"
                )
                onthouden = st.checkbox("Ingelogd blijven", value=True)
                knop = st.form_submit_button("Inloggen", type="primary")
            if knop:
                gelukt = False
                naam = naam.strip()
                email = naam if "@" in naam else f"{naam}@degierdrivesystems.com"
                try:
                    resultaat = supabase.auth.sign_in_with_password(
                        {"email": email, "password": wachtwoord}
                    )
                    st.session_state.gebruiker = resultaat.user.email
                    st.session_state.uitgelogd = False
                    st.session_state.onthouden = onthouden
                    if onthouden:
                        st.session_state.nieuw_token = resultaat.session.refresh_token
                    gelukt = True
                except Exception:
                    st.error("Inloggen mislukt. Controleer je e-mail en wachtwoord.")
                if gelukt:
                    st.rerun()


if st.session_state.gebruiker is None:
    if st.session_state.uitgelogd:
        try:
            with st.container(key="cookie_vak"):
                cookies.remove(COOKIE_NAAM)
        except Exception:
            pass
    inlogscherm()
    st.stop()

# Sessie op tijd verversen en het nieuwe token in het cookie zetten
inlog_bijhouden(supabase, st.session_state, token_ketting())

# Is deze gebruiker de beheerder?
st.session_state.is_beheerder = (
    st.session_state.gebruiker.lower() == st.secrets["BEHEERDER_EMAIL"].lower()
)

# Finance: alleen voor de beheerder en de e-mailadressen in FINANCE_EMAILS (secrets).
# Dezelfde adressen staan in sql/finance_gegevens.sql (Row Level Security).
st.session_state.heeft_finance_toegang = heeft_toegang(
    st.session_state.gebruiker,
    st.secrets["BEHEERDER_EMAIL"],
    st.secrets.get("FINANCE_EMAILS", []),
)

# Gereedschapskosten: de beheerder en de adressen in GEREEDSCAP_KOSTEN_EMAILS (secrets).
# Dezelfde adressen staan in sql/2026-12-gereedschap-kosten.sql (Row Level Security).
st.session_state.heeft_kosten_toegang = heeft_toegang(
    st.session_state.gebruiker,
    st.secrets["BEHEERDER_EMAIL"],
    st.secrets.get("GEREEDSCAP_KOSTEN_EMAILS", []),
)

# Menu: hoofdkopjes met de pagina's eronder (namen en volgorde in utils/menu.py).
# De beheerder ziet alles. Anderen zien alleen de pagina's die de beheerder aan hen toewees
# (pagina Gebruikers); Finance en Gereedschapskosten vragen daarnaast hun eigen toegang.
if st.session_state.is_beheerder:
    toegewezen = None
else:
    toegewezen, toegang_fout = gebruikers.eigen_paginas(st.session_state.gebruiker)
    if toegang_fout:
        st.error("Je rechten konden niet worden opgehaald. Probeer het later opnieuw.")

# Orders stoppen (nodig voor het meetrapport): beheerder altijd, anderen alleen met het vinkje
st.session_state.mag_stoppen = st.session_state.is_beheerder or gebruikers.eigen_mag_stoppen(
    st.session_state.gebruiker
)

# Bakken, pallets en bundels plaatsen op het Dashboard: beheerder altijd, anderen alleen met het vinkje
st.session_state.mag_plaatsen = st.session_state.is_beheerder or gebruikers.eigen_mag_plaatsen(
    st.session_state.gebruiker
)

# Bakken herplaatsen en status herstellen (Dashboard): beheerder altijd, anderen alleen met het vinkje
for _recht in gebruikers.HERSTEL_RECHTEN:
    st.session_state[_recht] = st.session_state.is_beheerder or gebruikers.eigen_mag_herstellen(
        st.session_state.gebruiker, _recht
    )

# Vinkjes op de assemblageplanning: beheerder altijd, anderen alleen met het vinkje
st.session_state.mag_assemblage = st.session_state.is_beheerder or gebruikers.eigen_mag_assemblage(
    st.session_state.gebruiker
)

# Orders volgen: beheerder altijd, anderen alleen met het vinkje
st.session_state.mag_volgen = st.session_state.is_beheerder or gebruikers.eigen_mag_volgen(
    st.session_state.gebruiker
)

# Klanten uitnodigen: beheerder altijd, anderen alleen met het vinkje
st.session_state.mag_klanten = st.session_state.is_beheerder or gebruikers.eigen_mag_klanten(
    st.session_state.gebruiker
)

indeling = menu_indeling(
    st.session_state.is_beheerder,
    st.session_state.heeft_finance_toegang,
    st.session_state.heeft_kosten_toegang,
    toegewezen,
    st.session_state.mag_klanten,
)
if not indeling:
    st.warning("Je hebt nog geen toegang tot pagina's. Vraag de beheerder om pagina's aan je toe te wijzen.")
    with st.sidebar:
        st.write(f"Ingelogd als {st.session_state.gebruiker}")
        if st.button("Uitloggen"):
            uitloggen()
    st.stop()

startpagina = kies_startpagina(indeling)
# Welke pagina's deze gebruiker mag openen (het Dashboard toont alleen knoppen naar deze pagina's)
st.session_state.zichtbare_paginas = {b for bestanden in indeling.values() for b in bestanden}
menu_kopjes = {
    kopje: [
        st.Page(bestand, title=titel_van(bestand), default=(bestand == startpagina))
        for bestand in bestanden
    ]
    for kopje, bestanden in indeling.items()
}

menu = st.navigation(menu_kopjes, expanded=True)  # alle pagina's tonen, geen "View more"

with st.sidebar:
    st.divider()

    # Alleen voor de beheerder: alles wat onthouden is vergeten en vers ophalen.
    # Nodig na een wijziging die je direct in Supabase hebt gedaan (niet via de app).
    if st.session_state.is_beheerder:
        if st.button("Gegevens verversen", width="stretch"):
            st.cache_data.clear()
            st.rerun()

    st.write(f"Ingelogd als {st.session_state.gebruiker}")
    if st.button("Uitloggen"):
        uitloggen()

    # Inlog onthouden in de browser. Het cookie-onderdeel staat onderin de zijbalk
    # (verborgen), zodat het de pagina nooit laat verspringen.
    # Het onderdeel blijft bij elke klik staan (met dezelfde gegevens, dus zonder opnieuw
    # te laden) tot er een nieuw token is. Voorheen stond het er maar één klik: laadde het
    # niet op tijd (telefoon/tablet, snel wisselen van tabblad), dan bleef een al gebruikt
    # token in het cookie staan en was de gebruiker bij de volgende sessie uitgelogd.
    if st.session_state.nieuw_token:
        st.session_state.cookie_token = st.session_state.nieuw_token
        st.session_state.cookie_verloopt = datetime.now() + timedelta(days=DAGEN_ONTHOUDEN)
        st.session_state.nieuw_token = None
    if st.session_state.onthouden and st.session_state.get("cookie_verloopt"):
        try:
            with st.container(key="cookie_vak"):
                cookies.set(
                    COOKIE_NAAM,
                    st.session_state.cookie_token,
                    expires=st.session_state.cookie_verloopt,
                    max_age=DAGEN_ONTHOUDEN * 24 * 60 * 60,
                )
        except Exception:
            pass

# Stopwatch: tijd vóór de pagina (inloggen, opmaak, menu)
START_PAGINA = time.perf_counter()

menu.run()

# Stopwatch: alleen zichtbaar voor de beheerder, onderin de zijbalk
if st.session_state.is_beheerder:
    eind = time.perf_counter()
    # Teller: hoe vaak is de pagina opgebouwd in deze sessie (voor het zoeken naar knipperen)
    st.session_state.aantal_runs = st.session_state.get("aantal_runs", 0) + 1
    with st.sidebar:
        st.caption(
            f"⏱️ Server: {eind - START_KLIK:.2f} sec "
            f"(opstart {START_PAGINA - START_KLIK:.2f} + pagina {eind - START_PAGINA:.2f}) "
            f"· keer opgebouwd: {st.session_state.aantal_runs}"
        )