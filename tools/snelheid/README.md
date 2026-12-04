# Speed test (snelheidstest)

Measures how fast a page of the app opens, with a fake database (never the
real Supabase). Used for every change, see
[Basic-Rules, Speed](../../Basic-Rules/README.md).

What it measures, on an emulated iPhone:
- how long the page is busy loading (BEZIG begin / eind);
- how often the page is built when opening it (1 is good);
- whether something jumps (VERSPRINGT) or fades (VAAG);
- the number of database queries per table;
- errors on the page and in the app.

The fake database (`nep/supabase`) waits 0.1 second per query, like the
internet, and has about 8,600 rows in orderhistorie, like the real table,
so fetching in parts of 1000 counts. Only made-up example data.

Run (needs Node with Playwright and Chromium, present in the Claude cloud
environment):

    tools/snelheid/meet.sh            # Dashboard
    tools/snelheid/meet.sh orders     # another page (name from the address bar)

Run it before and after a change and compare the figures.

Reference (December 2026, Dashboard, cache empty): busy about 2.8 seconds,
built once, 27 database queries (9 of them orderhistorie).
