"""
Klantenapp: gegevens lezen en de orderkaarten opbouwen. Zonder Streamlit, zodat het te testen is.

db is altijd de verbinding van de ingelogde klant (publishable key). Row Level Security in de database
bepaalt wat de klant ziet; hier staat daarom bewust geen filter op klantnaam.
"""
import base64
import datetime as dt
import html
import json
import re
from zoneinfo import ZoneInfo

ALLE = "Alle"
STATUSSEN = ["Gepland", "In productie", "Gereed", "Verzonden"]
MIN_WACHTWOORD = 8
TIJDELIJK = "tijdelijk_wachtwoord"  # gezet bij het uitnodigen (utils/klant_toegang.py)
STANDAARD_RAL = "5009"
# Schermkleur (benadering) per RAL-nummer; staat een kleur er niet bij, dan gewone tekst
RAL_KLEUR = {"1007": "#E79C00", "2008": "#ED6B21", "3002": "#9B2423", "3028": "#CC2C24", "5009": "#215F78",
             "7038": "#B0B0A9", "7045": "#8F9695", "9005": "#0A0A0D", "9016": "#F1F0EA"}
BLOK = 1000  # Supabase geeft hooguit 1000 regels per keer

CSS = """
<style>
.stApp, .stApp p, .stApp label, .stApp h1, .stApp button, .stApp input {
    font-family:'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; }
[data-testid="stAppViewContainer"] { background:#f4f5f7; }
[data-testid="stHeader"] { background:transparent; }
.block-container { max-width:900px; padding-top:3rem; }
.stApp h1 { font-size:1.8rem; padding:0; }
.st-key-kop { background:#fff; border-bottom:3px solid #D0323A; border-radius:8px 8px 0 0; padding:12px 20px; }
.st-key-smal { max-width:420px; margin:0 auto; }
.st-key-smal [data-testid="stForm"] { background:#fff; }
/* Tijdens het herladen niet vaag worden (dat ziet eruit als knipperen) */
[data-stale="true"] { opacity:1 !important; transition:none !important; }
/* Een iPhone zoomt in bij een invoerveld met een letter kleiner dan 16 pixels */
@media (max-width:700px), (pointer:coarse) {
    input { font-size:16px !important; }
    .block-container { padding-left:.8rem; padding-right:.8rem; }
    .st-key-kop { padding:10px 12px; flex-wrap:nowrap !important; }
}
.ka-order { background:#fff; border:1px solid #ddd; border-radius:8px; padding:16px; margin-bottom:12px;
    color:#212121; }
.ka-project { display:flex; justify-content:space-between; gap:12px; flex-wrap:wrap; font-size:18px;
    border-bottom:2px solid #D0323A; padding-bottom:8px; }
.ka-project span { font-size:14px; color:#5f6368; }
.ka-product { padding-top:14px; }
.ka-product + .ka-product { border-top:1px solid #ddd; margin-top:14px; }
.ka-kop { display:flex; justify-content:space-between; gap:12px; flex-wrap:wrap; }
.ka-pil { border-radius:99px; padding:2px 12px; font-size:14px; font-weight:600; height:fit-content; }
.ka-s0 { background:#e6e8eb; } .ka-s1 { background:#dbe9fb; color:#174a85; }
.ka-s2 { background:#dff3e4; color:#14532d; } .ka-s3 { background:#212121; color:#fff; }
.ka-order dl { display:grid; grid-template-columns:repeat(auto-fit,minmax(130px,1fr)); gap:8px 16px;
    margin:12px 0 !important; padding:0 !important; }
.ka-order dt { font-size:12px; color:#5f6368; font-weight:400; margin:0 !important; padding:0 !important; }
.ka-order dd { margin:0 !important; padding:0 !important; font-weight:600; overflow-wrap:anywhere; }
.ka-ral { font-weight:700; }
.ka-ral.ka-licht { background:#212121; border-radius:4px; padding:1px 8px; }
.ka-lijn { display:flex; gap:6px; }
.ka-lijn span { flex:1; font-size:12px; color:#5f6368; border-top:5px solid #ddd; padding-top:4px; }
.ka-lijn .aan { border-color:#D0323A; color:#212121; }
.ka-contact { font-size:14px; color:#5f6368; overflow-wrap:anywhere; }
.ka-contact b { color:#212121; } .ka-contact a { color:#D0323A; }
</style>
"""

# De tegel op het beginscherm (Apple) en bij installeren (Android, Windows), in plaats van die van Streamlit.
# Op Streamlit Cloud draait de app in een kader: daarom ook in de buitenste pagina, als dat mag. Het
# Apple-plaatje wordt ingebakken, want iOS kan het adres op Streamlit Cloud zelf niet ophalen (zie app.py).
TEGEL_JS = """
<script>
(function () {
    var docs = [document];
    try { if (window.top.document !== document) docs.push(window.top.document); } catch (e) {}
    function zet(rel, adres) {
        docs.forEach(function (d) {
            d.querySelectorAll('link[rel="' + rel + '"], link[rel="' + rel + '-precomposed"]')
                .forEach(function (l) { l.remove(); });
            var l = d.createElement("link");
            l.rel = rel;
            if (rel === "manifest") l.crossOrigin = "use-credentials";
            l.href = adres;
            l.setAttribute("data-dg-tegel", "1");
            d.head.appendChild(l);
        });
    }
    if (docs.every(function (d) { return d.querySelector("link[data-dg-tegel]"); })) return;
    zet("manifest", new URL("app/static/manifest.json", document.baseURI).href);
    zet("apple-touch-icon", "data:image/png;base64,APPLE_TEGEL");
})();
</script>
"""


def tegel_html(plaatje):
    """Het script voor de tegel, met het Apple-plaatje (bytes) erin."""
    return TEGEL_JS.replace("APPLE_TEGEL", base64.b64encode(plaatje).decode())


def is_geheime_sleutel(sleutel):
    """Is dit de servicesleutel? Die slaat alle afscherming over en mag nooit in deze app."""
    if sleutel.startswith("sb_secret_"):
        return True
    delen = sleutel.split(".")
    if len(delen) != 3:
        return False
    try:
        inhoud = json.loads(base64.urlsafe_b64decode(delen[1] + "=" * (-len(delen[1]) % 4)))
        return inhoud.get("role") != "anon"
    except ValueError:
        return True


def wachtwoord_fout(nieuw, herhaal, tijdelijk):
    """De naam van de fouttekst, of None als het wachtwoord goed is."""
    if len(nieuw) < MIN_WACHTWOORD:
        return "te_kort"
    if nieuw != herhaal:
        return "ongelijk"
    return "zelfde" if nieuw == tijdelijk else None


def haal_koppeling(db, user_id):
    """De actieve koppeling van deze klant, of None: nooit gekoppeld of ingetrokken."""
    rijen = db.table("klant_gebruikers").select("klant, actief").eq("user_id", user_id).execute().data or []
    return rijen[0] if rijen and rijen[0]["actief"] else None


def haal_orders(db):
    velden = ("productienummer, artikelnummer, project, omschrijving, aantal, leverdatum, status, "
              "verzonden_op, bijgewerkt, potmeter, tandwielset, hoofdproduct")
    rijen = []
    while True:
        deel = (db.table("klant_orders").select(velden).order("productienummer").order("artikelnummer")
                .range(len(rijen), len(rijen) + BLOK - 1).execute().data or [])
        rijen += deel
        if len(deel) < BLOK:
            return rijen


def haal_contact(db, user_id):
    """De verkoper die deze klant uitnodigde. Nog niets ingevuld: alleen het e-mailadres."""
    rijen = db.table("klant_gebruikers").select("uitgenodigd_door").eq("user_id", user_id).execute().data or []
    if not rijen:
        return None
    email = rijen[0]["uitgenodigd_door"]
    verkoper = db.table("verkopers").select("naam, telefoon").eq("email", email).execute().data or []
    return {"email": email, **(verkoper[0] if verkoper else {})}


def kies_orders(orders, zoek, status):
    """Gefilterd; eerst wat nog moet komen op leverdatum (onbekend achteraan), dan wat verzonden is."""
    woorden = str(zoek or "").lower().split()
    uit = []
    for o in orders:
        tekst = " ".join(str(o.get(v) or "") for v in
                         ("productienummer", "artikelnummer", "omschrijving", "project", "potmeter", "tandwielset")).lower()
        if status in (None, ALLE, o["status"]) and all(w in tekst for w in woorden):
            uit.append(o)
    return sorted(uit, key=lambda o: (o["status"] == "Verzonden", o["leverdatum"] or "9999",
                                      o["productienummer"], o["artikelnummer"]))


def datum(iso):
    return dt.date.fromisoformat(iso).strftime("%d-%m-%Y") if iso else ""


def laatste_wijziging(orders):
    """Moment van de laatste wijziging in een order, in Nederlandse tijd."""
    momenten = [dt.datetime.fromisoformat(o["bijgewerkt"]) for o in orders if o.get("bijgewerkt")]
    if not momenten:
        return ""
    return max(momenten).astimezone(ZoneInfo("Europe/Amsterdam")).strftime("%d-%m-%Y %H:%M")


def _te_licht(kleur):
    """Slecht leesbaar op de witte kaart (contrast met wit lager dan 3)?"""
    delen = [int(kleur[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (d / 12.92 if d <= 0.04045 else ((d + 0.055) / 1.055) ** 2.4 for d in delen)
    return 1.05 / (0.2126 * r + 0.7152 * g + 0.0722 * b + 0.05) < 3


def _omschrijving(tekst, t):
    """De kleur staat achter de omschrijving (' · RAL 5009', zie utils/klant_orders.py): eigen regel."""
    deel = re.fullmatch(r"(.*) · RAL (\d{4})", tekst, re.DOTALL)
    if not deel:
        return html.escape(tekst)
    standaard = f" ({t['standaard']})" if deel[2] == STANDAARD_RAL else ""
    regel, kleur = f"{t['kleur']}: RAL {deel[2]}{standaard}", RAL_KLEUR.get(deel[2])
    if kleur:
        licht = " ka-licht" if _te_licht(kleur) else ""
        regel = f"<span class='ka-ral{licht}' style='color:{kleur}'>{regel}</span>"
    return f"{html.escape(deel[1])}<br>{regel}"


def _product(o, t):
    """Een product in de kaart. De voortgangsbalk alleen bij de motor of THG: de rest blijft kort."""
    e = html.escape
    stap = STATUSSEN.index(o["status"])
    velden = [("leverdatum", datum(o["leverdatum"]) or t["onbekend"]), ("aantal", str(o["aantal"])),
              ("artikel", o["artikelnummer"])]
    velden += [(naam, o[naam]) for naam in ("potmeter", "tandwielset") if o.get(naam)]
    if o["verzonden_op"]:
        velden.append(("verzonden_op", datum(o["verzonden_op"])))
    lijn = "<div class='ka-lijn' aria-hidden='true'>" + "".join(
        f"<span class='{'aan' if i <= stap else ''}'>{t[s]}</span>" for i, s in enumerate(STATUSSEN)) + "</div>"
    return (
        f"<div class='ka-product'><div class='ka-kop'><div><b>{t['order']} {e(o['productienummer'])}</b><br>"
        f"{_omschrijving(o['omschrijving'], t)}</div><span class='ka-pil ka-s{stap}'>{t[o['status']]}</span></div><dl>"
        + "".join(f"<div><dt>{t[naam]}</dt><dd>{e(waarde)}</dd></div>" for naam, waarde in velden)
        + "</dl>" + (lijn if o.get("hoofdproduct", True) else "") + "</div>")


def _groep(o):
    """Producten met hetzelfde projectnummer horen bij elkaar; zonder projectnummer staat een order alleen."""
    return (o["project"],) if o["project"] else ("", o["productienummer"], o["artikelnummer"])


def kaarten(gekozen, alle, t):
    """
    Een kaart per project, op volgorde van het eerste product in gekozen (uit kies_orders). Is er gezocht of
    gefilterd, dan staat erbij hoeveel producten van het project getoond worden.
    """
    totaal, groepen = {}, {}
    for o in alle:
        totaal[_groep(o)] = totaal.get(_groep(o), 0) + 1
    for o in gekozen:
        groepen.setdefault(_groep(o), []).append(o)
    uit = []
    for groep, producten in groepen.items():
        kop = ""
        if groep[0]:
            aantal = totaal[groep]
            deel = f"{len(producten)} / {aantal}" if len(producten) < aantal else str(aantal)
            kop = (f"<div class='ka-project'><b>{t['project']} {html.escape(groep[0])}</b>"
                   f"<span>{deel} {t['product' if aantal == 1 else 'producten']}</span></div>")
        producten = sorted(producten, key=lambda o: not o.get("hoofdproduct", True))  # de motor bovenaan
        uit.append(f"<article class='ka-order'>{kop}{''.join(_product(o, t) for o in producten)}</article>")
    return "".join(uit)


def contact_html(contact, t):
    if not contact:
        return f"<div class='ka-contact'>{t['contact_algemeen']}</div>"
    e, regels = html.escape, []
    if contact.get("naam"):
        regels.append(f"<b>{e(contact['naam'])}</b>")
    if contact.get("telefoon"):
        nummer = re.sub(r"[^\d+]", "", contact["telefoon"].replace("(0)", ""))
        regels.append(f"<a href='tel:{nummer}'>{e(contact['telefoon'])}</a>")
    regels.append(f"<a href='mailto:{e(contact['email'])}'>{e(contact['email'])}</a>")
    return f"<div class='ka-contact'>{t['contact']}<br>{' · '.join(regels)}</div>"
