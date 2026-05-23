"""Entry point for PDF Toolkit Pro."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.gui.main_window import MainWindow  # noqa: E402


def main() -> None:
    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    main()

