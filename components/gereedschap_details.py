# Venster met alle gegevens van één gereedschapstest (pagina Gereedschap testen).
# Hier wordt ook de benchmark ingesteld.
import streamlit as st

from components.gereedschap_wijzigen import wijzigen
from utils import gereedschap_berekening as bk
from utils import gereedschap_keuzes as kz
from utils import gereedschap_opslag as op

# Velden die in het venster getoond worden: (veld, label, eenheid)
ALGEMEEN = [
    ("bewerking", "Bewerking", ""),
    ("soort_bewerking", "Soort bewerking", ""),
    ("vertand_product", "Product", ""),
    ("datum", "Datum", ""),
    ("artikelnummer", "Artikelnummer", ""),
    ("bewerkingsplaats", "Machine", ""),
    ("materiaal", "Materiaal", ""),
    ("seriegrootte", "Seriegrootte", "stuks"),
    ("leverancier", "Leverancier", ""),
    ("gereedschap_type", "Type gereedschap", ""),
    ("gereedschap", "Gereedschap / code", ""),
    ("omschrijving", "Omschrijving", ""),
    ("houder", "Type houder", ""),
    ("operator", "Operator", ""),
    ("verkoper", "Verkoper", ""),
    ("ingevoerd_door", "Ingevoerd door", ""),
]
RESULTATEN = [
    ("aantal_snijkanten", "Aantal snijkanten", ""),
    ("prijs", "Prijs", "€"),
    ("aantal_wisselplaten", "Aantal wisselplaten in de body", ""),
    ("prijs_freesbody", "Prijs freesbody", "€"),
    ("levensduur_freesbody", "Levensduur freesbody", "stuks"),
    ("cyclustijd_sec", "Gemeten cyclustijd", "sec"),
]


def _tekst(waarde):
    """Getal in Nederlandse notatie zonder overbodige nullen."""
    if isinstance(waarde, float):
        waarde = f"{waarde:,.3f}".rstrip("0").rstrip(".")
        return waarde.replace(",", "X").replace(".", ",").replace("X", ".")
    return str(waarde)


def _lijst(test, velden):
    regels = []
    for veld, label, eenheid in velden:
        waarde = test.get(veld)
        if waarde in (None, ""):
            continue
        tekst = _tekst(waarde)
        if eenheid == "€":
            tekst = f"€ {tekst}"
        elif eenheid:
            tekst = f"{tekst} {eenheid}"
        regels.append(f"- **{label}:** {tekst}")
    if regels:
        st.markdown("\n".join(regels))
    else:
        st.caption("Niets ingevuld.")


def _benchmark_instellen(test, tests):
    nu_benchmark = bool(test.get("is_benchmark"))
    is_bm = st.toggle(
        "Dit is ons huidige gereedschap (benchmark)", value=nu_benchmark,
        key=f"gt_det_bm_{test['id']}",
    )
    if is_bm != nu_benchmark:
        op.zet_benchmark(test["id"], is_bm)
        if is_bm:
            vervangen = op.maak_enige_benchmark(test, tests)
            if vervangen:
                st.session_state.gt_melding = "Benchmark ingesteld." + op.melding_vervangen(vervangen)
        st.rerun()

    opties = op.benchmarks(tests, test.get("bewerking"), behalve=test["id"],
                           soort=test.get("soort_bewerking"))
    huidig = op.benchmark_van(tests, test)
    if huidig and huidig not in opties:
        opties.append(huidig)  # vergeleken met een test die geen benchmark meer is
    opties = [None] + opties
    nieuw = st.selectbox(
        "Vergelijk met benchmark", opties,
        index=opties.index(huidig) if huidig else 0,
        format_func=lambda t: "Geen benchmark" if t is None else op.benchmark_label(t),
        key=f"gt_det_vergelijk_{test['id']}",
    )
    nieuw_id = nieuw["id"] if nieuw else None
    if str(nieuw_id) != str(test.get("benchmark_id")):
        op.zet_vergelijk_met(test["id"], nieuw_id)
        st.rerun()
    return huidig


def _score(test, bm):
    if not bm:
        st.caption("Niet vergeleken met een benchmark.")
        return
    eenheden = {"Standtijd": ("stuks", 0), "Kosten/stuk": ("€", 3),
                "Tijd": ("sec", 1), "Q": ("cm³/min", 1)}
    kolommen = st.columns(2)
    for i, (naam, functie, hoger_beter) in enumerate(bk.SCORE_KOLOMMEN):
        waarde = functie(test)
        pct = bk.verschil_procent(waarde, functie(bm))
        eenheid, dec = eenheden[naam]
        tekst = "-" if waarde is None else (
            f"{waarde:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
            + f" {eenheid}"
        )
        with kolommen[i % 2]:
            st.metric(
                naam, tekst,
                delta=None if pct is None else f"{pct:+.0f}% t.o.v. benchmark",
                delta_color="normal" if hoger_beter else "inverse",
            )


def _rapport(test, tests):
    """PDF-rapport maken en downloaden, en mailen via het eigen mailprogramma."""
    from utils import gereedschap_export as ex

    st.markdown("##### Rapport naar de leverancier")
    sleutel = f"gt_pdf_{test['id']}"
    if st.button("PDF-rapport maken", icon=":material/picture_as_pdf:",
                 key=f"gt_pdf_maak_{test['id']}", width="stretch"):
        client = st.session_state.supabase
        logo_pad = next((l.get("logo_pad") for l in op.laad_leveranciers()
                         if l["naam"] == test.get("leverancier")), None)
        with st.spinner("Rapport maken..."):
            try:
                st.session_state[sleutel] = ex.pdf_rapport(
                    test, tests,
                    lambda pad: client.storage.from_(op.BUCKET).download(pad), logo_pad)
            except Exception as fout:
                st.error(f"Rapport maken mislukt: {fout}")
    if st.session_state.get(sleutel):
        st.download_button(
            "PDF downloaden", icon=":material/download:", data=st.session_state[sleutel],
            file_name=ex.bestandsnaam(test, "pdf"), mime="application/pdf",
            on_click="ignore", width="stretch", type="primary",
            key=f"gt_pdf_download_{test['id']}",
        )

    adres = st.text_input("E-mailadres leverancier", placeholder="naam@leverancier.nl",
                          key=f"gt_mail_{test['id']}").strip()
    onderwerp, tekst = ex.mail_tekst(test, tests, st.session_state.get("gebruiker") or "")
    with st.container(key="groen_mail"):
        st.link_button("Mail openen", icon=":material/mail:", width="stretch",
                       url=ex.mailto_link(adres, onderwerp, tekst),
                       disabled=not ex.is_email(adres))
    st.caption("Je eigen mailprogramma opent met het adres, onderwerp en een korte tekst. "
               "Voeg de gedownloade PDF zelf als bijlage toe.")


@st.dialog("Gereedschapstest", width="large")
def test_details(test, tests):
    """Alle gegevens van een test, de score en de foto's."""
    logo = op.logo_link(test.get("leverancier"))
    if logo:
        st.image(logo, width=140)
    st.subheader(op.benchmark_label(test))

    st.markdown("##### Benchmark")
    bm = _benchmark_instellen(test, tests)

    st.markdown("##### Score t.o.v. benchmark")
    _score(test, bm)

    st.markdown("##### Algemeen")
    _lijst(test, ALGEMEEN)

    st.markdown("##### Snijgegevens")
    from utils.gereedschap_export import extra_snij_regels
    snij = [(veld, label, "") for veld, label, _, _ in kz.velden_voor(test)]
    if bk.gebruikt_snedes(test):
        snij = [v for v in snij if v[0] not in kz.SNEDE_VELDEN]
    _lijst(test, snij)
    if extra_snij_regels(test):
        st.markdown("\n".join(f"- {r}" for r in extra_snij_regels(test)))

    st.markdown("##### Resultaten")
    standtijd = test.get("standtijd")
    if standtijd not in (None, ""):
        st.markdown(f"- **Standtijd per snijkant:** {_tekst(standtijd)} "
                    f"{test.get('standtijd_eenheid') or 'stuks'}")
    _lijst(test, RESULTATEN)
    per_serie = bk.kosten_per_serie(test)
    if per_serie is not None:
        st.markdown(f"- **Prijs gereedschap per serie:** € {_tekst(round(per_serie, 2))}")

    parameters = test.get("parameters") or {}
    if parameters:
        st.markdown("##### Extra parameters")
        st.markdown("\n".join(f"- **{k}:** {v}" for k, v in parameters.items()))

    if test.get("opmerkingen"):
        st.markdown("##### Opmerkingen")
        st.write(test["opmerkingen"])

    fotos = test.get("fotos") or []
    if fotos:
        st.markdown("##### Foto's")
        kolommen = st.columns(2)
        for i, pad in enumerate(fotos):
            link = op.maak_link(pad)
            with kolommen[i % 2]:
                if link:
                    st.image(link, width="stretch")
                else:
                    st.caption("Foto niet te laden.")

    st.divider()
    _rapport(test, tests)
    with st.expander("Wijzigen of verwijderen"):
        wijzigen(test)
