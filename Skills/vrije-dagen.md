NAAM:          Vrije dagen
CATEGORIE:     Beheer
APP-VERSIE:    Python / Streamlit (alleen in de Python-versie)
STATUS:        Klaar en werkend (lokaal en online)

DOEL:
Dagen waarop niet wordt gewerkt (verplichte vrije dagen, feestdagen,
brugdagen) vastleggen, zodat de app daar rekening mee houdt bij het
rekenen met werktijd, vooral in de PCE.

GEBRUIKERS:
- Beheerder: vult de vrije dagen in en past ze aan
- Collega: merkt het alleen in de uitkomst (PCE telt die dagen niet mee)

WERKING:
1. De beheerder opent in de app de pagina "Beheer (importeren)".
2. De beheerder kiest de tab "Vrije dagen".
3. Er staat een invultabel met de vrije dagen.
4. De beheerder kan:
   - zelf regels toevoegen, wijzigen of verwijderen in de tabel
   - een lijst uit Excel kopiëren en in de tabel plakken
5. De beheerder slaat de tabel op; de vrije dagen gaan naar de database.
6. Bij het berekenen van de PCE slaat de app de vrije dagen over.

INVOER:
- Datum van de vrije dag
- Omschrijving (bijv. Kerst, brugdag)

UITVOER:
- Lijst met vrije dagen in de database
- Gebruikt door: PCE-berekening (werktijd, wachttijd, voorbereiding)

REGELS:
- Alleen de beheerder mag vrije dagen invullen of wijzigen.
- Soorten vrije dagen: verplichte vrije dagen, feestdagen, brugdagen.
- Een vrije dag telt als nul werktijd, net als nacht en weekend.
- Vrije dagen komen bovenop het vaste werkrooster:
  - ma-do 06:00-22:45, vrijdag 06:00-22:00, elke dag 2 uur pauze
  - laatste 2 weken van het jaar alleen dagdienst, 38 uur per week

TECHNIEK:
- Opslag: Supabase-tabel "vrije_dagen"
  (ingelogden lezen, alleen beheerder schrijft)
- Rekenen met werktijd: utils/werktijd.py
- Vast werkrooster: data/werktijden.py

BESTANDEN:
- paginas/beheer.py     (tab "Vrije dagen" met invultabel)
- utils/werktijd.py     (rekent werktijd, slaat vrije dagen over)
- data/werktijden.py    (vast werkrooster)
- utils/pce.py          (gebruikt de werktijd in de PCE)

GETEST:
- Vrije dagen invullen en plakken uit Excel werkt
- PCE slaat de vrije dagen over