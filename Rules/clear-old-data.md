NAME:          Rules - Clear old data
BELONGS TO:    Skills/clear-old-data.md

RULES:
- Only the administrator sees the switch "Lijst leegmaken". The data is
  really deleted (agreed with the user), up to and including a chosen
  date (default: 30 days ago), after a tick; it cannot be undone.
- Controle (Gegevensbeheer): all bookings of the orders in the list are
  deleted (starts/stops, completion reports and scrap, measurement
  reports), always for the whole order. An order stays if it is still
  open in Bemet (order list or weekly load), has a running operation or
  has a booking after the date. Without the Bemet lists nothing can be
  deleted. Deleted orders no longer count in PCE, scrap and times.
- Storingen & onderhoud: only closed reports with an end date; reports
  that belong to a weekly check stay (they decide the machine colour).
- Wekelijks onderhoud: the last check of every machine stays.
- Not offered on Non-conformiteiten, PCE, Tijdsanalyse, Gereedschap test
  and Machinebenutting (history is the purpose), on lists that an import
  replaces, or for the places on the floor plan (used by the PCE route).
  Overgeslagen stappen is emptied through Controle (same bookings).
- Rows are deleted first, then the files.
