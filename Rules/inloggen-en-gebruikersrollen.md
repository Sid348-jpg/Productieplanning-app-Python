NAAM:          Regels - Inloggen en gebruikersrollen
HOORT BIJ:     Skills/inloggen-en-gebruikersrollen.md

REGELS:
- Zelf registreren is uitgezet; alleen de beheerder maakt accounts aan
  (via Supabase → Authentication).
- Alleen de beheerder mag schrijven in de database; ingelogde
  gebruikers mogen lezen (Row Level Security in Supabase).
- De app herkent de beheerder aan het e-mailadres BEHEERDER_EMAIL.
- Inloggegevens en sleutels staan nooit op GitHub.
