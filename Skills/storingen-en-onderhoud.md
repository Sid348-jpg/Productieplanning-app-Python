NAAM:          Storingen en onderhoud
CATEGORIE:     Productie
APP-VERSIE:    Python / Streamlit (alleen in de Python-versie)
STATUS:        Klaar en werkend (lokaal en online, ook telefoon/tablet)

DOEL:
Vastleggen wanneer een machine stilstaat door een storing (ongeplande
stilstand) of onderhoud (geplande stilstand). De app gebruikt dit voor
de status van orders, de capaciteit in de planning en het stoppen van
lopende orders, en laat zien hoeveel stilstand er is geweest.

GEBRUIKERS:
- Melders (e-mailadressen in STORING_MELDERS): melden, bijwerken en
  verwijderen
- Iedereen die is ingelogd: bekijkt de meldingen

WERKING:
1. De gebruiker opent de pagina "Storingen" (🛠️).
2. Bovenaan staan drie tegels: ongeplande stilstand (dagen), geplande
   stilstand (dagen) en het aantal open meldingen.
3. Filters: periode (Dit jaar, Deze maand, Deze week, Alles),
   machinegroep en bewerkingsplaats.
4. De melder klikt op "+ Stilstand melden" en vult in:
   - bewerkingsplaats; bij DR0042/DR0043 ook de machine
     (één van de twee of "Beide")
   - soort: Ongeplande stilstand (Storing) of Geplande stilstand
     (Onderhoud)
   - oorzaak (lijst hangt af van de soort) en omschrijving
   - starttijd, en eventueel al de eindtijd (bijv. gepland onderhoud)
   - gemeld door, status (Open / In behandeling / Opgelost)
   - foto's en bestanden (bijv. monteursrapport)
5. Na Melden: lopende orders op die machine worden automatisch
   gestopt en de statussen in de app worden direct ververst.
6. Meldingen staan als kaartjes onder "Open meldingen" en
   "Afgesloten meldingen" (Opgelost). Met "Bijwerken" kan een melding
   aangepast, afgesloten of verwijderd worden.

INVOER:
- Meldingen van de melders
- Lijst bewerkingsplaatsen en machines (data/bewerkingsplaatsen.py,
  data/machines.py)
- Lopende orders (order_starts)

UITVOER:
- Tabel storingen in Supabase (soort, status, start/eind, machine,
  oorzaak, omschrijving, gemeld door, foto's)
- Foto's/bestanden in Supabase-opslag "storingsfotos"
- Gestopte lopende orders
- Gebruikt door: status op Planning/Orders/Voorraad, capaciteit in de
  Productieplanning, regels "Nu in storing/onderhoud" boven de
  planning, stilstand op het Dashboard

REGELS:        zie Rules/storingen-en-onderhoud.md

TECHNIEK:
- Meldvenster en bijwerkvenster: st.dialog
- Status en capaciteit: utils/status.py (_stilstanden, _nu_in_storing,
  _onderhoud_in_week, beschikbaar_deel, stilstand_nu)
- Werktijd: utils/werktijd.py
- Statussen 5 minuten onthouden; wis_status_cache() na elke wijziging

BESTANDEN:
- paginas/storingen.py          (pagina, melden, bijwerken, orders stoppen)
- utils/status.py               (status en capaciteit uit de meldingen)
- data/machines.py              (machines per bewerkingsplaats)
- data/bewerkingsplaatsen.py    (groepen en volgorde)
- paginas/planning.py           (regels "Nu in storing/onderhoud")

NOG TE CONTROLEREN (skill is achteraf geschreven):
- Melden, bijwerken, afsluiten en verwijderen werken
- Lopende orders worden gestopt bij een open melding
- Status Storing/Onderhoud verschijnt in de planning
- Afgerond onderhoud geeft geen 🔧 meer
