NAME:          Rules - Rack fill-in form
BELONGS TO:    Skills/rack-fill-in-form.md

RULES:
- Place code = rack + section (2 digits) + level letter + place
  (2 digits), e.g. A01 01 B02, like the labels on the beams.
- Level A is the floor; levels go up B, C, D ... and are printed from
  top to bottom.
- Empty rack or section: the code gets blanks (____ / __) to fill in.
- Limits: 1-8 levels, 1-6 places per level, 1-6 lines per place,
  at most 50 sections (pages) at once; higher values are capped.
- "Tot en met" smaller than "van" or empty: only the "van" section.
- Nothing is saved: the page only makes the PDF.
