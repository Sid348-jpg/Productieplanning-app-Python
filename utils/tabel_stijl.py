import html
import json

from st_aggrid import JsCode

# Gezamenlijke opmaak voor alle AgGrid-tabellen in de app.
# Zo hebben Voorraad en Productieplanning hetzelfde lettertype
# als de rest van de app en de Orders-tabel (Segoe UI).

LETTERTYPE = "'Segoe UI', 'Segoe UI Web', Roboto, 'Helvetica Neue', Arial, sans-serif"
LETTERGROOTTE = "14px"

TABEL_CSS = {
    ".ag-root-wrapper, .ag-theme-streamlit": {
        "--ag-font-family": LETTERTYPE,
        "--ag-font-size": LETTERGROOTTE,
        "font-family": f"{LETTERTYPE} !important",
    },
    ".ag-header-cell-text, .ag-header-cell-label, .ag-cell, .ag-cell-value": {
        "font-family": f"{LETTERTYPE} !important",
        "font-size": f"{LETTERGROOTTE} !important",
    },
}

# ---------------- Pillen in AgGrid-tabellen ----------------
# Kleuren van de pillen: (achtergrond, tekst), zoals in het artikelvenster
PIL_STATUS = {
    "🟢 In productie": ("#e3f4e8", "#1e6b35"),
    "🟠 Gestopt": ("#c3d2ea", "#0b2f6b"),  # donkerblauw
    "🔴 Storing": ("#f8d7da", "#842029"),
    "🔧 Onderhoud": ("#e2ecf7", "#185fa5"),
    "🟣 Gepland": ("#ede7f6", "#4a2f8a"),
    "✅ Order Gereed": ("#e3effc", "#1a4fa3"),
    # Plekstatus (plattegrond, utils/plek_orders.py)
    "Materiaal binnen": ("#e0f2f1", "#00695c"),
    "Ruw gietwerk voorraad": ("#efebe9", "#5d4037"),
    "Gietwerk onbewerkt": ("#fbe9e7", "#8d3b1f"),
    "Parkeerplaats wassen": ("#e1f5fe", "#01579b"),
    "Parkeerplaats vertanden": ("#f3e5f5", "#6a1b9a"),
    "Parkeerplaats gereed controle": ("#f1f8e9", "#33691e"),
}
# Overgeslagen stap: rood (huisstijl De Gier)
PIL_ROOD = ("#D0323A", "#ffffff")
# Prio: 1 rood, 2 oranje, 3 geel
PIL_PRIO = {
    "Prio 1": ("#D0323A", "#ffffff"),
    "Prio 2": ("#f28c28", "#ffffff"),
    "Prio 3": ("#ffe08a", "#5c4400"),
}
# Tekens vóór de status: de kleur van de pil zegt genoeg
_WEG = ["🟢 ", "🟠 ", "🟣 ", "✅ ", "🔴 ", "🔧 "]


def pil_html(tekst, kleur):
    """Pil als HTML (buiten AgGrid), kleur = (achtergrond, tekst)."""
    achter, voor = kleur
    return (
        f"<span style='display:inline-block;font-size:12px;font-weight:600;line-height:20px;"
        f"padding:0 9px;border-radius:999px;white-space:nowrap;background:{achter};"
        f"color:{voor};margin:2px 4px 2px 0'>{html.escape(str(tekst))}</span>"
    )


def pil_renderer(kleuren, standaard=("#eceff1", "#455a64"), twee_regels=False):
    """
    AgGrid cellRenderer die de waarde als gekleurde pil toont.
    kleuren: {waarde: (achtergrond, tekst)}; een andere waarde krijgt 'standaard'.
    twee_regels: twee woorden (bijv. 'In productie') kleiner en onder elkaar, zodat de
    kolom smal kan blijven; één woord (bijv. 'Storing') blijft één regel.
    Lege waarde: niets. Tekst gaat via textContent (geen HTML uit de gegevens).
    """
    return JsCode(
        "class Pil {\n"
        "  init(p) {\n"
        f"    var kleuren = {json.dumps(kleuren, ensure_ascii=False)};\n"
        f"    var standaard = {json.dumps(list(standaard))};\n"
        f"    var weg = {json.dumps(_WEG, ensure_ascii=False)};\n"
        "    this.vak = document.createElement('span');\n"
        "    this.vak.style.cssText = 'display:flex;align-items:center;height:100%;';\n"
        "    var w = p.value == null ? '' : String(p.value);\n"
        "    if (!w) { return; }\n"
        "    var k = kleuren[w];\n"
        # Bijv. 'Gestopt 120/500': de kleur van 'Gestopt'
        "    if (!k) { Object.keys(kleuren).forEach(function(n) {"
        " if (!k && w.indexOf(n + ' ') === 0) { k = kleuren[n]; } }); }\n"
        "    k = k || standaard;\n"
        "    var tekst = w; weg.forEach(function(t) { tekst = tekst.replace(t, ''); });\n"
        "    var pil = document.createElement('span');\n"
        f"    var tweeRegels = {'true' if twee_regels else 'false'};\n"
        "    var woorden = tekst.split(' ');\n"
        "    var stijl = 'display:inline-block;font-weight:600;border-radius:999px;"
        "white-space:nowrap;background:' + k[0] + ';color:' + k[1] + ';';\n"
        "    if (tweeRegels && woorden.length == 2 && /^[A-Za-z]/.test(woorden[0])) {\n"
        "      woorden.forEach(function(woord) {\n"
        "        var r = document.createElement('span');\n"
        "        r.textContent = woord; r.style.display = 'block';\n"
        "        pil.appendChild(r);\n"
        "      });\n"
        "      pil.style.cssText = stijl + 'font-size:11px;line-height:12px;padding:3px 10px;"
        "text-align:center;';\n"
        "    } else {\n"
        "      pil.textContent = tekst;\n"
        "      pil.style.cssText = stijl + 'font-size:12px;line-height:20px;padding:0 9px;';\n"
        "    }\n"
        "    this.vak.appendChild(pil);\n"
        "  }\n"
        "  getGui() { return this.vak; }\n"
        "  refresh() { return false; }\n"
        "}\n"
    )
