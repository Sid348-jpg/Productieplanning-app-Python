"""
Nieuwe standaard-opmaak (eerst voor de pagina's onder Verspaning): lichtgrijze
achtergrond zonder foto, witte kaarten met ronde hoeken, machinetekeningen met
signaallamp, pillen en blokjes. Zelfde stijl als het Dashboard en Wekelijks onderhoud.

Gebruik: kaart_stijl.pagina_stijl() bovenaan de pagina, daarna de HTML-hulpjes
hieronder in st.html. Een aanklikbare tegel: klik_tegel() (Streamlit-container met
een onzichtbare knop over de hele tegel).
"""

import html

import streamlit as st

from components.machine_tekening import tekening_img

ACHTERGROND = "#f4f5f7"
INKT = "#212121"
ROOD = "#D0323A"
GROEN = "#2e9e4f"
ORANJE = "#f08c00"
DONKERBLAUW = "#0b2f6b"  # order gestopt (donkerder dan het blauw van onderhoud)
GRIJS = "#9aa2ab"
RAND = "#dddddd"

CSS = f"""
<style>
/* Achtergrond zonder foto: rustig lichtgrijs (ook op telefoon en tablet) */
[data-testid="stAppViewContainer"] {{ background: {ACHTERGROND} !important; }}
@media (pointer: coarse) {{
    [data-testid="stAppViewContainer"] {{ background: {ACHTERGROND} !important; }}
}}
.ks-kaart {{ background:#fff; border:2px solid {RAND}; border-radius:16px; padding:14px 16px;
    margin-bottom:14px; box-sizing:border-box; }}
.ks-kaartkop {{ display:flex; gap:14px; align-items:center; margin-bottom:10px; }}
.ks-plaatje {{ width:110px; flex:none; }}
.ks-plaatje.klein {{ width:84px; }}
.ks-titel {{ font-size:18px; font-weight:700; color:{INKT}; line-height:1.25; }}
.ks-sub {{ font-size:13px; color:#666; }}
.ks-groot {{ font-size:30px; font-weight:800; line-height:1.2; }}
.ks-raster {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(300px,1fr)); gap:14px; }}
.ks-raster .ks-kaart {{ margin-bottom:0; }}
.ks-raster.smal {{ grid-template-columns:repeat(auto-fill,minmax(220px,1fr)); }}
.ks-legenda {{ display:flex; flex-wrap:wrap; gap:14px; font-size:13px; color:#444; margin:4px 0 8px; }}
.ks-legenda span::before {{ content:''; display:inline-block; width:10px; height:10px;
    border-radius:50%; margin-right:6px; background:var(--k); border:1px solid {INKT}; }}
.ks-badge {{ display:inline-block; margin-top:6px; font-size:12px; font-weight:700;
    padding:2px 10px; border-radius:999px; }}
.ks-pil {{ display:inline-block; font-size:12px; font-weight:600; line-height:22px; padding:0 10px;
    border-radius:999px; white-space:nowrap; }}
.ks-chips {{ display:flex; gap:6px; flex-wrap:wrap; margin-top:8px; }}
.ks-chip {{ font-size:12px; padding:3px 10px; border-radius:999px; background:#f1f2f4; color:#333; }}
.ks-chip.nu {{ background:#fff3cd; color:#664d03; }}
.ks-chip.oranje {{ background:#fdecd8; color:#9a4d00; font-weight:600; }}
.ks-chip.rood, .ks-badge.rood {{ background:{ROOD}; color:#fff; }}
.ks-badge.groen {{ background:#e3f4e8; color:#1e6b35; }}
.ks-wk {{ display:grid; grid-template-columns:86px 1fr 112px; align-items:center; gap:8px;
    margin:7px 0; font-size:13px; }}
.ks-wk span {{ white-space:nowrap; }}
.ks-wk .nu {{ font-weight:700; color:{ROOD}; }}
.ks-wk .tekst {{ text-align:right; color:#444; }}
.ks-bak {{ height:12px; background:#eef0f3; border-radius:999px; overflow:hidden; border:1px solid #dfe2e6; }}
.ks-vul {{ height:100%; border-radius:999px; }}
.ks-stil {{ background:repeating-linear-gradient(45deg,#e4e6ea 0 6px,#f1f2f4 6px 12px); width:100%; }}
.ks-tegel {{ background:#fff; border:1px solid #e3e5e8; border-left:6px solid #d6d8dc; border-radius:12px;
    padding:10px 12px; margin:8px 0; box-sizing:border-box; }}
.ks-tegel.gereed {{ opacity:.55; }}
.ks-tegel.gereed .ks-art {{ text-decoration:line-through; }}
.ks-tegelkop {{ display:flex; justify-content:space-between; gap:10px; align-items:flex-start; }}
.ks-art {{ font-size:16px; font-weight:700; color:{INKT}; }}
.ks-pillen {{ display:flex; gap:6px; flex-wrap:wrap; justify-content:flex-end; }}
.ks-scores {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:8px; margin-top:10px; }}
.ks-score {{ background:#f4f5f7; border-radius:10px; padding:8px 10px; text-align:center; }}
.ks-score .pct {{ font-size:20px; font-weight:800; line-height:1.2; }}
.ks-tegels {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; margin:8px 0 6px; }}
.ks-tegels.drie {{ grid-template-columns:repeat(3,minmax(0,1fr)); }}
.ks-teller {{ background:#fff; border:2px solid {RAND}; border-radius:16px; padding:12px 14px; }}
.ks-stapnr {{ width:32px; height:32px; border-radius:50%; background:{ROOD}; color:#fff; font-weight:800;
    display:flex; align-items:center; justify-content:center; border:1.5px solid {INKT}; flex:none; }}
.ks-stip {{ width:16px; height:16px; border-radius:50%; border:1.5px solid {INKT}; flex:none; }}
.ks-blokjes {{ display:flex; gap:3px; justify-content:center; margin-top:6px; }}
.ks-blokjes span {{ width:15px; height:15px; border-radius:4px; border:1px solid rgba(0,0,0,.08); }}
.ks-midden {{ text-align:center; }}
.ks-midden .ks-plaatje {{ width:120px; margin:0 auto 6px; }}
.bm-kaart {{ padding:10px 12px; }}
.bm-naam {{ font-size:15px; }}
.bm-plaats {{ font-weight:400; white-space:nowrap; }}
.bm-rij {{ display:flex; align-items:center; gap:8px; margin-top:6px; }}
.bm-plaatje {{ width:64px; flex:none; }}
.bm-plaatje img {{ width:100%; height:auto; }}
.bm-cijfer {{ flex:1; min-width:0; }}
.bm-pct {{ font-size:22px; }}
.bm-kaart .ks-blokjes {{ gap:2px; justify-content:flex-start; margin-top:2px; }}
.bm-kaart .ks-blokjes span {{ flex:1; width:auto; height:9px; border-radius:2px; }}
.bm-uren {{ margin-top:4px; font-size:12px; white-space:nowrap; }}
.ks-raster.bm {{ grid-template-columns:repeat(auto-fill,minmax(170px,1fr)); gap:10px; }}
.bm3-uitleg {{ margin:4px 0 10px; font-size:13px; color:#333; }}
.bm3-uitleg div {{ display:flex; gap:8px; align-items:baseline; margin:3px 0; }}
.bm3-uitleg i {{ width:10px; height:10px; border-radius:50%; flex:none; border:1px solid {INKT}; }}
.bm3-meters {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:6px; margin-top:6px; }}
.bm3-meter {{ text-align:center; }}
.bm3-meter img {{ width:100%; height:auto; }}
.bm3-meter .naam {{ font-weight:700; font-size:11.5px; white-space:nowrap; letter-spacing:-.3px; }}
.bm3-meter .ks-sub {{ font-size:10.5px; line-height:1.2; }}
.bm3-kp {{ margin:4px 0; }}
.bm3-kop {{ display:flex; justify-content:space-between; align-items:baseline; gap:4px; }}
.bm3-kop b {{ font-size:14px; }}
.bm3-uren {{ font-size:11px; color:#555; white-space:nowrap; }}
.bm3 .bm-plaatje {{ width:40px; }}
.bm3-achter {{ margin-top:6px; font-size:11px; font-weight:600; color:#8a1c22; background:#fbeaea; border-radius:6px; padding:2px 6px; }}
.ks-kv {{ display:grid; grid-template-columns:auto 1fr; gap:4px 14px; font-size:14px; }}
.ks-kv span {{ color:#666; }}
.ks-blok {{ background:#f4f5f7; border-radius:12px; padding:10px 14px; }}
.ks-bloktitel {{ font-weight:700; margin-bottom:6px; color:{ROOD}; }}
@media (max-width:640px) {{
    .ks-tegels, .ks-tegels.drie, .ks-scores {{ grid-template-columns:repeat(2,minmax(0,1fr)); }}
    .ks-wk {{ grid-template-columns:72px 1fr 100px; }}
    .ks-raster {{ grid-template-columns:1fr; }}
    .ks-raster.bm {{ grid-template-columns:1fr 1fr; }}
    .bm-plaatje {{ width:52px; }}
}}

/* Streamlit-containers als witte kaart (sleutel begint met ks_kaart) */
[class*="st-key-ks_kaart"] {{ background:#fff; border:2px solid {RAND}; border-radius:16px;
    padding:14px 16px; box-sizing:border-box; margin-bottom:14px; }}
/* Kaart met een lijst tegels: geen extra ruimte tussen de tegels (die hebben zelf marge) */
[class*="st-key-ks_kaart_m_"], [class*="st-key-ks_kaart_gt_bm_"] {{ gap:0 !important; }}
/* Getallen (st.metric) als grijs blokje */
[class*="st-key-ks_kaart"] [data-testid="stMetric"] {{ background:#f4f5f7; border-radius:10px; padding:8px 12px; }}
/* Aanklikbare tegel: de knop ligt onzichtbaar over de hele tegel */
[class*="st-key-ks_klik_"] {{ position:relative; gap:0 !important; }}
[class*="st-key-ks_knop_"] {{ position:absolute !important; inset:0; z-index:3; margin:0 !important;
    width:100% !important; height:100% !important; }}
[class*="st-key-ks_knop_"] div, [class*="st-key-ks_knop_"] button {{ width:100% !important;
    height:100% !important; max-width:none !important; }}
[class*="st-key-ks_knop_"] button {{ min-height:0; opacity:0; cursor:pointer; border:none; padding:0; }}
[class*="st-key-ks_klik_"]:hover .ks-tegel {{ box-shadow:0 3px 10px rgba(0,0,0,.12); }}

/* Tabbladen als ronde knoppen; het gekozen tabblad wit met rode tekst */
.stTabs [role="tablist"] {{ gap:6px; background:#e9ebef; padding:5px; border-radius:999px;
    width:max-content; max-width:100%; overflow-x:auto; border:none !important; box-shadow:none !important; }}
.stTabs [data-testid="stTab"] {{ padding:6px 16px; border-radius:999px; height:auto; }}
.stTabs [data-testid="stTab"] p {{ font-weight:600; color:#555; }}
.stTabs [data-testid="stTab"][aria-selected="true"] {{ background:#fff; box-shadow:0 1px 4px rgba(0,0,0,.12); }}
.stTabs [data-testid="stTab"][aria-selected="true"] p {{ color:{ROOD}; }}
.stTabs .react-aria-SelectionIndicator {{ display:none; }}
</style>
"""


def _alleen_ks(css):
    """Alleen de regels voor .ks-onderdelen (zonder achtergrond van de pagina), voor in een venster."""
    binnen = css.split("<style>")[1].split("</style>")[0]
    return "<style>" + "".join(r.strip() + "}" for r in binnen.split("}") if r.strip().startswith(".ks-")) + "</style>"


TEGEL_CSS = _alleen_ks(CSS)


def pagina_stijl():
    """De opmaak van de nieuwe stijl op deze pagina zetten (neemt geen ruimte in)."""
    st.html(CSS)


def e(tekst):
    """Tekst veilig in HTML."""
    return html.escape("" if tekst is None else str(tekst))


def getal(waarde, decimalen=1):
    """Getal met komma, bijv. 12,5 (duizendtallen met een punt)."""
    if waarde is None:
        return "-"
    tekst = f"{waarde:,.{decimalen}f}"
    return tekst.replace(",", "X").replace(".", ",").replace("X", ".")


def legenda(items):
    """Uitleg van de kleuren: [(kleur, tekst), ...]."""
    return "<div class='ks-legenda'>" + "".join(
        f"<span style='--k:{k}'>{e(t)}</span>" for k, t in items
    ) + "</div>"


def pil(tekst, achter, voor):
    return f"<span class='ks-pil' style='background:{achter};color:{voor}'>{e(tekst)}</span>"


def chip(tekst, soort=""):
    """Blokje met tekst; soort: '' (grijs), 'nu' (geel), 'oranje' of 'rood'. tekst is al veilige HTML."""
    return f"<span class='ks-chip {soort}'>{tekst}</span>"


def kaartkop(titel, sub="", plaatje="", klein=False, extra=""):
    """Kop van een kaart: tekening links, titel en onderschrift rechts."""
    beeld = f"<div class='ks-plaatje{' klein' if klein else ''}'>{plaatje}</div>" if plaatje else ""
    return (f"<div class='ks-kaartkop'>{beeld}<div><div class='ks-titel'>{e(titel)}</div>"
            f"<div class='ks-sub'>{sub}</div>{extra}</div></div>")


def machine_plaatje(soort, kleur):
    return tekening_img(soort, kleur)


def week_balk(week, uren, pct, kleur, nu=False, stil=False):
    """Eén regel met een balk die zich vult tot de bezetting (pct)."""
    label = f"<span class='{'nu' if nu else ''}'>{e(week)}</span>"
    if stil:
        return (f"<div class='ks-wk'>{label}<div class='ks-bak'><div class='ks-vul ks-stil'></div></div>"
                "<span class='tekst'>🔧 machine stil</span></div>")
    breedte = max(0, min(pct or 0, 100))
    tekst = f"{getal(uren)} u" + (f" · <b style='color:{kleur}'>{pct:.0f}%</b>" if pct is not None else "")
    return (f"<div class='ks-wk'>{label}<div class='ks-bak'><div class='ks-vul' "
            f"style='width:{breedte:.0f}%;background:{kleur}'></div></div>"
            f"<span class='tekst'>{tekst}</span></div>")


def blokjes(pct, kleur, aantal=10):
    """10 blokjes van 10%; het aantal gekleurde blokjes hoort bij het percentage."""
    gevuld = int(min(pct, 100) / (100 / aantal) + 0.5)
    return "<div class='ks-blokjes'>" + "".join(
        f"<span style='background:{kleur if i < gevuld else '#e5e7eb'}'></span>" for i in range(aantal)
    ) + "</div>"


def klik_tegel(sleutel, tegel_html):
    """Tegel (HTML) met een onzichtbare knop eroverheen. Geeft True bij een tik."""
    with st.container(key=f"ks_klik_{sleutel}"):
        st.html(tegel_html)
        return st.button("Openen", key=f"ks_knop_{sleutel}")
