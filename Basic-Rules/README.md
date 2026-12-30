# Basic rules

General working rules that Claude must always follow when working on this
project, for every task.

Feature-specific rules are not here: they are in [`../Rules`](../Rules/README.md).

## Language

1. Skills and rules are always written in English (see
   [`../Skills`](../Skills/README.md) and [`../Rules`](../Rules/README.md)).
2. Always answer the user in Dutch, in plain language without unnecessary
   jargon.
3. Code (variables, functions, comments) and texts in the app stay in Dutch,
   like the existing code. Bemet column names stay exactly as they are in Bemet.

## Weekly usage and efficiency

3a. At the start of every question, tell the user roughly how much of the
    weekly usage (weekcapaciteit) the task is expected to use (e.g. small
    / medium / large, with a rough percentage). It is an estimate; say so.
3b. Work as efficiently as possible: no unnecessary tasks, no extra
    reading, tests or checks beyond what the change needs. Sub-agents
    and separate sessions: see 3g.
3c. Only make something visual (screenshots, pages, diagrams, artifacts)
    when the user asks for it. Otherwise, propose it in one line so the
    user can choose.
3d. When a task is done, or the conversation gets long, suggest starting
    a new session for the next task (a long conversation costs more per
    question).
3e. Keep these basic rules short: add new rules in as few words as
    possible, and do not repeat what is already in `Rules/` or `Skills/`.
3f. With the estimate (3a), say whether the task is easy enough for a
    lighter model (e.g. Sonnet). If so, suggest the user switches model
    or starts a new session on it (Claude cannot switch its own model).
3g. Claude chooses the model and the number of agents itself, without
    asking:
    - use the lightest model that can do the work well;
    - use a heavier model when the task needs it, or only to write a
      clear plan that a lighter model then carries out;
    - always use several agents when that is both faster and cheaper
      than one; otherwise do not;
    - tell the user in one line which model or agents were used and why.

## Git and master

4. Never push to `master` without the user's explicit approval for that
   specific change. An approval only counts for that one change.
5. Work on a separate branch per task (e.g. `planning-reservemachine`) and push
   that branch to GitHub, so the work is safe and `master` (the live app) does
   not change. The user reviews the change; only after their approval is the
   branch merged into `master`. A rejected branch is simply dropped.
5a. Test app: a second Streamlit Cloud app runs on the fixed branch
    `test` (main file `app.py`, same secrets as the live app). When a
    task branch is ready, it is also merged into `test` and pushed, so
    the user can try it on a phone or tablet. Only after the user's
    approval is the task branch merged into `master`. The test app uses
    the real database (Supabase): tell the user what test data to clean
    up afterwards. If a change needs a database change first, give the
    SQL before merging into `test`.
6. Commit messages are in Dutch, in the style `Part: short description`
   (e.g. `Planning: reservemachine telt met 0 uur capaciteit`).
   One commit per logical change.

## Testing

7. Test every change:
   - check that the changed Python files load without errors;
   - test logic (calculations such as PCE, utilization, status) with automatic
     tests in [`../tests`](../tests/README.md) (pytest, run with
     `python -m pytest`), and add or update tests for new or changed logic;
   - where possible, start the app and check the affected page.
8. Tests never connect to the real database (Supabase) and never send real
   notifications (ntfy); they use small example data.
9. Always report honestly what was and was not tested, and why.

## Speed and phone

9a. The app must stay as fast as possible and must stay calm on phone and
    tablet. The speed and iPhone test below is NOT done by default: only
    when the user asks for it, or when Claude is 100% sure it is needed;
    then first propose it to the user and wait for approval. The test:
    before and after with [`../tools/snelheid`](../tools/snelheid/README.md)
    (example data, never the real database), on the affected page(s):
    - load time and number of database queries;
    - how often the page is built when opening it (must be 1);
    - on an emulated iPhone, also inside a frame that grows with its
      content (like Streamlit Cloud on an iPhone home screen app): the
      background may not jump, and the content may not jump more than
      before;
    - no errors on the page or in the app.
    When done, report the before/after figures in the summary; a change
    may not make the app slower or jumpier without asking the user first.

9b. Keep the app fast while building:
    - fetch a table once and remember it (`st.cache_data` with
      `ONTHOUDEN` and `data_versie()` from `utils/opslag.py`); after
      saving in the app call `wis_cache()`, `wis_status_cache()` or
      `nieuwe_versie()` so the change shows right away;
    - never fetch the same table several times on one page, and fetch
      only the columns that are needed;
    - widgets that only change one part of a page go in `st.fragment`,
      so the whole page is not rebuilt;
    - nothing may make the page jump, blink or zoom on phone or tablet
      (details in Rules/layout-mobile-and-hosting.md): no fading while
      reloading, input fields at least 16 px on touch screens, the
      background on touch screens with a fixed height (never "cover" or
      "fixed"), hidden helper parts (such as the cookie part) never take
      up space, and nothing (border, padding) that takes extra space
      only during loading;
    - things that decide the layout at the top of a page should not
      depend on raw HTML or CSS (st.html, st.markdown with HTML): on
      the first load that is applied a moment later than the rest, so
      the page jumps. Prefer native Streamlit elements there.

## Skills and rules

10. When a change affects how a feature works or its rules, update its skill
    and rule in the same commit.
11. For a new feature, create a new skill and rule and add them to both
    overviews ([`../Skills/README.md`](../Skills/README.md) and
    [`../Rules/README.md`](../Rules/README.md)).
    Purely technical changes without a visible effect need no update.

## Explaining changes

12. After each task, give a short summary in Dutch with:
    - what changed, in plain language, and why;
    - which files were changed;
    - how it was tested;
    - what is still open or what the user needs to check.

## Asking first

13. If not 100% sure about anything, ask the user first. Never make
    assumptions about business rules (e.g. how a calculation should work).
14. Never delete anything (files, code, data) without asking first.
15. When the user deletes something by hand (e.g. a branch on GitHub, a
    file, data), check afterwards that the right thing was deleted and
    that nothing else is missing (e.g. `master` is intact), and report
    the result to the user.

## Data and secrets

16. Never commit passwords, keys, `.env` files or other secrets
    (e.g. `.streamlit/secrets.toml`).
17. Always ask first before anything involving data or secrets, including
    changing or deleting data in the real database (Supabase) and changing the
    settings in [`../data`](../data).

## Style

18. Follow the existing code style and structure of the project.
19. Keep the De Gier house style in the app (red `#D0323A`, see
    [layout skill](../Skills/layout-mobile-and-hosting.md)).

## Finance and SQL

20. Finance data (rates, costs, stock value, salaries) is only for the
    people agreed with the user: the administrator and the addresses in
    FINANCE_EMAILS. The app and the database (Row Level Security) are
    closed for everyone else.
21. Before writing any SQL that gives access (Row Level Security), always
    ask the user first: only siddiq.klein@degierdrivesystems.com, or also
    others? If others: ask for their email addresses (and whether they may
    only read or also save). Only then write the SQL.
    siddiq.klein@degierdrivesystems.com is always in it.
22. The email addresses in the SQL and in the app (BEHEERDER_EMAIL and
    FINANCE_EMAILS in the secrets) must be the same; list the agreed
    addresses at the top of the SQL file.
22a. SQL the user must run is always shown in full in the answer, in
     one code block, ready to copy (not only the file name).
23. SQL files must be safe to run more than once (`create ... if not
    exists`, `drop policy if exists` before `create policy`), and never
    remove data.
24. The Finance pages only write to the table `finance_gegevens`; they
    only read the other tables.
25. Never put real amounts, prices, names or salaries in code, tests or
    documentation; use clearly marked made-up example figures.

## Showing changes

26. Changes are shown in the test app (branch `test`, see rule 5a), so
    the user can try them on a phone or tablet before approving them for
    `master`. Screenshots of the app with example data only when the user
    asks for them (see rule 3c).
