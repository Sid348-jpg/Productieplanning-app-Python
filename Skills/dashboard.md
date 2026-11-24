NAAM:          Dashboard
CATEGORIE:     Overzicht
APP-VERSIE:    Python / Streamlit (eerder ook in React)
STATUS:        Python-versie: nog te bouwen (pagina bevat alleen de
               titel "Dashboard"). React-versie: werkte met tegels.

DOEL:
Eén startpagina met de belangrijkste cijfers in tegels. Met één klik op
een tegel ga je naar de pagina met de details.

GEBRUIKERS:
- Beheerder en collega's: zien in één oogopslag hoe het ervoor staat

WERKING (zoals gewenst):
1. Na het inloggen opent de gebruiker de pagina "Dashboard".
2. Het Dashboard toont tegels met de belangrijkste cijfers.
3. De gebruiker klikt op een tegel en gaat naar de bijbehorende pagina.

INVOER:
- Gegevens van de andere pagina's (orders, voorraad, planning,
  afkeur, PCE, controle)

UITVOER:
- Tegels met kerncijfers, klikbaar naar de detailpagina

REGELS:
- Elke tegel is klikbaar en opent de bijbehorende pagina.
- Tegel Afkeur toont: afkeur %, aantal afkeur en afkeurkosten
  (kosten op basis van kostprijs).

TECHNIEK:
- Menu en navigatie: st.navigation in app.py

BESTANDEN:
- paginas/dashboard.py    (nu alleen: st.title("Dashboard"))
- app.py                  (menu en navigatie)

GETEST:
- In de React-versie: klikbare tegels met o.a. de tegel Afkeur,
  werkte op telefoon en tablet.
- In de Python-versie: nog niets te testen.

NOG TE BOUWEN (Python-versie):
- Tegels overnemen uit de React-versie (o.a. tegel Afkeur)
- Tegels klikbaar maken naar de bijbehorende pagina
- Tegel PCE (gemiddelde PCE)
- Tegel openstaande controles (aantal uit de tab Controle)