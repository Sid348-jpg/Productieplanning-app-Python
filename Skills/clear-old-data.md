NAME:          Clear old data
CATEGORY:      Administration
APP VERSION:   Python / Streamlit
STATUS:        Built; tested with example data only

GOAL:
Keep lists short: delete old data that does not have to be kept forever.

USERS:
- Administrator only

HOW IT WORKS:
1. On Gegevensbeheer (tab Controle), Storingen & onderhoud or Wekelijks
   onderhoud, turn on "Lijst leegmaken (beheerder)".
2. Choose the date; the app shows how much will be deleted and what stays.
3. Tick "Ja, definitief verwijderen" and click "Definitief verwijderen".

RULES:         see Rules/clear-old-data.md

TECHNICAL:
- Deletes from order_starts, afkeur_registraties, storingen and
  onderhoud_controles, and the buckets meetrapporten, storingsfotos and
  onderhoudsfotos. Uses the existing delete rights (Row Level Security).

FILES:
- components/leegmaken.py  (the block on the page)
- utils/leegmaken.py       (what may be deleted, and deleting)
- paginas/beheer.py, paginas/storingen.py, paginas/onderhoud.py
- tests/test_meetrapporten_en_leegmaken.py
