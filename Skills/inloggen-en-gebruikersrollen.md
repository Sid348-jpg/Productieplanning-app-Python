NAAM:          Inloggen en gebruikersrollen
CATEGORIE:     Inloggen en beheer
APP-VERSIE:    Python / Streamlit (eerder ook in React)
STATUS:        Klaar en werkend (lokaal en online)

DOEL:
Alleen eigen medewerkers kunnen de app gebruiken. De beheerder mag
gegevens importeren en wijzigen, collega's mogen alleen kijken.

GEBRUIKERS:
- Beheerder: inloggen, alles bekijken, importeren, wijzigen, verwijderen
- Collega: inloggen, alles bekijken, orders starten/stoppen en afkeur invullen

WERKING:
1. De gebruiker opent de app en ziet een inlogscherm (smal, in het midden).
2. De gebruiker vult e-mailadres en wachtwoord in.
3. De wachtwoordmanager van de browser/telefoon kan de inlog opslaan
   en automatisch invullen.
4. Met het vinkje "Ingelogd blijven" blijft de gebruiker 30 dagen ingelogd.
5. Na het inloggen laadt de app de gegevens uit de database.
6. De app controleert of de gebruiker de beheerder is:
   - Beheerder: het menu-item "Beheer (importeren)" is zichtbaar.
   - Collega: het menu-item "Beheer (importeren)" is niet zichtbaar.
7. Uitloggen gaat met de knop in de zijbalk.

INVOER:
- E-mailadres
- Wachtwoord
- Vinkje "Ingelogd blijven" (optioneel)

UITVOER:
- Toegang tot de app
- Menu dat past bij de rol (beheerder of collega)

REGELS:
- Zelf registreren is uitgezet; alleen de beheerder maakt accounts aan
  (via Supabase → Authentication).
- Alleen de beheerder mag schrijven in de database; ingelogde
  gebruikers mogen lezen (Row Level Security in Supabase).
- De app herkent de beheerder aan het e-mailadres BEHEERDER_EMAIL.
- Inloggegevens en sleutels staan nooit op GitHub.

TECHNIEK:
- Inloggen: Supabase Authentication
- Ingelogd blijven: streamlit-cookies-controller
  (cookie "pp_inlog" met refresh-token, 30 dagen geldig)
- Sleutels in .streamlit/secrets.toml:
  SUPABASE_URL, SUPABASE_KEY, BEHEERDER_EMAIL
- Online: dezelfde sleutels bij Secrets in Streamlit Community Cloud

BESTANDEN:
- app.py                   (inlogscherm, cookie, menu, uitlogknop)
- paginas/beheer.py        (alleen zichtbaar voor de beheerder)
- .streamlit/secrets.toml  (sleutels, staat niet op GitHub)
- .gitignore               (zorgt dat secrets.toml niet wordt geüpload)

GETEST:
- Inloggen als beheerder: Beheer zichtbaar
- Inloggen als collega: Beheer niet zichtbaar, gegevens wel zichtbaar
- Online op Streamlit Cloud, telefoon en tablet