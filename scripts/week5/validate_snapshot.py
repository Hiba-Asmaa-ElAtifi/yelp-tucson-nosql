"""Exécute le validateur existant sans remplacer le rapport des Weeks 1–4."""
import os
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import validate_import

validate_import.REPORT_PATH = Path("/app/results/week5") / (
    f"validation_{os.environ['WEEK5_MODE']}.json"
)

if __name__ == "__main__":
    validate_import.main()
