NAME:          Ask Claude (Vraag Claude)
CATEGORY:      Planning and production
APP VERSION:   Python / Streamlit
STATUS:        Built and tested without a real API call; still to be tried
               with the real API key

GOAL:
Ask questions about the production planning in plain language.

USERS:
- Administrator only

HOW IT WORKS:
1. On the page "Dashboard" (floor plan) the administrator taps "Vraag Claude".
2. A window opens: type a question, press "Vraag".
3. The app sends the question and the planning to Claude (Anthropic API).
4. The answer appears in the window, with the approximate cost of the question.
   Each question stands on its own (no conversation history).

INPUT:
- The planning as the Productieplanning page shows it (weekbezetting with
  status and moved hours) and the capacity per machine
- Secret ANTHROPIC_API_KEY (Streamlit secrets; API key from
  platform.claude.com, paid per use, separate from a subscription)

OUTPUT:
- An answer on screen; nothing is saved in the database

RULES:         see Rules/ask-claude.md

TECHNICAL:
- Model claude-opus-5-6, effort medium, with server-side fallback on refusal
- The planning is cached at Anthropic for 5 minutes, so follow-up questions
  are cheaper

FILES:
- components/claude_venster.py  (button and window)
- utils/claude_vraag.py         (data sent, API call, cost)
- paginas/stellingen.py         (places the button)
- tests/test_claude_vraag.py
