import pandas as pd
import streamlit as st

from utils.gereedschap_kosten import (
    INDELINGEN,
    kosten_per,
    kosten_per_order,
    kosten_per_stuk,
    orders_zonder_boekingen,
    prijs_sleutel,
    prijs_van_boeking,
    prijzen_van,
)
from utils.gereedschap_kosten_opslag import (
    bewaar_prijzen,
    bewaar_soorten,
    bewaar_wisselplaten,
    laad_artikelen,
    laad_barcodes,
    laad_boekingen,
    laad_prijzen,
    neem_import_over,
)
from utils.gereedschap_keuzes import soorten_gereedschap
from utils.gereedschap_prijzen_import import (
    GEEN,
    lees_bestand,
    raad_barcode,
    raad_kolommen,
    raad_status_kolom,
    vergelijk,
)
from utils.status import _haal_tabel
from utils.menu import pagina_kop
from utils.opmaak import euro, getal_nl
from utils.opslag import laad_gegevens

# Bedragen: alleen de afgesproken e-mailadressen (zie app.py en sql/2026-12-gereedschap-kosten.sql)
if not st.session_state.get("heeft_kosten_toegang"):
    st.error("Je hebt geen toegang tot deze pagina.")
    st.stop()

pagina_kop("paginas/gereedschap_kosten.py")

try:
    artikelen = laad_artikelen()
    boekingen = laad_boekingen()
    prijzen = prijzen_van(laad_prijzen())
except Exception as fout:
    st.error(f"De gegevens zijn niet te lezen (is de SQL al uitgevoerd?): {fout}")
    st.stop()

orders, _ = laad_gegevens("orders")
order_info = {str(o["ordernummer"]).strip(): o for o in orders or []}

tab_orders, tab_indeling, tab_prijzen = st.tabs(
    ["Kosten per order", "Per bewerking, machine, groep", "Prijslijst"]
)

# ---------------- Kosten per order ----------------
with tab_orders:
    # ‼️ Orders die gestart zijn maar waar geen gereedschap op is geboekt
    zonder_boeking = orders_zonder_boekingen(_haal_tabel("order_starts").to_dict("records"), boekingen)
    if zonder_boeking:
        st.error(
            f"‼️ Op {len(zonder_boeking)} order(s) is nog geen gereedschap geboekt "
            "(alleen orders gestart vanaf de eerste boeking)."
        )
        st.dataframe(
            pd.DataFrame([
                {"Order": r["order"], "Artikel": r["artikel"], "Machine": r["machines"],
                 "Laatst gestart": str(r["laatste_start"])[:10]}
                for r in zonder_boeking
            ]),
            hide_index=True, width="stretch",
        )

    per_order = kosten_per_order(boekingen, prijzen)
    if not per_order:
        st.info("Er is nog geen gereedschap op een order geboekt.")
    else:
        regels = []
        for nummer, k in per_order.items():
            o = order_info.get(nummer, {})
            gereed = pd.to_numeric(
                pd.Series([str(o.get("productiestatus", ""))]).str.extract(r"(\d+)\s*van")[0],
                errors="coerce",
            ).iloc[0]
            gereed = None if pd.isna(gereed) else float(gereed)
            regels.append({
                "Order": nummer,
                "Artikel": o.get("artikelnummer", ""),
                "Omschrijving": o.get("omschrijving", "(order niet meer open)"),
                "Stuks gereedschap": k["stuks"],
                "Kosten": k["kosten"],
                "Gereed": gereed,
                "Per gemaakt stuk": kosten_per_stuk(k["kosten"], gereed),
                "Zonder prijs": ", ".join(sorted(k["zonder_prijs"])),
            })
        tabel = pd.DataFrame(regels).sort_values("Kosten", ascending=False)

        k1, k2 = st.columns(2)
        k1.metric("Totale gereedschapskosten", euro(tabel["Kosten"].sum(), 0))
        k2.metric("Orders met gereedschap", getal_nl(len(tabel)))

        zonder = sorted({c for k in per_order.values() for c in k["zonder_prijs"]})
        if zonder:
            st.warning(
                "Geen prijs ingevuld voor: " + ", ".join(zonder)
                + ". Dit telt nog niet mee in de kosten (vul de prijs in op het tabblad Prijslijst)."
            )

        st.dataframe(
            tabel, hide_index=True, width="stretch",
            column_config={
                "Order": st.column_config.TextColumn(pinned=True),
                "Stuks gereedschap": st.column_config.NumberColumn(format="%d"),
                "Kosten": st.column_config.NumberColumn(format="€ %.2f"),
                "Gereed": st.column_config.NumberColumn(format="%d"),
                "Per gemaakt stuk": st.column_config.NumberColumn(format="€ %.2f"),
            },
        )

        st.subheader("Boekingen van één order")
        gekozen = st.selectbox("Order", tabel["Order"].tolist(), index=None,
                               placeholder="Kies een order", key="gk_order")
        if gekozen:
            st.dataframe(
                pd.DataFrame([
                    {
                        "Datum": str(b["geboekt_op"])[:10],
                        "Bewerking": b.get("bewerkingsplaats") or "",
                        "Machine": b.get("machine") or "",
                        "Gereedschap": b["code"],
                        "Nageslepen": bool(b.get("nageslepen")),
                        "Aantal": b["aantal"],
                        "Snijkanten": b.get("snijkanten_gebruikt"),
                        "Prijs per stuk": prijs_van_boeking(b, prijzen),
                        "Kosten": (prijs_van_boeking(b, prijzen) * float(b["aantal"]))
                        if prijs_van_boeking(b, prijzen) is not None else None,
                        "Geboekt door": b["geboekt_door"],
                    }
                    for b in boekingen if str(b["ordernummer"]) == gekozen
                ]),
                hide_index=True, width="stretch",
                column_config={
                    "Aantal": st.column_config.NumberColumn(format="%d"),
                    "Snijkanten": st.column_config.NumberColumn(format="%d"),
                    "Prijs per stuk": st.column_config.NumberColumn(format="€ %.2f"),
                    "Kosten": st.column_config.NumberColumn(format="€ %.2f"),
                },
            )

# ---------------- Per bewerking, machine en machinegroep ----------------
with tab_indeling:
    indeling = st.radio("Kosten per", INDELINGEN[1:], horizontal=True, key="gk_indeling")
    per = kosten_per(boekingen, prijzen, indeling,
                     {str(a["code"]): a.get("soort") for a in artikelen})
    if not per:
        st.info("Er is nog geen gereedschap geboekt.")
    else:
        st.caption(
            "Een bewerking is een stap van een order op een machine (ordernummer · bewerkingsplaats). "
            "Soort gereedschap is dezelfde lijst als bij Gereedschap testen. "
            "Boekingen zonder machine of zonder soort staan onder 'Onbekend'."
        )
        st.dataframe(
            pd.DataFrame([
                {indeling: naam, "Stuks gereedschap": k["stuks"], "Snijkanten gebruikt": k["snijkanten"],
                 "Kosten": k["kosten"],
                 "Zonder prijs": ", ".join(sorted(k["zonder_prijs"]))}
                for naam, k in sorted(per.items(), key=lambda x: -x[1]["kosten"])
            ]),
            hide_index=True, width="stretch",
            column_config={
                indeling: st.column_config.TextColumn(pinned=True),
                "Stuks gereedschap": st.column_config.NumberColumn(format="%d"),
                "Snijkanten gebruikt": st.column_config.NumberColumn(format="%d"),
                "Kosten": st.column_config.NumberColumn(format="€ %.2f"),
            },
        )

# ---------------- Prijslijst ----------------
with tab_prijzen:
    mag_wijzigen = bool(st.session_state.get("is_beheerder"))
    st.caption(
        "Prijs per stuk (excl. btw). Alleen de beheerder past prijzen aan."
        if not mag_wijzigen else
        "Prijs per stuk (excl. btw). Leeg laten = geen prijs; die kosten tellen dan niet mee."
    )
    # Melding na opslaan (blijft staan na het herladen van de pagina)
    if st.session_state.get("gk_melding"):
        st.success(st.session_state.pop("gk_melding"))
    if not artikelen:
        st.info("Er is nog geen gereedschap in de lijst; het komt erbij zodra iemand het boekt "
                "of de lijst van de leverancier wordt ingelezen (hieronder).")
    else:
        st.caption(f"{len(artikelen)} gereedschappen in de lijst.")
        zoek = st.text_input("Zoeken in de prijslijst", placeholder="Code of omschrijving",
                             key="gk_zoek").strip().lower()
        tabel = pd.DataFrame([
            {"Code": a["code"], "Omschrijving": a.get("omschrijving") or "",
             "Prijs per stuk": prijzen.get(prijs_sleutel(a["code"])),
             "Prijs nageslepen": prijzen.get(prijs_sleutel(a["code"], True)),
             "Soort": a.get("soort") or None,
             "Wisselplaat": bool(a.get("is_wisselplaat")),
             "Snijkanten per plaat": a.get("snijkanten_per_plaat")}
            for a in artikelen
            if not zoek or zoek in str(a["code"]).lower()
            or zoek in str(a.get("omschrijving") or "").lower()
        ])
        if tabel.empty:
            st.info("Geen gereedschap gevonden met deze zoekterm.")
        else:
            # Prijzen als getal (ook als ze allemaal leeg zijn), anders zijn ze niet in te vullen
            for kolom in ("Prijs per stuk", "Prijs nageslepen"):
                tabel[kolom] = pd.to_numeric(tabel[kolom], errors="coerce").astype(float)
            soort_opties = soorten_gereedschap([a.get("soort") for a in artikelen])
            bewerkt = st.data_editor(
                tabel, hide_index=True, width="stretch", key="gk_prijzen",
                disabled=["Code", "Omschrijving"] if mag_wijzigen else True,
                column_config={
                    "Prijs per stuk": st.column_config.NumberColumn(
                        format="€ %.2f", min_value=0.0,
                        help="Bij een wisselplaat: prijs per plaat."),
                    "Prijs nageslepen": st.column_config.NumberColumn(
                        format="€ %.2f", min_value=0.0, help="Prijs van een nageslepen gereedschap."),
                    "Snijkanten per plaat": st.column_config.NumberColumn(format="%d", min_value=1, step=1),
                    "Soort": st.column_config.SelectboxColumn(options=soort_opties),
                },
            )
            if mag_wijzigen and st.button("Prijzen opslaan", type="primary"):
                def _getal(waarde):  # leeg of 0 = geen prijs
                    return None if pd.isna(waarde) or float(waarde) <= 0 else float(waarde)

                nieuw = {r["Code"]: (_getal(r["Prijs per stuk"]), _getal(r["Prijs nageslepen"]))
                         for _, r in bewerkt.iterrows()}
                try:
                    bewaar_prijzen({
                        c: p for c, p in nieuw.items()
                        if p != (prijzen.get(prijs_sleutel(c)), prijzen.get(prijs_sleutel(c, True)))
                    })
                except Exception as fout:
                    st.error(f"Opslaan is niet gelukt: {fout}")
                    st.stop()
                def _plaat(is_plaat, kanten):  # (wisselplaat?, snijkanten) in vaste vorm
                    return (bool(is_plaat), int(kanten) if is_plaat and kanten and not pd.isna(kanten) else None)

                plaat_oud = {a["code"]: _plaat(a.get("is_wisselplaat"), a.get("snijkanten_per_plaat"))
                             for a in artikelen}
                plaat_nieuw = {r["Code"]: _plaat(r["Wisselplaat"], r["Snijkanten per plaat"])
                               for _, r in bewerkt.iterrows()}
                wijzig = {c: v for c, v in plaat_nieuw.items() if v != plaat_oud.get(c)}
                if wijzig:
                    bewaar_wisselplaten(wijzig)
                soort_oud = {a["code"]: a.get("soort") or None for a in artikelen}
                soort_nieuw = {r["Code"]: (None if pd.isna(r["Soort"]) else r["Soort"])
                               for _, r in bewerkt.iterrows()}
                wijzig_soort = {c: v for c, v in soort_nieuw.items() if v != soort_oud.get(c)}
                if wijzig_soort:
                    bewaar_soorten(wijzig_soort)
                st.session_state["gk_melding"] = "Prijzen opgeslagen."
                st.rerun()

    # ---------------- Prijslijst van de leverancier importeren (alleen beheerder) ----------------
    if mag_wijzigen:
        st.divider()
        st.subheader("Prijslijst of gereedschapslijst importeren")
        st.caption(
            "Upload de prijslijst of de gereedschapslijst van de leverancier, bijv. Guhring (Excel "
            "of CSV). Je ziet eerst wat er verandert; pas na 'Overnemen' wordt het opgeslagen. "
            "Zonder prijzen (Kolom met prijs: (geen)) komt alleen het nieuwe gereedschap in de "
            "lijst. Gereedschap dat niet in het bestand staat blijft ongewijzigd."
        )
        bestand = st.file_uploader("Prijslijst of gereedschapslijst", type=["xlsx", "xls", "csv"], key="gk_import")
        if bestand is not None:
            try:
                lijst = lees_bestand(bestand.getvalue(), bestand.name)
            except Exception as fout:
                st.error(f"Het bestand is niet te lezen: {fout}")
                lijst = None
            if lijst is not None and not lijst.empty:
                kolommen = list(lijst.columns)
                r_code, r_naam, r_prijs = raad_kolommen(lijst)
                r_status = raad_status_kolom(lijst)
                c1, c2, c3, c4 = st.columns(4)
                kol_code = c1.selectbox("Kolom met code", kolommen,
                                        index=kolommen.index(r_code) if r_code else 0, key="gk_k_code")
                kol_naam = c2.selectbox("Kolom met omschrijving", [GEEN] + kolommen,
                                        index=([GEEN] + kolommen).index(r_naam) if r_naam else 0,
                                        key="gk_k_naam")
                kol_prijs = c3.selectbox("Kolom met prijs", [GEEN] + kolommen,
                                         index=([GEEN] + kolommen).index(r_prijs) if r_prijs else 0,
                                         key="gk_k_prijs")
                kol_status = c4.selectbox(
                    "Kolom met Nieuw / Nageslepen", [GEEN] + kolommen,
                    index=([GEEN] + kolommen).index(r_status) if r_status else 0, key="gk_k_status",
                    help="Bijv. 'Artikel status' in de export van de kast: Nieuw geeft de nieuwprijs, "
                         "Nageslepen de prijs na naslijpen. Een prijs van 0 telt niet.")
                r_barcode = raad_barcode(lijst)
                kol_barcode = st.selectbox(
                    "Kolom met het getal van de barcode (om doosjes te scannen)", [GEEN] + kolommen,
                    index=([GEEN] + kolommen).index(r_barcode) if r_barcode else 0, key="gk_k_barcode")
                uitkomst = vergelijk(lijst, kol_code, kol_naam, kol_prijs, artikelen, prijzen,
                                     kol_status, kol_barcode, laad_barcodes())
                if not uitkomst:
                    st.warning("Geen regels gevonden met deze kolommen.")
                else:
                    teller = pd.Series([r["status"] for r in uitkomst]).value_counts()
                    st.write("  ·  ".join(f"{n}: {a}" for n, a in teller.items()))
                    st.dataframe(
                        pd.DataFrame([
                            {"Status": r["status"], "Code": r["code"], "Omschrijving": r["omschrijving"],
                             "Barcode": (r["barcode"] + (" (nieuw)" if r["barcode_nieuw"] else "")) if r["barcode"] else "",
                             "Oude prijs": r["oud"], "Nieuwe prijs": r["nieuw"], "Verschil": r["verschil"],
                             "Oud nageslepen": r["oud_nageslepen"],
                             "Nieuw nageslepen": r["nieuw_nageslepen"]}
                            for r in sorted(uitkomst, key=lambda r: r["status"] == "Gelijk")
                        ]),
                        hide_index=True, width="stretch",
                        column_config={
                            "Oude prijs": st.column_config.NumberColumn(format="€ %.2f"),
                            "Nieuwe prijs": st.column_config.NumberColumn(format="€ %.2f"),
                            "Verschil": st.column_config.NumberColumn(format="€ %+.2f"),
                            "Oud nageslepen": st.column_config.NumberColumn(format="€ %.2f"),
                            "Nieuw nageslepen": st.column_config.NumberColumn(format="€ %.2f"),
                        },
                    )
                    te_doen = [r for r in uitkomst
                               if r["status"] in ("Nieuw", "Nieuwe prijs", "Duurder", "Goedkoper",
                                                  "Nageslepen prijs")
                               or r["barcode_nieuw"]]
                    if te_doen:
                        st.warning(
                            "Dit is alleen een voorbeeld: er is nog niets opgeslagen. Klik op "
                            "'Overnemen' om het gereedschap en de prijzen in de app te bewaren. "
                            "Daarna mag het bestand weg (kruisje).", icon=":material/info:")
                    if te_doen and st.button(f"Overnemen ({len(te_doen)})", type="primary",
                                             key="gk_overnemen", width="stretch"):
                        try:
                            with st.spinner("Bezig met opslaan..."):
                                neem_import_over(te_doen)
                        except Exception as fout:
                            st.error(f"Opslaan is niet gelukt: {fout}")
                        else:
                            st.session_state["gk_melding"] = (
                                f"{len(te_doen)} regels overgenomen en opgeslagen. Je kunt het "
                                "bestand nu weghalen (kruisje); alles staat in de prijslijst hierboven.")
                            st.rerun()
                    elif not te_doen:
                        st.info("Er is niets te wijzigen: alles staat al zo in de app.")
