import html

import streamlit as st

from data.bewerkingsplaatsen import (
    BEWERKINGSPLAATSEN,
    GROEP_NAMEN,
    groep_van,
    juiste_plaats,
    volgorde_van,
)
from data.machines import plaats_van_machine
from utils.afkeur_historie import (
    artikel_sleutel,
    historie_als_registraties,
    kostprijs_per_artikel,
    laad_afkeur_historie,
    melden_zonder_prijs,
    samen_met_app,
)
from utils.opslag import laad_gegevens
from utils.menu import pagina_kop

# Hoever de balk loopt: 100 = 4 blokjes van 25% afkeur.
# Wil je een fijnere schaal? Zet dit getal op 20 (elk blokje 5%) of 10 (elk blokje 2,5%).
SCHAAL_MAX = 100
PER_KEER = 30  # zoveel artikelen per keer (knop 'Toon meer' voor de rest)


def procent(afkeur, goed):
    totaal = afkeur + goed
    return afkeur / totaal * 100 if totaal > 0 else 0.0


def toon_procent(p):
    return f"{p:.1f}".replace(".", ",") + "%"


def toon_euro(bedrag):
    tekst = f"{bedrag:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"€ {tekst}"


def kleur_voor(p):
    if p < 5:
        return "#43a047"
    if p < 10:
        return "#fb8c00"
    return "#e53935"


def balk_html(p):
    breedte = min(p / SCHAAL_MAX * 100, 100)
    streepjes = "".join(
        f"<div style='position:absolute; top:0; bottom:0; left:{x}%; width:2px; background:#fff'></div>"
        for x in (25, 50, 75)
    )
    schaal = "".join(
        f"<span>{waarde:g}%</span>"
        for waarde in (0, SCHAAL_MAX / 4, SCHAAL_MAX / 2, SCHAAL_MAX * 3 / 4, SCHAAL_MAX)
    )
    return (
        "<div style='min-width:170px'>"
        "<div style='position:relative; height:16px; background:#eee; border-radius:4px; overflow:hidden'>"
        f"<div style='width:{breedte:.1f}%; height:100%; background:{kleur_voor(p)}'></div>"
        f"{streepjes}</div>"
        "<div style='display:flex; justify-content:space-between; font-size:11px; color:#777'>"
        f"{schaal}</div></div>"
    )


def groepnaam(machine, opgeslagen):
    """Groep op basis van de machine; oude namen (zoals Hec's - Afpers) tellen zo goed mee."""
    letter = groep_van(machine)
    if letter in GROEP_NAMEN:
        return GROEP_NAMEN[letter]
    return opgeslagen or "Onbekend"


pagina_kop("paginas/afkeur.py")

supabase = st.session_state.supabase

# ---------------- Gegevens laden ----------------
try:
    registraties = (
        supabase.table("afkeur_registraties")
        .select("*")
        .order("aangemaakt_op", desc=True)
        .execute()
        .data
        or []
    )
except Exception as fout:
    st.error(f"Laden mislukt: {fout}")
    st.stop()

# Oude afkeurlijsten (Excel): alleen zichtbaar voor wie de tabel mag lezen.
# Apart te bekijken, of samen met de app zonder dubbeltelling.
historie = laad_afkeur_historie(supabase)
eenheid = "orders"
if historie:
    bron = st.radio(
        "Gegevens",
        ["Gereedmeldingen (app)", "Oude afkeurlijsten (Excel)", "App en Excel samen"],
        horizontal=True,
        key="afkeur_bron",
    )
    if bron == "Oude afkeurlijsten (Excel)":
        registraties = historie_als_registraties(historie)
        eenheid = "regels"
    elif bron == "App en Excel samen":
        registraties, start_app = samen_met_app(registraties, historie)
        eenheid = "orders/regels"
        if start_app:
            jaar, maand, dag = start_app.split("-")
            st.caption(
                f"Excel telt tot {dag}-{maand}-{jaar} (die dag niet meer); vanaf "
                f"{dag}-{maand}-{jaar} telt alleen de app, zo wordt niets dubbel geteld."
            )

# Kostprijs per artikel uit de voorraadlijst (LM_MAT). Punten, spaties en
# hoofdletters tellen niet mee, zodat kleine schrijfverschillen toch een prijs vinden.
# Vervallen artikelen (LM_MAT_VERVALLEN) vullen aan; de actuele voorraadprijs gaat voor.
voorraad, _ = laad_gegevens("voorraad")
vervallen, _ = laad_gegevens("voorraad_vervallen")
kostprijs_per = {**kostprijs_per_artikel(vervallen), **kostprijs_per_artikel(voorraad)}

# ---------------- Filters ----------------
# Alle groepen, ook F (Overige: afkeur met een eigen omschrijving)
groep_letters = sorted(GROEP_NAMEN)
groep_opties = ["alle"] + [GROEP_NAMEN[letter] for letter in groep_letters]

groep_kolom, machine_kolom = st.columns(2)
with groep_kolom:
    gekozen_groep = st.selectbox(
        "Machinegroep",
        groep_opties,
        format_func=lambda g: "Alle groepen" if g == "alle" else g,
    )

machine_lijst = sorted(
    [
        b
        for b in BEWERKINGSPLAATSEN
        if b["groep"] in groep_letters
        and (gekozen_groep == "alle" or GROEP_NAMEN[b["groep"]] == gekozen_groep)
    ],
    key=lambda b: volgorde_van(b["plaats"]),
)
omschrijving_per = {b["plaats"]: b["omschrijving"] for b in machine_lijst}

with machine_kolom:
    gekozen_machine = st.selectbox(
        "Bewerkingsplaats",
        ["alle"] + [b["plaats"] for b in machine_lijst],
        format_func=lambda p: "Alle machines"
        if p == "alle"
        else f"{p} - {omschrijving_per.get(p, '')}",
    )

# ---------------- Berekenen ----------------
per_order = {}
zonder_prijs = set()

for r in registraties:
    # Losse machine (bijv. Sprint 65-2) telt bij zijn bewerkingsplaats (DR0042)
    machine = juiste_plaats(plaats_van_machine(r.get("machine") or ""))
    groep = groepnaam(machine, r.get("machinegroep"))

    if gekozen_groep != "alle" and groep != gekozen_groep:
        continue
    if gekozen_machine != "alle" and machine != gekozen_machine:
        continue

    afkeur_stuks = int(r.get("totaal_afkeur") or 0)
    goed_stuks = int(r.get("aantal_goed") or 0)
    artikel = str(r.get("artikelnummer") or "").strip()
    prijs = kostprijs_per.get(artikel_sleutel(artikel), 0)
    kosten = afkeur_stuks * prijs
    if afkeur_stuks > 0 and not prijs and melden_zonder_prijs(artikel):
        zonder_prijs.add(artikel)

    ordernr = str(r.get("productieordernr") or "")
    sleutel = r.get("sleutel") or ordernr
    if sleutel not in per_order:
        per_order[sleutel] = {
            "productieordernr": ordernr,
            "sorteer": r.get("sorteer") or ordernr,
            "artikelnummer": artikel,
            "goed": 0,
            "afkeur": 0,
            "kosten": 0.0,
            "operators": [],
            "machines": [],
            "oorzaken": {},
            "meetrapporten": [],
        }
    o = per_order[sleutel]
    o["goed"] += goed_stuks
    o["afkeur"] += afkeur_stuks
    o["kosten"] += kosten
    if r.get("operator") and r["operator"] not in o["operators"]:
        o["operators"].append(r["operator"])
    if machine and machine not in o["machines"]:
        o["machines"].append(machine)
    for regel in r.get("afkeur_regels") or []:
        naam = regel.get("oorzaak")
        o["oorzaken"][naam] = o["oorzaken"].get(naam, 0) + int(regel.get("aantal") or 0)
    for bestand in r.get("meetrapporten") or []:
        o["meetrapporten"].append(bestand)

# Orders op bewerkingsplaats, in de volgorde van de planning
orders = sorted(
    per_order.values(),
    key=lambda o: (
        volgorde_van(o["machines"][0] if o["machines"] else "ZZZ"),
        o["sorteer"],
    ),
)

if not orders:
    st.info("Nog geen afkeurregistraties voor deze keuze.")
    st.stop()

# ---------------- Samenvatting ----------------
totaal_goed = sum(o["goed"] for o in orders)
totaal_afkeur = sum(o["afkeur"] for o in orders)
totaal_kosten = sum(o["kosten"] for o in orders)

if gekozen_machine != "alle":
    gekozen_tekst = gekozen_machine
elif gekozen_groep != "alle":
    gekozen_tekst = gekozen_groep
else:
    gekozen_tekst = "alle machines"

st.html(
    f"<p style='font-size:15px'>{len(orders)} {eenheid} · goed: {totaal_goed} · "
    f"afkeur: {totaal_afkeur} · <b>{toon_procent(procent(totaal_afkeur, totaal_goed))}</b> · "
    f"afkeurkosten: <b>{toon_euro(totaal_kosten)}</b></p>"
    f"<p style='font-size:16px'>Totaal geproduceerd ({html.escape(gekozen_tekst)}): "
    f"<b>{totaal_goed + totaal_afkeur}</b> onderdelen, waarvan {totaal_goed} goed en "
    f"{totaal_afkeur} afkeur. Afkeur: <b>{toon_procent(procent(totaal_afkeur, totaal_goed))}</b></p>"
)

if zonder_prijs:
    st.warning(
        "Geen kostprijs gevonden voor: "
        + ", ".join(sorted(zonder_prijs))
        + ". Deze tellen als € 0,00."
    )

# ---------------- Per artikel uitklapbaar, per productieorder een kaartje ----------------
@st.dialog("Meetrapporten", width="large")
def meetrapporten_venster(order):
    st.markdown(f"**{order['productieordernr']}** · {order['artikelnummer']}")
    for bestand in order["meetrapporten"]:
        naam_kolom, knop_kolom = st.columns([4, 1])
        naam_kolom.write(bestand.get("naam", bestand.get("pad", "")))
        try:
            antwoord = supabase.storage.from_("meetrapporten").create_signed_url(bestand["pad"], 300)
            link = antwoord.get("signedURL") or antwoord.get("signedUrl")
            if link:
                knop_kolom.link_button("Openen", link, width="stretch")
            else:
                knop_kolom.write("Niet gevonden")
        except Exception as fout:
            knop_kolom.write(f"Fout: {fout}")


def kleurnaam(p):
    return {"#43a047": "groen", "#fb8c00": "oranje"}.get(kleur_voor(p), "rood")


# Rand en achtergrond van een kaartje in de kleur van het afkeurpercentage
st.markdown(
    "<style>"
    + "".join(
        f"[class*='st-key-nc_{naam}_'] {{border:2px solid {kleur} !important; border-radius:12px !important;"
        f"background:color-mix(in srgb, {kleur} 7%, #ffffff); gap:0.4rem; padding:10px !important}}"
        for naam, kleur in (("groen", "#43a047"), ("oranje", "#fb8c00"), ("rood", "#e53935"))
    )
    + "</style>",
    unsafe_allow_html=True,
)


def order_kaart_html(o):
    p = procent(o["afkeur"], o["goed"])
    oorzaken = "".join(
        f"<div>{html.escape(str(naam))}: {aantal}</div>"
        for naam, aantal in o["oorzaken"].items()
        if aantal
    )
    onder = " · ".join(
        t for t in (", ".join(o["machines"]), ", ".join(o["operators"])) if t
    )
    return (
        "<div style='font-size:13px; color:#444; line-height:1.35'>"
        f"<div style='font-weight:600; font-size:15px; color:#222'>{html.escape(o['productieordernr'])}</div>"
        + (f"<div style='color:#666'>{html.escape(onder)}</div>" if onder else "")
        + f"<div>Goed {o['goed']} · afkeur {o['afkeur']} · "
        f"<b style='color:{kleur_voor(p)}'>{toon_procent(p)}</b> · {toon_euro(o['kosten'])}</div>"
        f"<div style='margin:4px 0'>{balk_html(p)}</div>"
        + (f"<div style='color:#666'>Oorzaken:</div>{oorzaken}" if oorzaken else "")
        + "</div>"
    )


# Orders per artikelnummer; artikel met de hoogste afkeurkosten bovenaan,
# binnen een artikel de nieuwste order eerst.
per_artikel = {}
for o in orders:
    per_artikel.setdefault(o["artikelnummer"], []).append(o)
artikelen = sorted(
    per_artikel.items(),
    key=lambda paar: (
        -sum(o["kosten"] for o in paar[1]),
        -sum(o["afkeur"] for o in paar[1]),
        paar[0],
    ),
)

st.caption(
    f"{len(artikelen)} artikelen, hoogste afkeurkosten bovenaan. Klik op een artikel "
    "voor de productieorders. Kleur: groen onder 5%, oranje onder 10%, rood vanaf 10% afkeur."
)

aantal_tonen = st.session_state.get("afkeur_aantal", PER_KEER)
for a, (artikel, lijst) in enumerate(artikelen[:aantal_tonen]):
    goed = sum(o["goed"] for o in lijst)
    afkeur = sum(o["afkeur"] for o in lijst)
    kosten = sum(o["kosten"] for o in lijst)
    titel = (artikel or "(geen artikelnummer)").replace("_", "\\_").replace("*", "\\*")
    label = (
        f"**{titel}** · {len(lijst)} {eenheid} · afkeur {afkeur} "
        f"({toon_procent(procent(afkeur, goed))}) · {toon_euro(kosten)}"
    )
    with st.expander(label):
        lijst = sorted(lijst, key=lambda o: o["sorteer"], reverse=True)
        for start in range(0, len(lijst), 3):
            for kolom, (i, o) in zip(st.columns(3), enumerate(lijst[start:start + 3], start)):
                p = procent(o["afkeur"], o["goed"])
                with kolom.container(border=True, key=f"nc_{kleurnaam(p)}_{a}_{i}"):
                    st.html(order_kaart_html(o))
                    if o["meetrapporten"]:
                        if st.button(
                            f"Meetrapport ({len(o['meetrapporten'])})",
                            icon=":material/description:",
                            key=f"nc_rapport_{a}_{i}",
                            width="stretch",
                        ):
                            meetrapporten_venster(o)

if len(artikelen) > aantal_tonen:
    if st.button(
        f"Toon meer ({len(artikelen) - aantal_tonen} over)",
        icon=":material/expand_more:",
        key="afkeur_meer",
        width="stretch",
    ):
        st.session_state.afkeur_aantal = aantal_tonen + PER_KEER
        st.rerun()
