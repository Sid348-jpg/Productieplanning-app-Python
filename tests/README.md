# Tests

Automatic tests for the app, written with [pytest](https://docs.pytest.org/).

Run all tests from the main folder of the project:

```
pip install -r requirements-dev.txt
python -m pytest
```

- One test file per part of the app: `test_<module>.py` (e.g. `test_werktijd.py`
  tests `utils/werktijd.py`).
- Tests use small example data and never connect to the real database (Supabase).
- Test names and comments are in Dutch, like the rest of the code.
