NAAM:          PCE-controle
CATEGORIE:     Prestaties
APP-VERSIE:    Python / Streamlit (eerder ook in React)
STATUS:        Klaar en werkend (lokaal en online)

DOEL:
Laten zien welke orders niet (volledig) zijn afgerond in de app. Zo kan
de beheerder monitoren of de operators de app netjes invullen en goed
gebruiken, zodat de PCE en de afkeurcijfers kloppen.

GEBRUIKERS:
- Beheerder: controleert de lijst en spreekt operators aan
- Collega's: kunnen de lijst bekijken

WERKING:
1. De gebruiker opent de pagina "PCE" en kiest de tab "Controle".
2. De app loopt alle bewerkingen met starts, stops en gereedmeldingen
   langs.
3. Bewerkingen waar iets ontbreekt of niet klopt komen in de lijst,
   met per regel: productieordernummer, artikelnummer,
   bewerkingsplaats en de melding (wat er ontbreekt).
4. Als het probleem is opgelost (bijv. meetrapport toegevoegd of order
   gestopt), verdwijnt de regel uit de lijst.

INVOER:
- Starts en stops (Supabase-tabel "order_starts")
- Afkeurregistraties en meetrapporten
  (Supabase-tabel "afkeur_registraties")
- Machinegroepen (vaste lijst bewerkingsplaatsen)

UITVOER:
- Lijst met openstaande controles per bewerking, met de reden

REGELS:
- Een bewerking staat in de lijst als ze niet (volledig) is afgerond
  in de app.
- Melding "gereed, geen meetrapport": alleen voor machinegroep A t/m D
  (Draaien, Eisele - Emag, Frezen, Vertanden - Kasto - Boren);
  niet voor groep E (Overige) en machines zonder groep.
- De controle verandert niets aan de gegevens; het is alleen een
  overzicht.

TECHNIEK:
- Controleregels: utils/controle.py

BESTANDEN:
- paginas/pce.py          (tab Controle)
- utils/controle.py       (bepaalt welke bewerkingen in de lijst komen)

GETEST:
- Gereedmeldingen zonder meetrapport (groep A-D) komen in de lijst
- Lijst werkt online

NOG TE CONTROLEREN:
- Welke andere meldingen in utils/controle.py staan (bijv. gestart
  maar niet gestopt), zodat die hier ook beschreven kunnen worden.

NOG TE BOUWEN:
- Dashboard-tegel met het aantal openstaande controles.