NAME:          Rules - Ask Claude (Vraag Claude)
BELONGS TO:    Skills/ask-claude.md

RULES:
- Only the administrator sees the button.
- Only the planning is sent: machine group, machine, week, hours, order
  number, article number, description, status, start of the next operation,
  and the capacity per machine.
- Never sent: prices, costs, stock, finance data, names of employees.
  Adding a column needs the user's approval.
- Claude answers only from the planning; otherwise it says it cannot answer.
- Claude only reads; it changes nothing in the app.
