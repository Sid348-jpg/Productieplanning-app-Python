import datetime as dt
import html

import streamlit as st

from utils.afkeur_telling import order_sleutel, tel_order
from utils.importeren import STATUS_NAMEN
from utils.opslag import laad_gegevens
from utils.orderhistorie import orders_van_artikel
from utils.pce import AMS, basis_nummer, bereken_pce, kleur_pce, toon_pce
from utils.status import (
    GEPLAND,
    GEREED,
    GESTOPT,
    IN_PRODUCTIE,
    ONDERHOUD,
    STORING,
    status_per_order,
)

EERSTE_AANTAL = 12  # zoveel kaartjes eerst tonen

# Kleuren van de statuspillen: (achtergrond, tekst)
PIL_KLEUREN = {
    IN_PRODUCTIE: ("#e3f4e8", "#1e6b35"),
    GESTOPT: ("#c3d2ea", "#0b2f6b"),  # donkerblauw
    STORING: ("#f8d7da", "#842029"),
    ONDERHOUD: ("#e2ecf7", "#185fa5"),
    GEPLAND: ("#ede7f6", "#4a2f8a"),
    GEREED: ("#e3effc", "#1a4fa3"),
    "Gereed": ("#e3effc", "#1a4fa3"),
    "Open": ("#eceff1", "#455a64"),
}


def _procent(afkeur, geproduceerd):
    return afkeur / geproduceerd * 100 if geproduceerd > 0 else None


def _toon_procent(p):
    return "-" if p is None else f"{p:.1f}".replace(".", ",") + "%"


def _datum_tekst(waarde):
    try:
        return dt.date.fromisoformat(str(waarde)[:10]).strftime("%d-%m-%Y")
    except (TypeError, ValueError):
        return ""


def _pil(status):
    """Gekleurde statuspil; emoji's uit de planning worden weggehaald (de kleur zegt genoeg)."""
    tekst = status
    for teken in ("🟢 ", "🟠 ", "🟣 ", "✅ ", "🔴 ", "🔧 "):
        tekst = tekst.replace(teken, "")
    achter, kleur = PIL_KLEUREN.get(status, ("#eceff1", "#455a64"))
    return (
        f"<span style='font-size:12px; background:{achter}; color:{kleur}; "
        f"padding:2px 10px; border-radius:999px; white-space:nowrap'>{html.escape(tekst)}</span>"
    )


def _tegel(titel, waarde, kleur="inherit"):
    return (
        "<div style='background:#f3f4f6; border-radius:8px; padding:10px 12px'>"
        f"<div style='font-size:12px; color:#666'>{titel}</div>"
        f"<div style='font-size:22px; font-weight:600; color:{kleur}'>{waarde}</div></div>"
    )


@st.dialog("Productieorders van dit artikel", width="large")
def artikel_details(artikelnummer, omschrijving=""):
    supabase = st.session_state.supabase
    artikel = str(artikelnummer).strip()

    st.markdown(f"### {artikel}")
    if omschrijving:
        st.caption(omschrijving)

    with st.spinner("Gegevens ophalen..."):
        historie = orders_van_artikel(artikel)
        registraties = (
            supabase.table("afkeur_registraties")
            .select("productieordernr, bewerkingsplaats, machine, aantal_goed, totaal_afkeur, gereed, meetrapporten")
            .eq("artikelnummer", artikel)
            .execute()
            .data
            or []
        )
        starts = (
            supabase.table("order_starts")
            .select("productieordernr")
            .eq("artikelnummer", artikel)
            .execute()
            .data
            or []
        )
        orders, _ = laad_gegevens("orders")
        planning, _ = laad_gegevens("weekbezetting")
        statussen = status_per_order()
        pce_per_order = bereken_pce()

    # ---------- Alle productieorders van dit artikel verzamelen ----------
    historie_per_nr = {str(h["productienummer"]).strip(): h for h in historie}
    open_orders = {
        str(o.get("ordernummer")).strip(): o
        for o in orders or []
        if str(o.get("artikelnummer") or "").strip() == artikel
    }
    in_planning = {
        str(p.get("productienummer")).strip()
        for p in planning or []
        if str(p.get("artikel") or "").strip() == artikel
    }
    nummers = set(historie_per_nr) | set(open_orders) | in_planning
    nummers |= {str(r.get("productieordernr")).strip() for r in registraties}
    nummers |= {str(s.get("productieordernr")).strip() for s in starts}
    nummers -= {"", "None"}

    if not nummers:
        st.info("Geen productieorders gevonden voor dit artikel.")
        return

    # Afkeur en meetrapporten per productieorder (uit de app)
    per_po = {nr: {"rapporten": []} for nr in nummers}
    # Aantallen per hele order: 12345/010 en 12345/020 zijn stappen van order 12345
    per_order = {}
    for r in registraties:
        po = per_po[str(r.get("productieordernr")).strip()]
        per_order.setdefault(order_sleutel(r), []).append(r)
        po["rapporten"].extend(r.get("meetrapporten") or [])

    # ---------- Tegels ----------
    jaar = dt.datetime.now(AMS).year
    dit_jaar = sum(
        1
        for h in historie
        if h.get("geproduceerd_ja") and str(h.get("productie_gereed") or "").startswith(str(jaar))
    )
    bekende_pce = [
        pce_per_order[nr]["pce"]
        for nr in {basis_nummer(n) for n in nummers}  # de PCE is per hele order (nummer vóór de "/")
        if nr in pce_per_order and pce_per_order[nr]["pce"] is not None
    ]
    gemiddelde_pce = sum(bekende_pce) / len(bekende_pce) if bekende_pce else None

    st.html(
        "<div style='display:grid; grid-template-columns:repeat(2, minmax(0,1fr)); gap:8px; margin:4px 0 14px'>"
        + _tegel("Dit jaar geproduceerd", f"{dit_jaar} keer")
        + _tegel("Gemiddelde PCE", toon_pce(gemiddelde_pce), kleur_pce(gemiddelde_pce))
        + "</div>"
    )

    # ---------- Volgorde: nieuwste eerst ----------
    def sorteer_datum(nr):
        h = historie_per_nr.get(nr, {})
        o = open_orders.get(nr, {})
        return (
            h.get("productie_gereed")
            or h.get("leverdatum")
            or o.get("leverdatum")
            or "9999-12-31"
        )

    volgorde = sorted(nummers, key=lambda nr: (sorteer_datum(nr), nr), reverse=True)

    toon_alles = st.session_state.get(f"artikel_alles_{artikel}", False)
    getoond = volgorde if toon_alles else volgorde[:EERSTE_AANTAL]

    # ---------- Kaartjes ----------
    kaartjes = ""
    for nr in getoond:
        h = historie_per_nr.get(nr, {})
        o = open_orders.get(nr, {})

        # Status: eerst uit de planning, anders uit DO_ORDER / OI_INPRO
        status = statussen.get(nr, "")
        if not status:
            if h.get("geproduceerd_ja"):
                status = "Gereed"
            elif nr in open_orders:
                status = "Open"
            elif h.get("status"):
                status = STATUS_NAMEN.get(h["status"], h["status"])
            else:
                status = "Onbekend"

        lever = _datum_tekst(o.get("leverdatum") or h.get("leverdatum"))
        pce = pce_per_order.get(basis_nummer(nr), {}).get("pce")

        regels = per_order.get(basis_nummer(nr))
        if regels:
            geproduceerd, _, afkeur = tel_order(regels)
            afkeur_tekst = f"{afkeur} ({_toon_procent(_procent(afkeur, geproduceerd))})"
            afkeur_pct = _procent(afkeur, geproduceerd) or 0
        else:
            geproduceerd = int(h.get("geproduceerd") or 0)
            afkeur_tekst = "-"
            afkeur_pct = 0

        afkeur_kleur = "#b00020" if afkeur_pct >= 5 else "#666"
        pce_kleur = kleur_pce(pce) if pce is not None else "#666"

        kaartjes += (
            "<div style='border:1px solid #e0e0e0; border-radius:8px; padding:8px 10px'>"
            "<div style='display:flex; justify-content:space-between; align-items:center; gap:8px'>"
            f"<span style='font-size:14px; font-weight:600'>{html.escape(nr)}</span>{_pil(status)}</div>"
            "<div style='display:grid; grid-template-columns:repeat(2, minmax(0,1fr)); "
            "font-size:12px; color:#666; margin-top:4px; row-gap:2px'>"
            f"<span>Lever: {lever or '-'}</span>"
            f"<span style='text-align:right; color:{pce_kleur}; font-weight:{600 if pce is not None else 400}'>"
            f"PCE: {toon_pce(pce)}</span>"
            f"<span>Geproduceerd: {geproduceerd if geproduceerd else '-'}</span>"
            f"<span style='text-align:right; color:{afkeur_kleur}'>Afkeur: {afkeur_tekst}</span>"
            "</div></div>"
        )

    st.markdown("##### Productieorders")
    st.html(
        "<div style='display:grid; grid-template-columns:repeat(auto-fill, minmax(260px, 1fr)); gap:8px'>"
        + kaartjes
        + "</div>"
    )

    if len(volgorde) > EERSTE_AANTAL:
        if toon_alles:
            st.caption(f"Alle {len(volgorde)} orders worden getoond.")
        else:
            st.caption(f"De {EERSTE_AANTAL} nieuwste van {len(volgorde)} orders worden getoond.")
            if st.button("Toon alle orders", key=f"knop_alles_{artikel}"):
                st.session_state[f"artikel_alles_{artikel}"] = True
                st.rerun(scope="fragment")

    # ---------- Meetrapporten ----------
    met_rapport = [nr for nr in volgorde if per_po[nr]["rapporten"]]
    if met_rapport:
        st.markdown("##### Meetrapporten")
        for nr in met_rapport:
            st.caption(f"Productieorder {nr}")
            for bestand in per_po[nr]["rapporten"]:
                naam_kolom, knop_kolom = st.columns([4, 1])
                naam_kolom.write(f"📄 {bestand.get('naam', bestand.get('pad', ''))}")
                try:
                    antwoord = supabase.storage.from_("meetrapporten").create_signed_url(
                        bestand["pad"], 300
                    )
                    link = antwoord.get("signedURL") or antwoord.get("signedUrl")
                    if link:
                        knop_kolom.link_button("Openen", link, width="stretch")
                    else:
                        knop_kolom.write("Niet gevonden")
                except Exception as fout:
                    knop_kolom.write(f"Fout: {fout}")