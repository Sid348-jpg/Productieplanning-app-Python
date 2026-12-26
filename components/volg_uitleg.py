# Uitleg bij orders volgen: de eigen ntfy-kanaalnaam en hoe je je abonneert.
import streamlit as st

from utils.volg_opslag import eigen_kanaal


def volg_uitleg(wanneer="Meldingen: gestart, leverdatum gewijzigd en gereed. Daarna stopt het volgen."):
    # Uitklapblok, geen popover: op de telefoon viel een popover buiten beeld en kon je niet scrollen
    with st.expander("Meldingen instellen", icon=":material/notifications:"):
        st.markdown("Eenmalig: abonneer op jouw eigen kanaal. Deel de naam niet; "
                    "wie hem kent kan meelezen.")
        try:
            st.code(eigen_kanaal(), language=None, wrap_lines=True)
        except Exception as fout:
            st.error(f"Kanaal niet opgehaald: {fout}")
            return
        st.markdown("- **Telefoon**: app ntfy, tik op +, vul de naam in.\n"
                    "- **Pc**: ga in Edge of Chrome naar ntfy.sh/app, *Subscribe to topic*, "
                    "vul de naam in en sta meldingen toe.")
        st.caption(wanneer)
