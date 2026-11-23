"""Launch directly from the checkout with Python 3.12+."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from vast.server import main

if __name__ == "__main__":
    main()
