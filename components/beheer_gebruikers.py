# Inhoud van de pagina Gebruikers onder Beheer (alleen beheerder):
# accounts aanmaken en bepalen welke pagina's iemand ziet.
import streamlit as st

from utils import gebruikers as gb
from utils.menu import PAGINAS, toewijsbare_paginas

PLAATSEN_TEKST = "Mag materiaal plaatsen (bakken, pallets en bundels op het Dashboard)"


def _label(bestand):
    kopje, titel, _uitleg = PAGINAS[bestand]
    return f"{kopje} › {titel}"


def _kies_paginas(sleutel, huidig):
    """Meerkeuzeveld met de pagina's; knop om alle pagina's in één keer te kiezen."""
    opties = toewijsbare_paginas()
    if sleutel not in st.session_state:
        st.session_state[sleutel] = gb.schone_paginas(huidig)

    def _alles():
        st.session_state[sleutel] = list(opties)

    st.multiselect("Pagina's die deze gebruiker ziet", opties, key=sleutel, format_func=_label)
    st.button("Alle pagina's kiezen", key=f"{sleutel}_alles", on_click=_alles)
    return st.session_state[sleutel]


ASSEMBLAGE_TEKST = "Mag assemblage afvinken (GW: bouw, spuit, afbouw, gereed; THG: start, gereed)"


VOLGEN_TEKST = "Mag orders volgen (eigen pushmeldingen)"
KLANTEN_TEKST = "Mag klanten uitnodigen (en hun leverdatums goedkeuren)"

HERSTEL_TEKSTEN = {
    "mag_bakken_herplaatsen": "Mag bakken herplaatsen (Dashboard: Nog te verplaatsen)",
    "mag_status_herstellen": "Mag status herstellen (Dashboard: bewerking terug op Gepland)",
}


def _herstel_vinkjes(sleutel, huidig):
    """De twee herstelrechten; None als de SQL nog niet is uitgevoerd."""
    if huidig is None:
        return None
    return {recht: st.checkbox(tekst, value=bool(huidig.get(recht)), key=f"{sleutel}_{recht}")
            for recht, tekst in HERSTEL_TEKSTEN.items()}


def _klaar(melding):
    st.session_state.melding_gebruikers = melding
    st.rerun()


def _nieuwe_gebruiker(assemblage, volgen, klanten, herstel):
    st.subheader("Nieuwe gebruiker")
    bestaand = st.checkbox("Het account bestaat al (alleen pagina's toewijzen)", key="gb_bestaand")
    email = st.text_input("E-mail", key="gb_email")
    wachtwoord = ""
    if not bestaand:
        wachtwoord = st.text_input(
            "Wachtwoord (minimaal 8 tekens)", type="password", key="gb_wachtwoord",
            autocomplete="new-password",
        )
    paginas = _kies_paginas("gb_nieuw_paginas", [])
    mag_stoppen = st.checkbox("Mag orders stoppen (alleen voor de tablet)", key="gb_nieuw_stoppen")
    mag_plaatsen = st.checkbox(PLAATSEN_TEKST, key="gb_nieuw_plaatsen")
    mag_assemblage = None
    if assemblage is not None:  # None: SQL nog niet uitgevoerd
        mag_assemblage = st.checkbox(ASSEMBLAGE_TEKST, key="gb_nieuw_assemblage")
    mag_volgen = None
    if volgen is not None:
        mag_volgen = st.checkbox(VOLGEN_TEKST, key="gb_nieuw_volgen")
    mag_klanten = None
    if klanten is not None:
        mag_klanten = st.checkbox(KLANTEN_TEKST, key="gb_nieuw_klanten")
    rechten = _herstel_vinkjes("gb_nieuw", None if herstel is None else {})
    if st.button("Gebruiker opslaan", type="primary", key="gb_opslaan"):
        if "@" not in email:
            st.warning("Vul een geldig e-mailadres in.")
        elif not bestaand and len(wachtwoord) < gb.MIN_WACHTWOORD:
            st.warning(f"Het wachtwoord moet minimaal {gb.MIN_WACHTWOORD} tekens hebben.")
        else:
            if not bestaand:
                try:
                    gb.maak_account(email, wachtwoord)
                except Exception as fout:
                    st.error(f"Account aanmaken mislukt: {fout}")
                    return
            gb.bewaar_paginas(email, paginas, mag_stoppen, mag_plaatsen, mag_assemblage, mag_volgen,
                              mag_klanten, rechten)
            for sleutel in ("gb_email", "gb_wachtwoord", "gb_nieuw_paginas", "gb_nieuw_stoppen", "gb_nieuw_plaatsen",
                            "gb_nieuw_assemblage", "gb_nieuw_volgen", "gb_nieuw_klanten",
                            *(f"gb_nieuw_{recht}" for recht in HERSTEL_TEKSTEN)):
                st.session_state.pop(sleutel, None)
            _klaar(f"{gb.schoon_email(email)} opgeslagen met {len(gb.schone_paginas(paginas))} pagina's.")


def _bestaande_gebruikers(rijen, assemblage, volgen, klanten, herstel):
    st.subheader("Gebruikers")
    if not rijen:
        st.caption("Nog geen gebruikers in de lijst.")
        return
    for rij in rijen:
        email = rij["email"]
        with st.expander(f"{email} — {len(gb.schone_paginas(rij['paginas']))} pagina's"):
            paginas = _kies_paginas(f"gb_p_{email}", rij["paginas"])
            mag_stoppen = st.checkbox(
                "Mag orders stoppen (alleen voor de tablet)",
                value=bool(rij.get("mag_stoppen")), key=f"gb_stop_{email}",
            )
            mag_plaatsen = st.checkbox(
                PLAATSEN_TEKST, value=bool(rij.get("mag_plaatsen")), key=f"gb_plaats_{email}",
            )
            mag_assemblage = None
            if assemblage is not None:
                mag_assemblage = st.checkbox(
                    ASSEMBLAGE_TEKST, value=assemblage.get(gb.schoon_email(email), False),
                    key=f"gb_assemblage_{email}",
                )
            mag_volgen = None
            if volgen is not None:
                mag_volgen = st.checkbox(
                    VOLGEN_TEKST, value=volgen.get(gb.schoon_email(email), False),
                    key=f"gb_volgen_{email}",
                )
            mag_klanten = None
            if klanten is not None:
                mag_klanten = st.checkbox(
                    KLANTEN_TEKST, value=klanten.get(gb.schoon_email(email), False),
                    key=f"gb_klanten_{email}",
                )
            rechten = _herstel_vinkjes(
                f"gb_herstel_{email}", None if herstel is None else herstel.get(gb.schoon_email(email), {})
            )
            kolom_a, kolom_b = st.columns(2)
            if kolom_a.button("Opslaan", key=f"gb_bewaar_{email}"):
                gb.bewaar_paginas(email, paginas, mag_stoppen, mag_plaatsen, mag_assemblage, mag_volgen,
                                  mag_klanten, rechten)
                _klaar(f"Pagina's van {email} opgeslagen.")
            if kolom_b.button("Toegang intrekken", key=f"gb_weg_{email}"):
                gb.trek_toegang_in(email)
                st.session_state.pop(f"gb_p_{email}", None)
                st.session_state.pop(f"gb_stop_{email}", None)
                st.session_state.pop(f"gb_plaats_{email}", None)
                st.session_state.pop(f"gb_assemblage_{email}", None)
                st.session_state.pop(f"gb_volgen_{email}", None)
                st.session_state.pop(f"gb_klanten_{email}", None)
                for recht in HERSTEL_TEKSTEN:
                    st.session_state.pop(f"gb_herstel_{email}_{recht}", None)
                _klaar(f"{email} ziet geen pagina's meer (het account blijft bestaan).")


def toon_gebruikers():
    if st.session_state.get("melding_gebruikers"):
        st.success(st.session_state.pop("melding_gebruikers"))
    if not st.secrets.get("SUPABASE_SERVICE_KEY"):
        st.info(
            "Nieuwe accounts aanmaken kan pas als SUPABASE_SERVICE_KEY in de secrets staat. "
            "Pagina's toewijzen aan een bestaand account kan al wel."
        )
    st.caption(
        "Wie niet in deze lijst staat, ziet geen pagina's. Finance-pagina's zijn alleen zichtbaar "
        "voor wie ook Finance-toegang heeft (FINANCE_EMAILS)."
    )
    rijen, fout = gb.laad_alle()
    if fout:
        st.error(f"De lijst met gebruikers is niet te lezen (is de SQL uitgevoerd?): {fout}")
        return
    assemblage = gb.laad_assemblage_rechten()
    volgen = gb.laad_volg_rechten()
    klanten = gb.laad_klant_rechten()
    herstel = gb.laad_herstel_rechten()
    _nieuwe_gebruiker(assemblage, volgen, klanten, herstel)
    st.divider()
    _bestaande_gebruikers(rijen, assemblage, volgen, klanten, herstel)
