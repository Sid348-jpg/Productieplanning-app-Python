# Dashboard: de plattegrond van de verspaning is de startpagina.
# - Tik op een machine: Order starten / stoppen (Productieplanning met die machine), Storing of Onderhoud
#   melden (venster van Storingen & onderhoud met de machine al ingevuld) of Wekelijks onderhoud
#   (afvinklijst). Alleen knoppen naar pagina's die de gebruiker mag openen (Beheer > Gebruikers).
# - Tik op een stelling voor het vooraanzicht; tik op een plek in de stelling of op een bak- of palletplek
#   op de vloer om te zien wat er ligt en (met het vinkje "Mag materiaal plaatsen") een bundel materiaal,
#   bak of pallet te plaatsen of weg te halen.
# - Ruw gietwerk (linksonder): palletplekken, artikelnummer begint met E; met hetzelfde vinkje stel je in
#   hoeveel pallets er naast elkaar staan (3 hoog).
# - Bundels, bakken en pallets horen bij een order uit de productieplanning (niet uit LM_MAT): de stelling
#   bij vrijgegeven orders die nog niet gestart zijn, bak- en palletplekken bij gestarte orders die nog open zijn.
#   Weghalen bewaart de regel; start de order, dan haalt de database hem automatisch weg. Zo is te zien
#   hoe lang een order waar stond (wachttijd, verzameld voor de PCE).
# - Parkeerplaats gereed product (onder de Emag): een bak daar plaatsen stuurt een pushmelding (ntfy) naar
#   de controleurs (aantal en waskwaliteit controleren, dan op de voorraad).
import datetime as dt

import streamlit as st

from components.klikbare_tekening import klikbare_tekening
from components.order_actie import MACHINE_CODES
from components.venster import (
    AFVINKLIJST, STILSTAND_MELDEN, maak_paneelvak, open_venster, paneel_gesloten, sluit_venster, toon_venster,
    venster_van_pagina,
)
from data.bewerkingsplaatsen import groepnaam_van, juiste_plaats
from data.machines import machine_sleutel, machines_van
from data.onderhoud import ONDERHOUD_MACHINES
from utils import gereed_melding, gietwerk_opslag, plek_orders, plek_prio, stelling_opslag, vertand_melding
from utils import ruw_gietwerk as rg
from utils.menu import pagina_kop
from utils.opslag import laad_gegevens
from utils.stelling_indeling import (
    BAK_GROEPEN, DRAGER_NAAM, UITBESTEED, LENGTE_STELLING_M, MACHINE_ACTIES, MACHINES, REKKEN, ROBOTS, SOORTEN, aantal_dragers, controleer_bundel, controleer_drager, getal,
    bakgroep_van, bakken_van_groep, is_gereed_plek, is_onbewerkt_plek, BEGIN_ONBEWERKT, item_titel, machine_acties, locaties_van, maat, plek_info, soort_van, zoek_locaties,
)
from utils.prio import laad_handmatige_prio
from utils.plattegrond_tekening import bovenaanzicht, ruimte_css
from utils import kaart_stijl as ks
from utils.planning_kaarten import LAMP_UITLEG, ROBOT_LAMP_UITLEG, machine_lamp, order_tegel, robot_lamp
from utils.status import GESTOPT, _haal_tabel, _order_netjes, machine_toestand, status_per_bewerking
from utils.stelling_tekening import bakken_groot, telling, vooraanzicht
from utils.uitbesteding import uitbesteed_bakken, uitbesteed_per_order
from utils.tijden_opslag import aantal_bemet_aanpassen

pagina_kop("paginas/stellingen.py")
paneelvak = maak_paneelvak()  # hier komt het paneel (telefoon en tablet) of het venster (pc)

# Vensters op het Dashboard die open blijven als de pagina opnieuw laadt (components/venster.py)
VENSTER_MACHINE, VENSTER_LOCATIE, VENSTER_BAKKEN = "dashboard_machine", "dashboard_locatie", "dashboard_bakken"

ONDERHOUD_NAMEN = {naam for _g, _p, naam, _s in ONDERHOUD_MACHINES}

voorraad, _ = laad_gegevens("voorraad")
artikelen = {a["artikelnummer"]: a for a in (voorraad or []) if a.get("artikelnummer")}
orders, _ = laad_gegevens("orders")
orders = orders or []
omschrijvingen = {n: a.get("omschrijving", "") for n, a in artikelen.items()}
omschrijvingen.update({o["artikelnummer"]: o.get("omschrijving", "") for o in orders if o.get("artikelnummer")})
inhoud, ontbreekt = stelling_opslag.inhoud_per_locatie(omschrijvingen)
if ontbreekt:
    st.warning(f"Niet alles kon worden gelezen. Is {ontbreekt} al uitgevoerd in Supabase? Die plekken worden leeg getoond.")
# Kaart "Uitbesteed (nu weg)": orders komen er vanzelf op uit de Bemet-inkoop en gaan weg bij Ontvangen = J
for _code, _bakken in uitbesteed_bakken(uitbesteed_per_order(), orders).items():
    inhoud.setdefault(_code, []).extend(_bakken)
mag_wijzigen = bool(st.session_state.get("mag_plaatsen") or st.session_state.get("is_beheerder"))
zichtbaar = st.session_state.get("zichtbare_paginas") or set()
breed = gietwerk_opslag.breed()

links, rechts = st.columns([2, 1], vertical_alignment="bottom")
zoek = links.text_input(
    "Zoek materiaal of locatie", placeholder="soort, diameter (bv. Ø60), PO, artikel of bv. VSA-02, HALF"
)
rechts.metric("Plekken in stellingen bezet", telling(list(REKKEN), inhoud).replace(" plekken bezet", ""))
treffers = zoek_locaties(inhoud, zoek)
if zoek.strip():
    st.caption(f"{len(treffers)} locaties gevonden (rood omrand)." if treffers else "Niets gevonden.")


# ---------- Haast (achterstand of prio) van de bakken op de parkeerplaatsen ----------

merken = {}
if plek_prio.bakken_op_parkeerplaats(inhoud):  # alleen ophalen en rekenen als er zo'n bak staat
    try:
        planning = status_per_bewerking()
        if not planning.empty:
            planning["plaats"] = planning["plaats"].map(juiste_plaats)
        merken = plek_prio.merken_per_locatie(
            inhoud, planning, _haal_tabel("order_starts"), voorraad, laad_handmatige_prio())
    except Exception:
        st.warning("Achterstand en prio van de bakken konden niet worden bepaald.")


# ---------- Status per machine (lamp en order op de plattegrond) ----------

SLEUTEL_VAN = {naam: machine_sleutel(code, naam) for naam, (code, _s) in MACHINES.items() if code}
SLEUTEL_VAN.update({naam: code for naam, (code, _soort, _bouw) in ROBOTS.items()})  # robots: alleen storing/onderhoud
toestand_ruw = machine_toestand(set(SLEUTEL_VAN.values()))
toestand = {}
for _naam, _sleutel_m in SLEUTEL_VAN.items():
    _stand = toestand_ruw.get(_sleutel_m) or {"status": "", "orders": []}
    toestand[_naam] = {
        "status": _stand["status"],
        "lamp": (robot_lamp(_stand["status"], ROBOTS[_naam][2]) if _naam in ROBOTS
                 else machine_lamp([_stand["status"]])),
        "regels": _stand["orders"],
        "orders": [(_order_netjes(r.get("productieordernr")), str(r.get("artikelnummer") or ""))
                   for r in _stand["orders"]],
    }


def _order_kaartjes(naam):
    """Het kaartje van de order op de machine, zoals in de Productieplanning."""
    stand = toestand.get(naam)
    if not stand:
        return
    if naam in ROBOTS:
        st.caption(ROBOT_LAMP_UITLEG[stand["lamp"]].capitalize())
        return
    st.caption(LAMP_UITLEG[stand["lamp"]].capitalize())
    if not stand["regels"]:
        return
    tegels = ""
    for r in stand["regels"]:
        artikel = str(r.get("artikelnummer") or "")
        tegels += order_tegel({
            "artikel": artikel,
            "productienr": _order_netjes(r.get("productieordernr")),
            "omschrijving": omschrijvingen.get(artikel, ""),
            "status": stand["status"],
            "status_tekst": "Gestopt" if stand["status"] == GESTOPT else "",
        }, [], "")
    st.html(ks.TEGEL_CSS + tegels)


# ---------- Venster: machine ----------

def _naar_planning(naam, plaats, actie):
    sluit_venster()
    st.session_state.planning_keuze = {"groep": groepnaam_van(plaats), "plaats": plaats, "machine": naam, "actie": actie}
    st.switch_page(MACHINE_ACTIES["starten"][1])


def _naar_storing(naam, plaats, soort):
    for sleutel in [s for s in st.session_state if str(s).startswith(("sm_", "sb_", "hv_"))]:
        del st.session_state[sleutel]
    st.session_state.sm_plaats = plaats
    if len(machines_van(plaats)) > 1:
        st.session_state.sm_machine = naam
    st.session_state.sm_soort = soort
    open_venster(STILSTAND_MELDEN)
    st.switch_page(MACHINE_ACTIES["storing"][1])


def _naar_onderhoud(naam):
    for sleutel in [s for s in st.session_state if str(s).startswith("wo_")]:
        del st.session_state[sleutel]
    open_venster(AFVINKLIJST, machine=naam)
    st.switch_page(MACHINE_ACTIES["wekelijks"][1])


def machine_venster(naam):
    plaats = ROBOTS[naam][0] if naam in ROBOTS else MACHINES[naam][0]
    st.markdown(f"**{naam}**")
    st.caption(f"Robot {plaats}: alleen storing of onderhoud melden" if naam in ROBOTS
               else (f"Bewerkingsplaats {plaats}" if plaats else "Geen bewerkingsplaats"))
    _order_kaartjes(naam)
    acties = machine_acties(
        naam, zichtbaar, st.session_state.get("mag_stoppen", False), MACHINE_CODES, ONDERHOUD_NAMEN
    )
    iconen = {"starten": ":material/play_arrow:", "stoppen": ":material/stop:", "storing": ":material/warning:",
              "onderhoud": ":material/build:", "wekelijks": ":material/checklist:"}
    for actie in acties:
        if st.button(MACHINE_ACTIES[actie][0], icon=iconen[actie], width="stretch",
                     type="primary" if actie == "starten" else "secondary", key=f"mv_{actie}"):
            if actie in ("starten", "stoppen"):
                _naar_planning(naam, plaats, actie)
            elif actie in ("storing", "onderhoud"):
                _naar_storing(naam, plaats, "Storing" if actie == "storing" else "Onderhoud")
            else:
                _naar_onderhoud(naam)
    if not acties:
        st.info("Voor deze machine heb je geen pagina's om naartoe te gaan. Vraag de beheerder om toegang.")


# ---------- Venster: plek (stelling, bak- of palletplek) ----------

def _kies_order(keuzes, leeg_tekst):
    """Keuzelijst met orders uit de productieplanning; geeft de gekozen order (dict) of None."""
    if not keuzes:
        st.info(leeg_tekst)
        return None
    # PO-nummer: invulveld met cijfertoetsenbord (app.py); het hele nummer intoetsen is genoeg.
    # Artikel: filtert op F.-artikel (of omschrijving), ook een deel (bv. F.TWA38).
    ingetypt = st.text_input("PO-nummer", placeholder="Typ het PO-nummer (order uit de productieplanning)")
    artikel_filter = st.text_input("Artikel (filter)", placeholder="bv. F.TWA38 of een deel van de omschrijving")
    keuzes = plek_orders.filter_artikel(keuzes, artikel_filter, max_treffers=0)
    order, treffers = plek_orders.zoek_order(keuzes, ingetypt)
    if not ingetypt.strip() and artikel_filter.strip():
        treffers = keuzes[:10]  # alleen op artikel gezocht: laat de passende orders zien
    if order:
        st.success(plek_orders.order_label(order), icon=":material/check:")
    elif treffers:
        order = st.radio(
            "Welke order?", treffers, index=None, format_func=plek_orders.order_label,
        )
    elif ingetypt.strip() or artikel_filter.strip():
        st.warning("Geen order gevonden die hier mag staan (met dit PO-nummer en artikel).")
    return order


def _bundel_invullen(code):
    order = _kies_order(
        plek_orders.orders_voor_stelling(orders, _haal_tabel("order_starts")),
        "Er zijn geen vrijgegeven orders die nog niet gestart zijn.",
    )
    soort = st.text_input("Soort materiaal", placeholder="bv. C45, 42CrMo4, RVS 304")
    kol1, kol2, kol3 = st.columns(3)
    diameter = kol1.number_input("Diameter (mm)", min_value=0.0, step=1.0, format="%g", value=None)
    lengte = kol2.number_input(
        "Lengte (mm)", min_value=0.0, max_value=LENGTE_STELLING_M * 1000.0, step=100.0, format="%g", value=6000.0,
    )
    aantal = kol3.number_input("Aantal lengtes", min_value=0.0, step=1.0, format="%g", value=None)
    if st.button("Bundel opslaan", type="primary", width="stretch"):
        fouten = ([] if order else ["Kies de order."]) + controleer_bundel(soort, diameter, lengte, aantal)
        if fouten:
            st.error(" ".join(fouten))
        else:
            stelling_opslag.voeg_bundel_toe(
                code, soort, diameter, lengte, aantal, order["ordernummer"], order.get("artikelnummer") or ""
            )
            st.session_state["vsp_melding"] = f"Bundel Ø{diameter:g} {soort.strip()} ligt nu op {code}."
            sluit_venster()  # venster dicht na opslaan/weghalen
            st.rerun()


def _drager_invullen(code, soort):
    enkel, meer = DRAGER_NAAM[soort]
    if rg.is_plek(code):  # ruw gietwerk: alleen artikelnummers die met E beginnen (ook zelf te typen)
        artikel = st.selectbox(
            f"Artikel (begint met {rg.BEGIN_ARTIKEL})", rg.gietwerk_artikelen(artikelen), index=None,
            placeholder="Typ artikelnummer", accept_new_options=True,
            format_func=lambda n: f"{n} – {artikelen[n].get('omschrijving', '')}" if n in artikelen else n,
        )
        artikel = str(artikel).strip() if artikel else None
        kol1, kol2 = st.columns(2)
        po_nummer = kol1.text_input("PO-nummer", placeholder="bv. 4500123456")
        order_fout = []
    elif is_onbewerkt_plek(code):  # Huis/Deksel bij de frezen: onbewerkt gietwerk, dus een E-artikel
        artikel = st.selectbox(
            f"Artikel (begint met {BEGIN_ONBEWERKT})",
            sorted(n for n in artikelen if str(n).upper().startswith(BEGIN_ONBEWERKT)), index=None,
            placeholder="Typ artikelnummer", accept_new_options=True,
            format_func=lambda n: f"{n} – {artikelen[n].get('omschrijving', '')}" if n in artikelen else n,
        )
        artikel = str(artikel).strip() if artikel else None
        kol1, kol2 = st.columns(2)
        po_nummer = kol1.text_input("PO-nummer (niet verplicht)", placeholder="bv. 4500123456")
        order_fout = []
    else:  # parkeerplek: een vrijgegeven of al gestarte, nog open order (starten vergeten blokkeert niet)
        order = _kies_order(
            plek_orders.orders_parkeerplek(orders, _haal_tabel("order_starts")),
            "Er zijn geen vrijgegeven of gestarte orders die nog open zijn.",
        )
        artikel = (order or {}).get("artikelnummer")
        po_nummer = (order or {}).get("ordernummer", "")
        order_fout = [] if order else ["Kies de order."]
        _, kol2 = st.columns(2)
    aantal = kol2.number_input(f"Aantal {meer}", min_value=1, step=1, value=1)
    if st.button(f"{enkel.capitalize()} opslaan", type="primary", width="stretch"):
        if fouten := order_fout or controleer_drager(artikel, aantal, code):
            st.error(" ".join(fouten))
        else:
            stelling_opslag.voeg_drager_toe(code, soort, artikel, po_nummer, aantal)
            tekst = f"{aantal_dragers(soort, aantal)} met {artikel} op {code}."
            if is_gereed_plek(code):  # parkeerplaats gereed product: melding naar de controleurs
                try:
                    if gereed_melding.stuur_melding(st.secrets, code, artikel, po_nummer, aantal,
                                                    st.session_state.get("gebruiker", "")):
                        tekst += " De controleurs hebben een melding gekregen."
                except Exception:
                    tekst += " Let op: de melding naar de controleurs is niet gelukt; laat het ze zelf weten."
            if vertand_melding.is_vertand_plek(code):  # parkeerplaats vertanden: melding naar de vertanders
                try:
                    if vertand_melding.stuur_melding(st.secrets, code, artikel, po_nummer, aantal,
                                                     st.session_state.get("gebruiker", "")):
                        tekst += " De vertanders hebben een melding gekregen."
                except Exception:
                    tekst += " Let op: de melding naar de vertanders is niet gelukt; laat het ze zelf weten."
            st.session_state["vsp_melding"] = tekst
            sluit_venster()  # venster dicht na opslaan/weghalen
            st.rerun()


NU = dt.datetime.now(dt.timezone.utc)


def _tekst(item):
    tekst = item_titel(item)
    tekst += f" ({item['omschrijving']})" if item.get("omschrijving") else ""
    duur = plek_orders.duur_tekst(item.get("bijgewerkt"), NU)
    return tekst + (f" · staat er {duur}" if duur else "")


def venster(code):
    _plek_inhoud(code)


def bakken_venster(groep):
    """Alle bakken of pallets van een groep groot: goed te lezen wat erop staat. Tik op een plek om te plaatsen of weg te halen."""
    st.markdown(f"**{BAK_GROEPEN[groep][0]}**")
    codes = bakken_van_groep(groep, breed)
    gekozen = klikbare_tekening(
        bakken_groot(codes, inhoud, st.session_state.get("vsp_bak"), treffers,
                     lambda b: plek_orders.duur_tekst(b.get("bijgewerkt"), NU), merken),
        key=f"bakken_{groep}",
    )
    if gekozen and gekozen.startswith("loc:") and gekozen[4:] in codes:
        st.session_state["vsp_bak"] = gekozen[4:]
        st.rerun(scope="fragment")  # kaart meteen rood omranden
    code = st.session_state.get("vsp_bak")
    if code not in codes:
        st.caption("Tik op een plek" + (" om iets te plaatsen of weg te halen." if mag_wijzigen else " voor meer details."))
        return
    st.divider()
    _plek_inhoud(code)


def _plek_inhoud(code):
    info = plek_info(code)
    items = inhoud.get(info["code"]) or []
    st.markdown(f"### {info['code']}")
    st.caption(info["titel"])
    if items:
        st.markdown("\n".join(f"{i}. **{SOORTEN[soort_van(b)]}:** {_tekst(b)}" for i, b in enumerate(items, 1)))
    else:
        st.write("Deze plek is leeg.")
    uitbesteed = bakgroep_van(info["code"]) in UITBESTEED
    if uitbesteed:
        st.caption("Orders komen hier vanzelf zodra de inkooporder is ingevoerd, en gaan weg bij Ontvangen = J.")
        items = [b for b in items if not b.get("auto")]  # alleen wat nog met de hand staat kan weg
    if not mag_wijzigen:
        return

    if not uitbesteed:
        _plaatsen(info)
    if items:
        _weghalen(info, items)


def _plaatsen(info):
    st.markdown("**Plaatsen**")
    soorten = info["soorten"]
    if len(soorten) > 1:
        st.session_state.setdefault("vsp_soort", soorten[0])
        soort = st.segmented_control(
            "Wat plaats je?", soorten, key="vsp_soort", format_func=lambda s: SOORTEN[s]
        ) or soorten[0]
    else:
        soort = soorten[0]
    if soort == "materiaal":
        _bundel_invullen(info["code"])
    else:
        _drager_invullen(info["code"], soort)


def _weghalen(info, items):
    gereed = is_gereed_plek(info["code"])  # parkeerplaats gereed: controleur zet de bak naar voorraad
    werkwoord = "Naar voorraad" if gereed else "Weghalen"
    st.markdown(f"**{werkwoord}**")
    weg = st.selectbox(
        "Welke bak gaat naar voorraad" if gereed else "Wat haal je weg",
        range(len(items)), index=None,
        placeholder="Kies de bak" if gereed else "Kies wat je weghaalt",
        format_func=lambda i: f"{i + 1}. {SOORTEN[soort_van(items[i])]}: {_tekst(items[i])}",
    )
    zeker = st.checkbox(
        "Ja, gecontroleerd en naar voorraad" if gereed else "Ja, haal dit weg", disabled=weg is None,
    )
    if st.button(werkwoord, width="stretch", disabled=weg is None or not zeker, key="groen_voorraad"):
        try:
            stelling_opslag.haal_weg(items[weg])
        except stelling_opslag.WeghalenMislukt:
            st.error(
                "Het is niet gelukt: de database heeft het niet bewaard. Misschien is dit al weggehaald "
                "(ook automatisch bij het starten van de order), of je hebt geen recht om weg te halen. "
                "Ververs de pagina en kijk of het nog staat."
            )
        except Exception as fout:
            st.error(f"Het is niet gelukt: {fout}")
        else:
            st.session_state["vsp_melding"] = (
                f"Naar voorraad gezet van {info['code']}." if gereed else f"Weggehaald van {info['code']}."
            )
            sluit_venster()  # venster dicht na opslaan/weghalen
            st.rerun()


# ---------- Plattegrond ----------

st.html(ruimte_css("plattegrond_vak"))  # ruimte vrijhouden: de pagina groeit niet in stappen
with st.container(key="plattegrond_vak"):
    gekozen = klikbare_tekening(bovenaanzicht(inhoud, treffers, breed, toestand, merken), key="verspaning_boven")
st.caption(
    "Tik op een machine voor orders, storing of onderhoud. "
    f"Tik op een stelling ({LENGTE_STELLING_M} m) om hem van voren te zien, op een bak of pallet om die hele groep groot te zien. "
    "Blauw = materiaal, grijs = bak, bruin = pallet, gestippeld = leeg. "
    "Rand om een bak op de parkeerplaats: ! = achterstand, 1 rood, 2 oranje, 3 geel = prio. "
    "Lamp: groen = order gestart (PO-nummer op het kaartje), oranje = order gestopt, rood = storing, "
    "blauw = onderhoud, grijs = niets gestart. "
    "De robots die bewegen (oranje KUKA, blauw-grijze UR10) zijn aan het werk; tik op een robot voor storing of onderhoud (lampje: rood storing, blauw onderhoud, groen werkt, grijs under construction). Op de telefoon opzij schuiven."
)
if gekozen and gekozen.startswith("rek:") and gekozen[4:] in REKKEN:
    st.session_state["vsp_stelling"] = gekozen[4:]
elif gekozen and gekozen.startswith("machine:") and (gekozen[8:] in MACHINES or gekozen[8:] in ROBOTS):
    open_venster(VENSTER_MACHINE, machine=gekozen[8:])
elif gekozen and gekozen.startswith("loc:") and plek_info(gekozen[4:]):
    open_venster(VENSTER_LOCATIE, code=gekozen[4:])
elif gekozen and gekozen.startswith("bakken:") and gekozen[7:] in BAK_GROEPEN:
    st.session_state.pop("vsp_bak", None)
    open_venster(VENSTER_BAKKEN, groep=gekozen[7:])

# Open venster bij elke keer laden opnieuw tekenen, tot het kruisje of opslaan: laadt de pagina
# helemaal opnieuw (bijv. op de iPad), dan verdween het venster en moest je opnieuw tikken.
if open_dashboard_venster := venster_van_pagina({VENSTER_MACHINE, VENSTER_LOCATIE, VENSTER_BAKKEN}):
    naam_venster, gegevens_venster = open_dashboard_venster
    if naam_venster == VENSTER_MACHINE:
        toon_venster(paneelvak, "Machine", machine_venster, gegevens_venster["machine"])
    elif naam_venster == VENSTER_LOCATIE:
        toon_venster(paneelvak, "Locatie", venster, gegevens_venster["code"])
    else:
        toon_venster(paneelvak, "Bakken en pallets", bakken_venster, gegevens_venster["groep"], width="large")
else:
    paneel_gesloten()

if mag_wijzigen:
    with st.expander("Ruw gietwerk: aantal pallets naast elkaar"):
        nieuw = st.number_input(
            f"Pallets naast elkaar ({rg.HOOG} hoog)", min_value=1, max_value=rg.BREED_MAX, value=breed, step=1,
        )
        if st.button("Opslaan", key="rg_breed_opslaan", disabled=nieuw == breed):
            if weg := rg.bezet_buiten(inhoud, nieuw):
                st.error("Haal eerst de pallets van deze plekken weg, ze vallen anders buiten het vak: " + ", ".join(weg))
            else:
                gietwerk_opslag.zet_breed(nieuw)
                st.session_state["vsp_melding"] = f"Ruw gietwerk: nu {nieuw} pallets naast elkaar."
                st.rerun()

st.session_state.setdefault("vsp_stelling", next(iter(REKKEN)))
rek_id = st.segmented_control(
    "Stelling", list(REKKEN), key="vsp_stelling", format_func=lambda r: f"Stelling {r}"
) or next(iter(REKKEN))
st.caption(
    f"{telling([rek_id], inhoud)}. Locatiecode: stelling-vak-niveau (bv. {rek_id}-02-3). "
    + ("Tik op een plek om materiaal, een bak of een pallet te plaatsen of weg te halen." if mag_wijzigen
       else "Tik op een plek om te zien wat er ligt.")
)

gekozen_vak = klikbare_tekening(vooraanzicht(rek_id, inhoud, treffers), key="verspaning_voor")
if gekozen_vak and gekozen_vak.startswith("loc:") and plek_info(gekozen_vak[4:]):
    open_venster(VENSTER_LOCATIE, code=gekozen_vak[4:])  # blijft open als de pagina opnieuw laadt
    toon_venster(paneelvak, "Locatie", venster, gekozen_vak[4:])

if melding := st.session_state.pop("vsp_melding", None):
    st.toast(melding, icon="✅")

rijen = []
for c in locaties_van(rek_id):
    for b in inhoud.get(c, []):
        materiaal = soort_van(b) == "materiaal"
        rijen.append({
            "Locatie": c, "Wat": SOORTEN[soort_van(b)], "Soort": b.get("materiaalsoort") or "",
            "Diameter (mm)": getal(b.get("diameter")) if materiaal else None,
            "Lengte": maat(b.get("lengte")) if materiaal else "",
            "Aantal": getal(b.get("aantal")), "PO-nummer": b.get("po_nummer") or "", "Artikel": b.get("artikelnummer") or "",
            "Staat er": plek_orders.duur_tekst(b.get("bijgewerkt"), NU),
        })
if rijen:
    getal_kolom = st.column_config.NumberColumn(format="%g")
    st.dataframe(rijen, hide_index=True, column_config={"Diameter (mm)": getal_kolom, "Aantal": getal_kolom})

# Wachttijd per order: hoe lang stond elke order waar (verzameld voor de PCE). Alleen ophalen als iemand
# het aanzet, zodat de pagina niet trager wordt.
if st.toggle("Wachttijd per order (waar en hoe lang)", key="vsp_historie"):
    rijen_historie = stelling_opslag.historie()
    if rijen_historie is None:
        st.warning("De historie kon niet worden gelezen. Is sql/2026-12-plekken-historie.sql al uitgevoerd in Supabase?")
    else:
        regels = plek_orders.historie_regels(rijen_historie, NU)
        st.caption(
            f"Laatste {stelling_opslag.HISTORIE_DAGEN} dagen, nieuwste eerst. Een order verdwijnt vanzelf van zijn "
            "plek zodra hij op een machine start; 'Weggehaald' leeg = staat er nog."
        )
        if regels:
            st.dataframe(regels, hide_index=True, column_config={
                "Geplaatst": st.column_config.DatetimeColumn(format="DD-MM-YYYY HH:mm", timezone="Europe/Amsterdam"),
                "Weggehaald": st.column_config.DatetimeColumn(format="DD-MM-YYYY HH:mm", timezone="Europe/Amsterdam"),
            })
        else:
            st.write("Nog geen orders geplaatst.")

# Beheerder: hoeveel artikelen in Bemet aangepast moeten worden (Tijdsanalyse). Onderaan, zodat er bovenaan
# niets verspringt (stond eerst op het oude Dashboard).
if st.session_state.get("is_beheerder"):
    aantal = aantal_bemet_aanpassen(st.session_state.supabase, st.session_state.get("gebruiker", ""))
    if aantal and st.button(
        f":red[**{aantal} artikel{'en' if aantal != 1 else ''}: tijden in Bemet aanpassen**]",
        icon=":material/warning:", key="bemet_aanpassen",
    ):
        st.switch_page("paginas/tijden.py")
