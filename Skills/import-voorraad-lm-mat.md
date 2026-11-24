NAAM:          Import voorraad (LM_MAT)
CATEGORIE:     Imports
APP-VERSIE:    Python / Streamlit (eerder ook in React)
STATUS:        Klaar en werkend (lokaal en online)

DOEL:
De actuele voorraad en de prijzen van alle artikelen uit Bemet in de app
zetten. De voorraad wordt gebruikt op de Voorraad-pagina, de kostprijs
voor het berekenen van de afkeurkosten in euro's.

GEBRUIKERS:
- Beheerder: importeert het bestand
- Collega: ziet het resultaat op de Voorraad-pagina en in de afkeurkosten

WERKING:
1. De beheerder maakt in Bemet de export LM_MAT als txt-bestand.
2. De beheerder opent in de app de pagina "Beheer (importeren)".
3. Bij de import voor de voorraad staat welk bestand geladen moet worden
   (LM_MAT.txt).
4. De beheerder kiest het bestand.
5. De app leest alle regels en zet ze om naar artikelen.
6. De app bewaart de voorraad in de database. De vorige voorraad wordt
   helemaal vervangen.
7. De app toont een melding met het aantal ingelezen artikelen.

INVOER:
- Bestand LM_MAT.txt (export uit Bemet, txt, geen xlsx)
- Gebruikte kolommen: Artikel nummer, Artikel Omschrijving, Min.Voorr,
  Voorraad, Reserveringen, Kostprijs, Verkoopprijs
- In het bestand staan ook: LevTijd, Leverancier, Afvalpercentage,
  Bestel hvh, Bestelnummer, Gewijzigd door, Tekeningnummer

UITVOER:
- Lijst met artikelen (ongeveer 1100 stuks) met per artikel:
  artikelnummer, omschrijving, voorraad, reserveringen, minimum,
  kostprijs, verkoopprijs
- Gebruikt door: Voorraad-pagina, Afkeur-pagina (kosten), Dashboard

REGELS:
- Alleen de beheerder mag importeren.
- Een nieuwe import vervangt de hele vorige voorraad (geen samenvoegen).
- Bedragen staan in het bestand als "€ 3,4798" (euroteken, komma,
  4 decimalen); de app zet ze om naar getallen.
- Afkeurkosten worden berekend met de kostprijs, niet met de verkoopprijs.
- De verkoopprijs wordt wel ingelezen, maar niet getoond op de
  Voorraad-pagina.

TECHNIEK:
- Inlezen en omzetten: utils/importeren.py
- Opslag: Supabase-tabel "gegevens", regel met naam "voorraad"
  (data als jsonb)
- Laden in de app: utils/opslag.py (laad_gegevens)

BESTANDEN:
- paginas/beheer.py      (importknop voor LM_MAT)
- utils/importeren.py    (leest en zet LM_MAT.txt om)
- utils/opslag.py        (bewaren en laden uit Supabase)
- paginas/voorraad.py    (toont de voorraad)

GETEST:
- Import van LM_MAT.txt: ruim 1100 artikelen ingelezen
- Kostprijs en verkoopprijs staan in Supabase
- Voorraad-pagina toont de nieuwe gegevens, ook online en op telefoon