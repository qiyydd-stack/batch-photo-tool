"""Application entry point."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from batch_photo_tool.gui import MainWindow


def main() -> int:
    """Start the PySide6 desktop application."""

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

