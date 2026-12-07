NAME:          Rules - Tool consumption (Gereedschapsverbruik)
BELONGS TO:    Skills/tool-consumption.md

RULES:
- Source: the weekly export of the Gühring TM cabinet. The cabinet
  registers the withdrawals; the program does not book anything
  itself (choice of the user, December 2026).
- Costs are actual consumption: quantity × price from the export
  (column "Totale kosten [€]"; if missing, Prijs1 × Total Quantity).
  No theoretical costs from tool life.
- A negative quantity is a return. "Kosten (netto)" and "Netto" are
  withdrawals minus returns. "Uit" counts only positive quantities,
  "Retour" only negative ones (as positive number).
- Tracked per kind of tool (cabinet number "Artikel"), in quantities;
  not per single tool.
- Week of an export: proposed as the ISO week of the day before the
  date dd-mm-jjjj in the file name (export of Monday 30-11-2026 =
  week 48, confirmed by the user). Without a date in the name: the
  week before today. The user can always change it before saving.
- One export per week. Several exports can be imported at once. New
  weeks are added; all stored weeks stay. A week that was already
  imported is skipped, unless the user ticks "Ja, bestaande weken
  vervangen": then only that week is replaced. Two files for the same
  week in one import are refused (nothing is saved). Nothing is
  counted twice.
- The line without Artikel is the total of the export. When the lines
  do not add up to that total (difference more than € 0,05) a warning
  is shown; saving is still possible.
- Per tool, description, supplier number and price shown are those of
  the last week in which it appears. "Prijs veranderd" compares the
  first and last price above 0 in the chosen period.
- Share (Aandeel) = costs of the tool / net costs of all tools in the
  period.
- Prices may be stored in the local data file (agreed with the user),
  but never in code, tests, documentation or GitHub: gegevens/ and
  *.db are in .gitignore. Tests use made-up example data.
- Deleting a week needs a confirmation tick.
- Separate from the online app: no Supabase, no app login.
- On the laptop itself no password is needed. From any other device
  (phone, other computer) a password is required; without a password
  set, network access is closed. The password is set (or removed) only
  on the laptop itself (tab Telefoon), at least 6 characters, and
  stored only as a salted hash. A wrong password waits 1 second.
- Access from outside the company only through Tailscale (the user's
  own private network), never by putting the program on the internet
  or opening a port. A device through Tailscale also needs the
  password.
- After logging in, a phone has the same possibilities as the laptop,
  except the tab Telefoon.
