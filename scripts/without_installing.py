"""The command line, straight from this folder: python scripts/without_installing.py county Kent"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from farmland_grade.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
