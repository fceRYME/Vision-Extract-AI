from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from vision_extract.ui.icons import icon
from vision_extract.ui.main_window import MainWindow
from vision_extract.ui.theme import apply_theme, current_theme


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Vision Extract AI")
    app.setOrganizationName("VisionExtractAI")
    bundle_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    icon_path = bundle_dir / "assets" / "vision-extract-ai-icon.png"
    app.setWindowIcon(QIcon(str(icon_path)) if icon_path.exists() else icon("app", "#C4A35A"))
    apply_theme(app, current_theme())
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())