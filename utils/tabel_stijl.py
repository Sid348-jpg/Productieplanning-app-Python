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
    "🟠 Gestopt": ("#fdecd8", "#9a4d00"),
    "🔴 Storing": ("#f8d7da", "#842029"),
    "🔧 Onderhoud": ("#e2ecf7", "#185fa5"),
    "🟣 Gepland": ("#ede7f6", "#4a2f8a"),
    "✅ Order Gereed": ("#e3effc", "#1a4fa3"),
}
# Overgeslagen stap: rood (huisstijl De Gier)
PIL_ROOD = ("#D0323A", "#ffffff")
# Prio: 1 rood, 2 oranje, 3 geel
PIL_PRIO = {
    "Prio 1": ("#D0323A", "#ffffff"),
    "Prio 2": ("#f28c28", "#ffffff"),
    "Prio 3": ("#ffe08a", "#5c4400"),
}
# Bolletjes die de kleur van de pil al laat zien (🔴 en 🔧 blijven staan)
_WEG = ["🟢 ", "🟠 ", "🟣 ", "✅ "]


def pil_renderer(kleuren, standaard=("#eceff1", "#455a64"), twee_regels=False):
    """
    AgGrid cellRenderer die de waarde als gekleurde pil toont.
    kleuren: {waarde: (achtergrond, tekst)}; een andere waarde krijgt 'standaard'.
    twee_regels: twee woorden (bijv. 'In productie') kleiner en onder elkaar, zodat de
    kolom smal kan blijven; een teken met één woord (bijv. '🔴 Storing') blijft één regel.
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
        "    var k = kleuren[w] || standaard;\n"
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
