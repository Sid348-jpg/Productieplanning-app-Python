NAME:          Utilization
CATEGORY:      Performance
APP VERSION:   Python / Streamlit (previously also in React)
STATUS:        Done and working (local and online)

GOAL:
See what percentage of the capacity per machine was actually used
(produced). This shows which machines run well and which need more
attention.

USERS:
- Administrator and colleagues: view the utilization per machine

HOW IT WORKS:
1. The user opens the page "Benutting".
2. At the top are the filters:
   - machine group (or all groups)
   - work center (or all machines)
3. Per work center (machine) the app shows per week:
   - produced hours
   - capacity (WeekCapa)
   - utilization in %
   - a bar of 10 blocks of 10%; the number of colored blocks matches
     the utilization

INPUT:
- Produced hours per work center per week (AO_TIJDR import)
- Capacity per work center in hours per week (WeekCapa from the fixed
  list of work centers)

OUTPUT:
- Utilization in % per work center per week

RULES:         see Rules/utilization.md

TECHNICAL:
- Data: Supabase table "gegevens", row "geproduceerd"
- Capacity and groups: data/bewerkingsplaatsen.py

FILES:
- paginas/benutting.py         (the Utilization page)
- data/bewerkingsplaatsen.py   (WeekCapa and groups)
- utils/opslag.py              (loading from Supabase)

TESTED:
- Percentages are correct
- Filters on group and machine work
- Bar with blocks of 10% (built in paginas/benutting.py)
