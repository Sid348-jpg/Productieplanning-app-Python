NAME:          Rules - PCE check
BELONGS TO:    Skills/pce-check.md

RULES:
- An operation is in the list if it was not (fully) completed in the
  app.
- Message "complete, no measurement report": only for machine group A
  to E (Draaien, Eisele - Emag, Frezen, Vertanden, Heugel productie);
  not for group F (Overige) and machines without a group.
- Message "Stap overgeslagen" (red): a group F step that was not
  started in the app while the order went on (see
  Rules/skipped-steps.md).
- The check does not change any data; it is only an overview.
