import streamlit as st

from components.meetrapporten import lijst_rapporten, rapport_bijvoegen, toon_melding
from components.venster import open_venster, sluit_venster, venster_van_pagina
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
from utils.afkeur_telling import order_sleutel, tel_order
from utils.alle_regels import alle_regels
from utils.opslag import laad_gegevens
from utils import kaart_stijl as ks
from utils.afkeur_kaarten import artikel_label, order_tegel, per_artikel, tellers_html
from utils.menu import pagina_kop

PER_KEER = 30  # zoveel artikelen per keer (knop 'Toon meer' voor de rest)

def groepnaam(machine, opgeslagen):
    """Groep op basis van de machine; oude namen (zoals Hec's - Afpers) tellen zo goed mee."""
    letter = groep_van(machine)
    if letter in GROEP_NAMEN:
        return GROEP_NAMEN[letter]
    return opgeslagen or "Onbekend"


ks.pagina_stijl()
pagina_kop("paginas/afkeur.py")

supabase = st.session_state.supabase

# ---------------- Gegevens laden ----------------
try:
    registraties = alle_regels(
        lambda: supabase.table("afkeur_registraties").select("*").order("aangemaakt_op", desc=True)
    )
except Exception as fout:
    st.error(f"Laden mislukt: {fout}")
    st.stop()

# Oude afkeurlijsten (Excel): alleen zichtbaar voor wie de tabel mag lezen.
# Apart te bekijken, of samen met de app zonder dubbeltelling.
historie = laad_afkeur_historie(supabase)
eenheid = "orders"
filter_kaart = st.container(key="ks_kaart_afk_filters")
if historie:
    bron = filter_kaart.radio(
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
            filter_kaart.caption(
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

groep_kolom, machine_kolom = filter_kaart.columns(2)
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
    artikel = str(r.get("artikelnummer") or "").strip()
    prijs = kostprijs_per.get(artikel_sleutel(artikel), 0)
    kosten = afkeur_stuks * prijs
    if afkeur_stuks > 0 and not prijs and melden_zonder_prijs(artikel):
        zonder_prijs.add(artikel)

    ordernr = str(r.get("productieordernr") or "")
    sleutel = order_sleutel(r)
    if sleutel not in per_order:
        per_order[sleutel] = {
            "sleutel": sleutel,
            "productieordernr": ordernr,
            "sorteer": r.get("sorteer") or ordernr,
            "artikelnummer": artikel,
            "registraties": [],
            "nummers": set(),
            "kosten": 0.0,
            "operators": [],
            "machines": [],
            "oorzaken": {},
            "meetrapporten": [],
            "regels": [],
        }
    o = per_order[sleutel]
    o["registraties"].append(r)
    if r.get("id"):  # uit de app (Excel-regels hebben geen id): hier kan een rapport bij
        o["regels"].append(r)
    o["nummers"].add(ordernr.strip())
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

# Dezelfde onderdelen gaan langs meer bewerkingen: per order één keer tellen
for sleutel, o in per_order.items():
    _, o["goed"], o["afkeur"] = tel_order(o.pop("registraties"))
    if len(o.pop("nummers")) > 1:  # stappen met een eigen nummer (12345/010, 12345/020): toon 12345
        o["productieordernr"] = sleutel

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

st.html(tellers_html(len(orders), eenheid, totaal_goed, totaal_afkeur, totaal_kosten))

if zonder_prijs:
    st.warning(
        "Geen kostprijs gevonden voor: "
        + ", ".join(sorted(zonder_prijs))
        + ". Deze tellen als € 0,00."
    )

# ---------------- Per artikel uitklapbaar, per productieorder een tegel ----------------
MEETRAPPORTEN = "meetrapporten"


@st.dialog("Meetrapporten", width="large", on_dismiss=sluit_venster)
def meetrapporten_venster(order):
    st.markdown(f"**order {order['productieordernr']}** · {order['artikelnummer']}")
    toon_melding()
    lijst_rapporten(supabase, order["meetrapporten"])
    if rapport_bijvoegen(supabase, order["regels"], "afkeur"):
        st.rerun()


# Het venster blijft open als de pagina opnieuw laadt (bestand kiezen op een telefoon)
venster = venster_van_pagina({MEETRAPPORTEN})
if venster:
    open_order = per_order.get(venster[1]["order"])
    if open_order:
        meetrapporten_venster(open_order)
    else:
        sluit_venster()

artikelen = per_artikel(orders)
aantal_tonen = st.session_state.get("afkeur_aantal", PER_KEER)
with st.container(key="ks_kaart_afk_artikelen"):
    st.caption(
        f"{len(artikelen)} artikelen, hoogste afkeurkosten bovenaan. Klik op een artikel voor "
        "de productieorders; tik op een order om een meetrapport te openen of bij te voegen."
    )
    for a, (artikel, artikel_orders) in enumerate(artikelen[:aantal_tonen]):
        with st.expander(artikel_label(artikel, artikel_orders, eenheid)):
            for i, o in enumerate(artikel_orders):
                if o["meetrapporten"] or o["regels"]:
                    if ks.klik_tegel(f"afk_{a}_{i}", order_tegel(o)) and not venster:
                        open_venster(MEETRAPPORTEN, order=o["sleutel"])
                        meetrapporten_venster(o)
                else:
                    st.html(order_tegel(o))
    if len(artikelen) > aantal_tonen:
        if st.button(f"Toon meer ({len(artikelen) - aantal_tonen} over)", icon=":material/expand_more:",
                     key="afkeur_meer", width="stretch"):
            st.session_state.afkeur_aantal = aantal_tonen + PER_KEER
            st.rerun()
