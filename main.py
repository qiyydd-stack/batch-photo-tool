"""Application entry point."""

from __future__ import annotations

import os
import sys

from PySide6.QtWidgets import QApplication

from batch_photo_tool.gui import MainWindow


def main() -> int:
    """Start the PySide6 desktop application."""

    app = QApplication(sys.argv)
    window = MainWindow()
    if os.environ.get("BATCH_PHOTO_TOOL_SMOKE") == "1":
        print(window.windowTitle())
        return 0
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
