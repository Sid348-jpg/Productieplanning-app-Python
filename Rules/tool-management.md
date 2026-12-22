NAME:          Rules - Tool management (Gereedschapsbeheer)
BELONGS TO:    Skills/tool-management.md

RULES:
- A holder number is unique (case-insensitive). Two identical holders get
  a follow-up number, e.g. 4711-2.
- A holder is always in exactly one place: a milling machine with a
  magazine number, or the Kardex with drawer and position.
- One holder per place; a taken place is refused with the holder that is
  there.
- Everyone logged in may read and move (moves are saved with who and when,
  through the database function gereedschap_houder_verplaats).
- Adding, changing and deleting: administrator and users with the right
  mag_gereedschap (Row Level Security).
