NAME:          Rules - PCE check
BELONGS TO:    Skills/pce-check.md

RULES:
- An operation is in the list if it was not (fully) completed in the
  app.
- Message "complete, no measurement report": only for machine group A
  to E (Draaien, Eisele - Emag, Frezen, Vertanden, Heugel productie);
  not for groups F to I (Overige, Wassen, Afpersen, Brootsen) and machines
  without a group. A report at any registration of the same operation
  counts.
- Message "Stap overgeslagen" (red): a step in group G, H or I that was not
  started in the app while the order went on (see
  Rules/skipped-steps.md).
- The check itself changes no data. The administrator can add a missing
  measurement report there and clear the list (see
  Rules/clear-old-data.md).
