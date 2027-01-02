import datetime as dt
import html

import pandas as pd
import streamlit as st

from components.beheer_afkeurlijsten import afkeurlijsten_importeren
from components.beheer_catalogus import catalogus_tab
from components.beheer_leveranciers import leveranciers_tab
from components.beheer_parameters import parameters_tab
from components.leegmaken import leegmaak_blok
from components.meetrapporten import rapport_bijvoegen, toon_melding
from utils import assemblage, leegmaken
from utils.controle import TYPES, bereken_bevindingen, datum_tekst, sinds_tekst
from utils.importeren import (
    getal_tekst,
    is_vervallen_lijst,
    lees_lm_mat,
    lees_orderhistorie,
    lees_productieorders,
    lees_tekst,
    lees_tijdregistratie,
    lees_weekbezetting,
    voeg_weken_samen,
)
from utils.opslag import bewaar_gegevens, laad_gegevens, nieuwe_versie
from utils.orderhistorie import aantal_orders, bewaar_orderhistorie
from utils.overgeslagen import voeg_routes_samen
from utils.pce import AMS, haal_alles, lokale_tijd
from utils import planning_historie
from utils.status import wis_status_cache
from data.bewerkingsplaatsen import juiste_plaats
from utils.vrije_dagen import laad_vrije_dagen_rijen, lees_datum
from utils import kaart_stijl as ks
from utils.menu import pagina_kop

if not st.session_state.get("is_beheerder"):
    st.error("Deze pagina is alleen voor de beheerder.")
    st.stop()

ks.pagina_stijl()
pagina_kop("paginas/beheer.py")

if st.session_state.get("melding_beheer"):
    st.success(st.session_state.pop("melding_beheer"))

if "vrije_dagen_teller" not in st.session_state:
    st.session_state.vrije_dagen_teller = 0
if "import_teller" not in st.session_state:
    st.session_state.import_teller = 0

supabase = st.session_state.supabase

tab_import, tab_vrij, tab_controle, tab_leveranciers, tab_catalogus, tab_parameters = st.tabs(
    ["Importeren", "Vrije dagen", "Controle", "Leveranciers", "Catalogus", "Parameters"]
)


def huidige_stand(naam, eenheid):
    """Hoeveel regels staan er nu in de app, en sinds wanneer."""
    data, bijgewerkt = laad_gegevens(naam)
    aantal = len(data) if data else 0
    try:
        datum = pd.to_datetime(bijgewerkt).tz_convert("Europe/Amsterdam")
        return f"Nu in de app: {aantal} {eenheid} (bijgewerkt {datum.strftime('%d-%m-%Y %H:%M')})"
    except Exception:
        return f"Nu in de app: {aantal} {eenheid}"


def opslaan_en_melden(naam, lijst, melding, vooraf=None):
    """vooraf: (naam, lijst) die eerst bewaard wordt; lukt dat niet, dan wordt er niets vervangen."""
    gelukt = False
    try:
        if vooraf:
            bewaar_gegevens(*vooraf)
        bewaar_gegevens(naam, lijst)
        gelukt = True
    except Exception as fout:
        st.error(f"Opslaan mislukt: {fout}")
    if gelukt:
        st.session_state.import_teller += 1
        st.session_state.melding_beheer = melding
        st.rerun()


def productienummer_van(order):
    """Productienummer uit een order. In de OI_INPRO-import heet dit veld 'ordernummer'."""
    for naam in ["ordernummer", "productienummer", "productieNummer", "productie_nummer", "nr"]:
        if order.get(naam):
            return str(order[naam]).strip()
    return ""


def naar_datum(waarde):
    """'2026-06-19' of '19-06-2026' -> datum, anders None."""
    tekst = str(waarde or "").strip()[:10]
    for vorm in ["%Y-%m-%d", "%d-%m-%Y"]:
        try:
            return dt.datetime.strptime(tekst, vorm).date()
        except ValueError:
            continue
    return None


def bewaar_invoerdatums(orders):
    """
    Zet de datum invoer van alle orders in de Supabase-tabel 'invoerdatums'.
    Bekende productienummers worden bijgewerkt, nieuwe komen erbij, niets wordt gewist.
    Geeft het aantal opgeslagen datums terug.
    """
    rijen = {}
    for o in orders:
        nr = productienummer_van(o)
        datum = naar_datum(o.get("invoerdatum"))
        if not nr or not datum:
            continue
        rijen[nr] = {
            "productienummer": nr,
            "invoerdatum": datum.isoformat(),
            "bijgewerkt": dt.datetime.now(dt.timezone.utc).isoformat(),
        }
    lijst = list(rijen.values())
    for begin in range(0, len(lijst), 500):
        supabase.table("invoerdatums").upsert(lijst[begin : begin + 500]).execute()
    nieuwe_versie()  # PCE en Dashboard direct opnieuw berekenen
    return len(lijst)


def aantal_invoerdatums():
    """Hoeveel datums staan er in de tabel invoerdatums."""
    antwoord = (
        supabase.table("invoerdatums").select("productienummer", count="exact").limit(1).execute()
    )
    return antwoord.count or 0


def _open_orders():
    """Orders die nog in Bemet openstaan (orderlijst en weekbezetting): die blijven staan."""
    orders, _ = laad_gegevens("orders")
    weekbezetting, _ = laad_gegevens("weekbezetting")
    if not orders or not weekbezetting:
        # Zonder deze lijsten is niet te zien welke orders nog lopen
        raise Exception("de productieorders of de weekbezetting uit Bemet ontbreken in de app")
    return {productienummer_van(o) for o in orders} | {
        str(w.get("productienummer") or "") for w in weekbezetting
    }


def _controle_leegmaken(bevindingen):
    def kies(tot):
        return leegmaken.kies_orders(
            {x["nr"] for x in bevindingen},
            haal_alles("order_starts", "id, productieordernr, gestart_op, gestopt_op"),
            haal_alles("afkeur_registraties", "id, productieordernr, aangemaakt_op, meetrapporten"),
            _open_orders(), tot, lokale_tijd,
        )

    def omschrijf(keuze):
        tekst = (
            f"**{len(keuze['orders'])} order(s)** worden verwijderd: {len(keuze['starts'])} "
            f"start/stop-boekingen en {len(keuze['registraties'])} gereedmeldingen/afkeurregistraties."
        )
        if keuze["overgeslagen"]:
            tekst += (
                f" {keuze['overgeslagen']} order(s) blijven staan: nog open in Bemet, "
                "nog lopend, of met een boeking na deze datum."
            )
        return len(keuze["orders"]), tekst

    leegmaak_blok(
        "controle",
        "Verwijdert alle boekingen van de afgeronde orders uit deze lijst (alle soorten, ook als er "
        "hierboven een filter aan staat), met hun meetrapporten. Deze orders tellen daarna niet "
        "meer mee in PCE, Non-conformiteiten, Tijdsanalyse en Overgeslagen stappen.",
        kies, omschrijf,
        lambda keuze: leegmaken.verwijder_orders(supabase, keuze),
        wis_status_cache,
    )


def _controle_rapport_bijvoegen(bevindingen):
    """Bij een bevinding 'geen meetrapport' het rapport meteen bijvoegen."""
    zonder = [x for x in bevindingen if x["type"] == "rapport"]
    toon_melding()
    if not zonder or not st.toggle("📄 Meetrapport bijvoegen", key="controle_bijvoegen"):
        return
    with st.container(border=True):
        keuze = st.selectbox(
            "Order zonder meetrapport (typ om te zoeken)",
            zonder,
            index=None,
            placeholder="Kies een order",
            format_func=lambda x: f"{x['nr']} · {x['artikel']} · {x['plaats']} · {datum_tekst(x['sinds'])}",
            key=f"controle_rapport_{st.session_state.get('mr_teller', 0)}",
        )
        if keuze and rapport_bijvoegen(
            supabase, [{"id": keuze["registratie_id"], "productieordernr": keuze["nr"]}], "controle"
        ):
            st.rerun()


def toon_controle_tab():
    """Orders die niet (volledig) zijn afgerond of niet goed zijn ingevuld."""
    st.caption(
        "Orders die niet (volledig) zijn afgerond of niet goed zijn ingevuld, oudste bovenaan. "
        "Gebruik dit om te controleren of de app goed wordt gebruikt."
    )

    try:
        with st.spinner("Controleren..."):
            bevindingen = bereken_bevindingen()
    except Exception as fout:
        st.error(f"Laden mislukt: {fout}")
        return

    _controle_rapport_bijvoegen(bevindingen)
    _controle_leegmaken(bevindingen)

    if not bevindingen:
        st.success("Alles is netjes afgerond en ingevuld.")
        return

    telling = {}
    for x in bevindingen:
        telling[x["type"]] = telling.get(x["type"], 0) + 1

    soorten = [t for t in TYPES if telling.get(t)]
    gekozen_soort = st.pills(
        "Soort (klik om te filteren, nog een keer klikken voor alles)",
        soorten,
        format_func=lambda t: f"{TYPES[t]['tekst']}: {telling[t]}",
        key="controle_soort",
    )

    operators = sorted({x["operator"] for x in bevindingen if x["operator"]})
    gekozen_operator = st.selectbox(
        "Operator",
        ["alle"] + operators,
        format_func=lambda o: "Alle operators" if o == "alle" else o,
        key="controle_operator",
    )

    zichtbaar = [
        x
        for x in bevindingen
        if (not gekozen_soort or x["type"] == gekozen_soort)
        and (gekozen_operator == "alle" or x["operator"] == gekozen_operator)
    ]

    if not zichtbaar:
        st.info("Geen bevindingen voor deze keuze.")
        return

    # Per bevinding een tegel in de nieuwe stijl (rood = te lang open)
    nu = dt.datetime.now(AMS).replace(tzinfo=None)
    tegels = ""
    for x in zichtbaar:
        soort = TYPES[x["type"]]
        # Streep links in de kleur van de soort (bij witte tekst: de achtergrond van de pil)
        streep = soort["achter"] if soort["tekst_kleur"] == "#ffffff" else soort["tekst_kleur"]
        chips = ks.chip(
            f"{datum_tekst(x['sinds'])} ({sinds_tekst(x['sinds'], nu)})", "rood" if x["rood"] else ""
        )
        for tekst in (x["plaats"], x["machine"]):
            if tekst:
                chips += ks.chip(html.escape(tekst))
        if x["operator"]:
            chips += ks.chip(f"Operator {html.escape(x['operator'])}")
        if x["toelichting"]:
            chips += ks.chip(html.escape(x["toelichting"]), "rood" if x["rood"] else "")
        tegels += (
            f"<div class='ks-tegel' style='border-left-color:{ks.ROOD if x['rood'] else streep}'>"
            f"<div class='ks-tegelkop'><div><div class='ks-art'>{html.escape(x['artikel'])}</div>"
            f"<div class='ks-sub'>order {html.escape(x['nr'])}</div></div>"
            f"<div class='ks-pillen'>{ks.pil(soort['tekst'], soort['achter'], soort['tekst_kleur'])}</div></div>"
            f"<div class='ks-chips'>{chips}</div></div>"
        )
    st.html(f"<div class='ks-kaart'>{tegels}</div>")


# =====================================================================
# Importeren
# =====================================================================
with tab_import:
    st.write("Hier importeer je de exportbestanden uit Bemet.")

    # ---------- OI_INPRO ----------
    with st.container(key="ks_kaart_bh_oi_inpro"):
        st.subheader("Productieorders importeren")
        st.markdown("**Te laden bestand: OI_INPRO.txt**")
        st.caption(huidige_stand("orders", "orders"))
        try:
            st.caption(f"Bewaarde datums invoer (blijven altijd staan): {aantal_invoerdatums()}")
        except Exception:
            st.caption("Bewaarde datums invoer: onbekend (tabel invoerdatums niet gevonden)")

        bestand = st.file_uploader(
            "Kies OI_INPRO.txt",
            type=["txt"],
            key=f"upload_orders_{st.session_state.import_teller}",
        )
        if bestand is not None:
            try:
                orders, invoer_kolom = lees_productieorders(lees_tekst(bestand.getvalue()))
            except Exception as fout:
                st.error(str(fout))
            else:
                st.info(
                    f"In {bestand.name} staan {len(orders)} open productieorders "
                    "(afgeronde orders met status 9 t/m X zijn weggelaten). "
                    "Klik op Importeren om ze op te slaan. De huidige orderlijst wordt vervangen. "
                    "De datum invoer wordt daarnaast apart bewaard en blijft altijd staan."
                )
                if invoer_kolom:
                    met_datum = sum(1 for o in orders if o["invoerdatum"])
                    st.success(
                        f"Invoerdatum gevonden in kolom '{invoer_kolom}' "
                        f"({met_datum} van {len(orders)} orders hebben een datum)."
                    )
                else:
                    st.warning(
                        "Geen kolom met de invoerdatum gevonden. De orders kunnen wel "
                        "geïmporteerd worden, maar zonder invoerdatum."
                    )
                if st.button("Importeren", type="primary", key="knop_orders"):
                    melding = f"Productieorders bewaard: {len(orders)} orders uit {bestand.name}."
                    try:
                        aantal = bewaar_invoerdatums(orders)
                        melding += f" Datum invoer bewaard voor {aantal} orders."
                    except Exception as fout:
                        melding += f" LET OP: datum invoer niet bewaard ({fout})."
                    opslaan_en_melden("orders", orders, melding)

    # ---------- Assemblage ----------
    with st.container(key="ks_kaart_bh_assemblage"):
        st.subheader("Assemblageplanning importeren")
        st.markdown("**Te laden bestand: Bemet-export Calc WerkVB (CSV)**")
        st.caption(huidige_stand(assemblage.NAAM, "orderregels"))

        bestand = st.file_uploader(
            "Kies de CSV-export",
            type=["csv"],
            key=f"upload_assemblage_{st.session_state.import_teller}",
        )
        if bestand is not None:
            try:
                inhoud = lees_tekst(bestand.getvalue())
                lijst = assemblage.lees_calculatie_csv(inhoud)
                afgehandeld = assemblage.lees_afgehandeld(inhoud)
            except Exception as fout:
                st.error(str(fout))
            else:
                st.info(
                    f"In {bestand.name} staan {sum(1 for o in lijst if o['nog'])} open en "
                    f"{sum(1 for o in lijst if not o['nog'])} gereed gemelde regels voor de "
                    "assemblage. Klik op Importeren om ze op te slaan. "
                    "De huidige assemblageplanning wordt vervangen."
                )
                if st.button("Importeren", type="primary", key="knop_assemblage"):
                    opslaan_en_melden(
                        assemblage.NAAM,
                        lijst,
                        f"Assemblageplanning bewaard: {len(lijst)} orderregels uit {bestand.name}.",
                        vooraf=(assemblage.NAAM_AFGEHANDELD, afgehandeld),
                    )

    # ---------- WB_WEEKBEZ ----------
    with st.container(key="ks_kaart_bh_wb_weekbez"):
        st.subheader("Weekbezetting importeren")
        st.markdown("**Te laden bestand: WB_WEEKBEZ.txt**")
        st.caption(huidige_stand("weekbezetting", "bewerkingen"))

        bestand = st.file_uploader(
            "Kies WB_WEEKBEZ.txt",
            type=["txt"],
            key=f"upload_weekbezetting_{st.session_state.import_teller}",
        )
        if bestand is not None:
            try:
                lijst = lees_weekbezetting(lees_tekst(bestand.getvalue()))
            except Exception as fout:
                st.error(str(fout))
            else:
                totaal_uren = sum(r["uren"] for r in lijst)
                st.info(
                    f"In {bestand.name} staan {len(lijst)} bewerkingen "
                    f"({getal_tekst(totaal_uren)} uur). Klik op Importeren om ze op te slaan. "
                    "De huidige weekbezetting wordt helemaal vervangen."
                )
                if st.button("Importeren", type="primary", key="knop_weekbezetting"):
                    # Routes per order bijwerken (bewerkingen die klaar zijn blijven bewaard)
                    try:
                        oude_routes, _ = laad_gegevens("routes")
                        bewaar_gegevens("routes", voeg_routes_samen(oude_routes, lijst))
                    except Exception as fout:
                        st.warning(f"Routes niet bijgewerkt: {fout}")
                    # Geplande uren per week en machine bewaren (voor Machinebenutting)
                    try:
                        oude_historie, _ = laad_gegevens(planning_historie.NAAM)
                        bewaar_gegevens(planning_historie.NAAM, planning_historie.nieuwe_historie(
                            oude_historie, lijst, planning_historie.huidige_week(), juiste_plaats))
                    except Exception as fout:
                        st.warning(f"Geplande uren per week niet bewaard: {fout}")
                    opslaan_en_melden(
                        "weekbezetting",
                        lijst,
                        f"Weekbezetting bewaard: {len(lijst)} bewerkingen uit {bestand.name}.",
                    )

    # ---------- AO_TIJDR ----------
    with st.container(key="ks_kaart_bh_ao_tijdr"):
        st.subheader("Geproduceerde uren importeren")
        st.markdown("**Te laden bestand: AO_TIJDR.txt**")
        st.caption(huidige_stand("geproduceerd", "regels"))

        bestand = st.file_uploader(
            "Kies AO_TIJDR.txt",
            type=["txt"],
            key=f"upload_geproduceerd_{st.session_state.import_teller}",
        )
        if bestand is not None:
            try:
                nieuw = lees_tijdregistratie(lees_tekst(bestand.getvalue()))
            except Exception as fout:
                st.error(str(fout))
            else:
                oud, _ = laad_gegevens("geproduceerd")
                oude_weken = {r.get("jaarWeek") for r in (oud or [])}
                nieuwe_weken = sorted({r["jaarWeek"] for r in nieuw if r["jaarWeek"]})
                vervangen = [w for w in nieuwe_weken if w in oude_weken]
                erbij = [w for w in nieuwe_weken if w not in oude_weken]
                totaal_uren = sum(r["uren"] for r in nieuw)

                tekst = (
                    f"In {bestand.name} staan {len(nieuw)} regels "
                    f"({getal_tekst(totaal_uren, 2)} uur)."
                )
                if erbij:
                    tekst += f" Nieuwe weken: {', '.join(erbij)}."
                if vervangen:
                    tekst += f" Deze weken worden vervangen: {', '.join(vervangen)}."
                tekst += " Alle andere weken blijven bewaard."
                st.info(tekst)

                if st.button("Importeren", type="primary", key="knop_geproduceerd"):
                    samen = voeg_weken_samen(oud, nieuw)
                    opslaan_en_melden(
                        "geproduceerd",
                        samen,
                        f"Geproduceerde uren bewaard: {len(nieuw)} regels uit {bestand.name} "
                        f"(totaal nu {len(samen)} regels).",
                    )

    # ---------- LM_MAT ----------
    with st.container(key="ks_kaart_bh_lm_mat"):
        st.subheader("Voorraad en prijzen importeren")
        st.markdown("**Te laden bestand: LM_MAT.txt**")
        st.caption(huidige_stand("voorraad", "artikelen"))

        bestand = st.file_uploader(
            "Kies LM_MAT.txt",
            type=["txt"],
            key=f"upload_voorraad_{st.session_state.import_teller}",
        )
        if bestand is not None and is_vervallen_lijst(bestand.name):
            st.error(
                f"{bestand.name} is de lijst met vervallen artikelen. Gebruik daarvoor "
                "het onderdeel 'Vervallen artikelen importeren' hieronder; zo blijft "
                "de voorraad goed."
            )
        elif bestand is not None:
            try:
                artikelen = lees_lm_mat(lees_tekst(bestand.getvalue()))
            except Exception as fout:
                st.error(str(fout))
            else:
                met_prijs = sum(1 for a in artikelen if a["kostprijs"] > 0)
                st.info(
                    f"In {bestand.name} staan {len(artikelen)} artikelen "
                    f"({met_prijs} met een kostprijs). Klik op Importeren om ze op te slaan. "
                    "De huidige voorraad wordt vervangen."
                )
                if st.button("Importeren", type="primary", key="knop_voorraad"):
                    opslaan_en_melden(
                        "voorraad",
                        artikelen,
                        f"Voorraad bewaard: {len(artikelen)} artikelen uit {bestand.name}.",
                    )

    # ---------- LM_MAT_VERVALLEN ----------
    with st.container(key="ks_kaart_bh_lm_vervallen"):
        st.subheader("Vervallen artikelen importeren")
        st.markdown("**Te laden bestand: LM_MAT_VERVALLEN.txt**")
        st.caption(huidige_stand("voorraad_vervallen", "artikelen"))
        st.caption(
            "Alleen voor de kostprijs van oude artikelen (bijv. bij afkeur uit de "
            "oude afkeurlijsten). Telt niet mee in de voorraad."
        )

        bestand = st.file_uploader(
            "Kies LM_MAT_VERVALLEN.txt",
            type=["txt"],
            key=f"upload_vervallen_{st.session_state.import_teller}",
        )
        if bestand is not None:
            try:
                artikelen = lees_lm_mat(lees_tekst(bestand.getvalue()))
            except Exception as fout:
                st.error(str(fout))
            else:
                met_prijs = sum(1 for a in artikelen if a["kostprijs"] > 0)
                st.info(
                    f"In {bestand.name} staan {len(artikelen)} vervallen artikelen "
                    f"({met_prijs} met een kostprijs). Klik op Importeren om ze op te slaan. "
                    "De huidige lijst met vervallen artikelen wordt vervangen."
                )
                if st.button("Importeren", type="primary", key="knop_vervallen"):
                    opslaan_en_melden(
                        "voorraad_vervallen",
                        artikelen,
                        f"Vervallen artikelen bewaard: {len(artikelen)} artikelen uit {bestand.name}.",
                    )

    # ---------- DO_ORDER ----------
    with st.container(key="ks_kaart_bh_do_order"):
        st.subheader("Orderhistorie importeren")
        st.markdown("**Te laden bestand: DO_ORDER.txt**")
        try:
            st.caption(f"Nu in de app: {aantal_orders()} orders")
        except Exception:
            st.caption("Nu in de app: onbekend (tabel orderhistorie niet gevonden)")

        bestand = st.file_uploader(
            "Kies DO_ORDER.txt",
            type=["txt"],
            key=f"upload_orderhistorie_{st.session_state.import_teller}",
        )
        if bestand is not None:
            try:
                nieuw = lees_orderhistorie(lees_tekst(bestand.getvalue()))
            except Exception as fout:
                st.error(str(fout))
            else:
                geproduceerd = sum(1 for r in nieuw if r["geproduceerd_ja"])
                datums = sorted(r["productie_gereed"] for r in nieuw if r["productie_gereed"])
                tekst = (
                    f"In {bestand.name} staan {len(nieuw)} orders, waarvan {geproduceerd} "
                    f"geproduceerd (afgerond en meer dan 0 gemaakt)."
                )
                if datums:
                    van = pd.to_datetime(datums[0]).strftime("%d-%m-%Y")
                    tot = pd.to_datetime(datums[-1]).strftime("%d-%m-%Y")
                    tekst += f" Productie gereed van {van} tot {tot}."
                tekst += (
                    " Bekende orders worden bijgewerkt, nieuwe komen erbij, "
                    "alle andere orders blijven bewaard."
                )
                st.info(tekst)

                if st.button("Importeren", type="primary", key="knop_orderhistorie"):
                    balk = st.progress(0.0, text="Bezig met opslaan...")
                    gelukt = False
                    try:
                        aantal = bewaar_orderhistorie(
                            nieuw,
                            voortgang=lambda deel: balk.progress(
                                deel, text=f"Bezig met opslaan... {int(deel * 100)}%"
                            ),
                        )
                        gelukt = True
                    except Exception as fout:
                        st.error(f"Opslaan mislukt: {fout}")
                    if gelukt:
                        nieuwe_versie()  # PCE en Dashboard direct opnieuw berekenen
                        st.session_state.import_teller += 1
                        st.session_state.melding_beheer = (
                            f"Orderhistorie bewaard: {aantal} orders uit {bestand.name}."
                        )
                        st.rerun()

    # ---------- Afkeurlijsten (Excel) ----------
    with st.container(key="ks_kaart_bh_afkeurlijsten"):
        afkeurlijsten_importeren()

# =====================================================================
# Vrije dagen
# =====================================================================
with tab_vrij:
    st.caption(
        "Verplichte vrije dagen, feestdagen en brugdagen. Op deze dagen wordt niet gewerkt: "
        "de PCE telt ze niet mee in de wachttijd en de doorlooptijd."
    )

    try:
        rijen = laad_vrije_dagen_rijen()
    except Exception as fout:
        st.error(f"Laden mislukt: {fout}")
        rijen = []

    tabel = pd.DataFrame(rijen, columns=["datum", "omschrijving"])
    tabel["datum"] = pd.to_datetime(tabel["datum"], errors="coerce").dt.date

    st.subheader("Lijst met vrije dagen")
    st.write(
        "Pas de tabel aan: klik in een vakje om te wijzigen, gebruik **+** onder de tabel om "
        "een regel toe te voegen, en vink links een regel aan en druk op het prullenbakje om "
        "hem te verwijderen. Klik daarna op **Wijzigingen opslaan**."
    )

    bewerkt = st.data_editor(
        tabel,
        num_rows="dynamic",
        hide_index=True,
        width="stretch",
        column_config={
            "datum": st.column_config.DateColumn("Datum", format="DD-MM-YYYY", required=True),
            "omschrijving": st.column_config.TextColumn("Omschrijving", width="large"),
        },
        key=f"vrije_dagen_editor_{st.session_state.vrije_dagen_teller}",
    )

    if st.button("Wijzigingen opslaan", type="primary"):
        nieuw = bewerkt.dropna(subset=["datum"])
        nieuwe_datums = {d.isoformat() for d in nieuw["datum"]}
        oude_datums = {d.isoformat() for d in tabel["datum"].dropna()}
        weg = list(oude_datums - nieuwe_datums)

        gelukt = False
        try:
            if weg:
                supabase.table("vrije_dagen").delete().in_("datum", weg).execute()
            if len(nieuw) > 0:
                supabase.table("vrije_dagen").upsert(
                    [
                        {
                            "datum": rij["datum"].isoformat(),
                            "omschrijving": str(rij["omschrijving"] or "")
                            if pd.notna(rij["omschrijving"])
                            else "",
                        }
                        for _, rij in nieuw.iterrows()
                    ]
                ).execute()
            gelukt = True
        except Exception as fout:
            st.error(f"Opslaan mislukt: {fout}")

        if gelukt:
            nieuwe_versie()  # PCE en Dashboard direct opnieuw berekenen
            st.session_state.vrije_dagen_teller += 1
            st.session_state.melding_beheer = "Vrije dagen opgeslagen."
            st.rerun()

    st.divider()

    st.subheader("Plakken uit Excel")
    st.write(
        "Kopieer in Excel twee kolommen (datum en omschrijving) en plak ze hieronder. "
        "Eén dag per regel, bijvoorbeeld: `25-12-2026    Eerste Kerstdag`"
    )
    geplakt = st.text_area(
        "Vrije dagen plakken",
        height=160,
        placeholder="25-12-2026\tEerste Kerstdag\n26-12-2026\tTweede Kerstdag",
        key=f"vrije_dagen_plakken_{st.session_state.vrije_dagen_teller}",
    )

    if st.button("Toevoegen aan de lijst"):
        toevoegen = []
        fouten = []
        for regel in geplakt.splitlines():
            regel = regel.strip()
            if not regel:
                continue
            for scheiding in ["\t", ";"]:
                if scheiding in regel:
                    delen = regel.split(scheiding, 1)
                    break
            else:
                delen = regel.split(" ", 1)
            datum = lees_datum(delen[0])
            omschrijving = delen[1].strip() if len(delen) > 1 else ""
            if datum is None:
                fouten.append(regel)
            else:
                toevoegen.append({"datum": datum.isoformat(), "omschrijving": omschrijving})

        if fouten:
            st.error(
                "Deze regels konden niet gelezen worden (gebruik bijvoorbeeld 25-12-2026): "
                + " | ".join(fouten)
            )
        elif not toevoegen:
            st.warning("Er is niets geplakt.")
        else:
            gelukt = False
            try:
                supabase.table("vrije_dagen").upsert(toevoegen).execute()
                gelukt = True
            except Exception as fout:
                st.error(f"Opslaan mislukt: {fout}")
            if gelukt:
                nieuwe_versie()  # PCE en Dashboard direct opnieuw berekenen
                st.session_state.vrije_dagen_teller += 1
                st.session_state.melding_beheer = f"{len(toevoegen)} vrije dag(en) toegevoegd."
                st.rerun()

# =====================================================================
# Controle
# =====================================================================
with tab_controle:
    toon_controle_tab()

with tab_leveranciers:
    leveranciers_tab()

with tab_catalogus:
    catalogus_tab()

with tab_parameters:
    parameters_tab()
