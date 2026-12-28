"""
Excel van het voorstel op de pagina Levertijd berekenen. Alleen rekenwerk, geen database en
geen Streamlit. Tabbladen: Voorstel (één regel per order), Stappen (de tijdlijn) en
Gebruikte tijden (waar de tijden vandaan komen).
"""

import io

import pandas as pd

STATUS_TEKST = {"ok": "Berekend", "onvolledig": "Gegevens ontbreken", "past_niet": "Past niet in de planning"}
SOORT_TEKST = {"materiaal": "Materiaal", "machine": "Machine", "uitbesteding": "Uitbesteding"}

VOORSTEL_KOLOMMEN = [
    "Order", "Artikel", "Omschrijving", "Aantal", "Gewenste datum", "Voorgestelde leverdatum",
    "Dagen later dan gewenst", "Levertijd (werkdagen)", "Doorlooptijd volgens Bemet (werkdagen)", "Materiaal bestellen", "Eerste machine starten",
    "Wachttijd op de vloer (werkdagen)", "Wachttijd bij direct starten (werkdagen)",
    "Later (+) of eerder (-) gestart door maximale WIP (werkdagen)", "Voorrang", "Status", "Ontbreekt",
]
STAPPEN_KOLOMMEN = ["Order", "Artikel", "Soort", "Plaats", "Stap", "Uren", "Start", "Eind"]
OVERIG_KOLOMMEN = ["Order", "Artikel", "Omschrijving", "Aantal", "Gewenste datum", "Doorlooptijd volgens Bemet (werkdagen)"]
TIJDEN_KOLOMMEN = ["Order", "Artikel", "Tijd", "Werkdagen", "Aantal waarnemingen", "Bron"]


def _voorstel(o):
    ok = o.get("status") == "ok"
    waarden = [
        o.get("order"), o.get("artikel"), o.get("omschrijving"), o.get("aantal"), o.get("gewenst"),
    ]
    # Zonder berekening geen datums: dan blijven de vakjes leeg
    waarden += [o.get(veld) if ok else None for veld in ("leverdatum", "dagen_later", "levertijd_werkdagen")]
    waarden += [o.get("bemet_werkdagen")]
    waarden += [
        o.get(veld) if ok else None
        for veld in ("materiaal_bestellen", "eerste_start", "wacht_voorstel", "wacht_direct", "wip_verschoven")
    ]
    waarden += [
        "ja" if o.get("voorrang") else "", STATUS_TEKST.get(o.get("status"), o.get("status")),
        "; ".join(str(t) for t in [*(o.get("ontbreekt") or []), o.get("reden")] if t),
    ]
    return waarden


def _schrijf_blad(schrijver, naam, rijen, kolommen):
    df = pd.DataFrame(rijen, columns=kolommen, dtype=object)
    df.to_excel(schrijver, sheet_name=naam, index=False)
    blad = schrijver.sheets[naam]
    blad.freeze_panes(1, 1)
    blad.autofilter(0, 0, max(len(df), 1), len(kolommen) - 1)
    for i, kolom in enumerate(kolommen):
        breedte = max([len(kolom)] + [len(str(w)) for w in df[kolom].head(200)])
        blad.set_column(i, i, min(max(breedte + 2, 10), 60))


def maak_excel(uitkomst, overig=()):
    """Excel-bestand (bytes) met het voorstel; overig = orders die niet door de verspaning gaan. Tekst uit Bemet wordt nooit een formule of link."""
    orders = uitkomst.get("orders") or []
    stappen = [
        [o.get("order"), o.get("artikel"), SOORT_TEKST.get(b["soort"], b["soort"]), b.get("plaats"),
         b.get("stap"), b.get("uren") if b["soort"] == "machine" else None, b["start"], b["eind"]]
        for o in orders if o.get("status") == "ok" for b in o.get("blokken") or []
    ]
    tijden = [
        [o.get("order"), o.get("artikel"), n["wat"], n["dagen"], n["aantal"], n["bron"]]
        for o in orders for n in o.get("gebruikte_normen") or []
    ]
    buffer = io.BytesIO()
    # strings_to_formulas uit: tekst die met = begint blijft gewoon tekst (+, - en @ ook)
    with pd.ExcelWriter(
        buffer, engine="xlsxwriter", date_format="dd-mm-yyyy", datetime_format="dd-mm-yyyy",
        engine_kwargs={"options": {"strings_to_formulas": False, "strings_to_urls": False,
                                   "strings_to_numbers": False}},
    ) as schrijver:
        _schrijf_blad(schrijver, "Voorstel", [_voorstel(o) for o in orders], VOORSTEL_KOLOMMEN)
        _schrijf_blad(schrijver, "Stappen", stappen, STAPPEN_KOLOMMEN)
        _schrijf_blad(schrijver, "Gebruikte tijden", tijden, TIJDEN_KOLOMMEN)
        if overig:
            _schrijf_blad(schrijver, "Niet via verspaning", [
                [o.get(v) for v in ("order", "artikel", "omschrijving", "aantal", "gewenst", "bemet_werkdagen")]
                for o in overig], OVERIG_KOLOMMEN)
    return buffer.getvalue()
