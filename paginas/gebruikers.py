# Pagina Gebruikers onder Beheer (alleen beheerder):
# accounts aanmaken en bepalen welke pagina's iemand ziet.
import streamlit as st

from components.beheer_gebruikers import toon_gebruikers
from utils import kaart_stijl as ks
from utils.menu import pagina_kop

if not st.session_state.get("is_beheerder"):
    st.error("Deze pagina is alleen voor de beheerder.")
    st.stop()

ks.pagina_stijl()
pagina_kop("paginas/gebruikers.py")

toon_gebruikers()
