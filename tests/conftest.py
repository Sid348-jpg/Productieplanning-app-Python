# Zorgt dat de tests de mappen van de app (utils, data, ...) kunnen vinden.
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
