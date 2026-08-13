from __future__ import annotations

from PyQt6.QtCore import QSettings
from PyQt6.QtWidgets import QApplication


THEMES = {
    "dark": {
        "window": "#090907",
        "canvas": "#0C0B0A",
        "surface": "#11100E",
        "surface2": "#171512",
        "surface3": "#211E1A",
        "hover": "#2A261F",
        "pressed": "#342E25",
        "border": "#2E2A24",
        "text": "#F4F0E8",
        "muted": "#A39A8E",
        "accent": "#D0AA58",
        "accent2": "#E2C16E",
        "primaryHover": "#E2C16E",
        "primaryPressed": "#B88F3A",
        "checked": "rgba(208, 170, 88, 0.18)",
        "popup": "#14120F",
        "popupHover": "#242018",
        "popupSelected": "#D0AA58",
        "popupSelectedText": "#11100E",
        "success": "#6FA878",
        "danger": "#D06B5F",
    },
    "light": {
        "window": "#F3EEE6",
        "canvas": "#E8E1D6",
        "surface": "#FFFCF8",
        "surface2": "#F7F2EA",
        "surface3": "#EBE4DA",
        "hover": "#E3DBD0",
        "pressed": "#D4CBBE",
        "border": "#DDD4C8",
        "text": "#1C1915",
        "muted": "#7A7268",
        "accent": "#2A2622",
        "accent2": "#C4A35A",
        "primaryHover": "#3A342E",
        "primaryPressed": "#171410",
        "checked": "rgba(196, 163, 90, 0.22)",
        "popup": "#FFFCF8",
        "popupHover": "#EFE7DB",
        "popupSelected": "#2A2622",
        "popupSelectedText": "#FFFFFF",
        "success": "#3F7D5A",
        "danger": "#C45C4A",
    },
}


def current_theme() -> str:
    return str(QSettings("VisionExtractAI", "VisionExtractAI").value("theme", "dark"))


def apply_theme(app: QApplication, name: str) -> None:
    colors = THEMES.get(name, THEMES["dark"])
    QSettings("VisionExtractAI", "VisionExtractAI").setValue("theme", name)
    app.setStyle("Fusion")
    app.setProperty("themeName", name)
    app.setStyleSheet(_stylesheet(colors))


def _stylesheet(c: dict[str, str]) -> str:
    return f"""
    * {{
        font-family: "Segoe UI Variable", "Segoe UI";
        font-size: 13px;
        color: {c["text"]};
        outline: none;
    }}
    QMainWindow, QWidget#AppRoot {{ background: {c["window"]}; }}
    QDialog {{ background: {c["surface"]}; }}
    QToolTip {{
        color: {c["text"]};
        background: {c["popup"]};
        border: 1px solid {c["accent2"]};
        border-radius: 6px;
        padding: 6px 8px;
    }}
    QWidget#WindowFrame {{
        background: {c["surface"]};
        border: 1px solid {c["border"]};
        border-radius: 12px;
    }}
    QWidget#TitleBar {{ background: transparent; border: none; }}
    QLabel#AppTitle {{ font-size: 14px; font-weight: 600; }}
    QLabel#SectionTitle {{ font-size: 13px; font-weight: 650; }}
    QLabel#FieldLabel, QLabel#HintLabel, QLabel#ZoomLabel {{
        color: {c["muted"]};
        font-size: 12px;
    }}
    QWidget#SidePanel, QWidget#EditorFrame, QWidget#StatusBar {{
        background: {c["surface2"]};
        border: 1px solid {c["border"]};
        border-radius: 9px;
    }}
    QScrollArea {{ background: transparent; border: none; }}
    QWidget#SideContent {{ background: {c["surface2"]}; }}
    QWidget#ToolRail {{
        background: {c["surface"]};
        border-right: 1px solid {c["border"]};
    }}
    QPushButton {{
        min-height: 36px;
        padding: 0 14px;
        background: {c["surface3"]};
        border: 1px solid {c["border"]};
        border-radius: 7px;
        font-weight: 550;
    }}
    QPushButton:hover {{ border-color: {c["accent2"]}; background: {c["hover"]}; }}
    QPushButton:pressed {{ background: {c["pressed"]}; }}
    QPushButton:disabled {{ color: {c["muted"]}; background: {c["surface2"]}; }}
    QPushButton[role="primary"] {{
        color: white;
        border: none;
        background: {c["accent"]};
    }}
    QPushButton[role="primary"]:hover {{ background: {c["primaryHover"]}; }}
    QPushButton[role="primary"]:pressed {{ background: {c["primaryPressed"]}; }}
    QPushButton[role="title"], QPushButton[role="icon"] {{
        min-width: 34px; min-height: 32px; padding: 0;
        background: transparent; border: none; border-radius: 6px;
    }}
    QPushButton[role="title"]:hover, QPushButton[role="icon"]:hover {{
        background: {c["surface3"]};
    }}
    QPushButton[role="close"]:hover {{ color: white; background: {c["danger"]}; }}
    QToolButton[role="tool"] {{
        min-width: 62px; min-height: 68px; padding: 6px 4px;
        color: {c["muted"]}; background: transparent; border: 1px solid transparent;
        border-radius: 8px;
    }}
    QToolButton[role="tool"]:hover {{ color: {c["text"]}; background: {c["surface3"]}; }}
    QToolButton[role="tool"]:checked {{
        color: {c["text"]}; background: {c["checked"]};
        border: 1px solid {c["accent2"]};
    }}
    QLineEdit, QComboBox {{
        min-height: 38px;
        padding: 0 10px;
        background: {c["surface3"]};
        border: 1px solid {c["border"]};
        border-radius: 7px;
        selection-background-color: {c["accent"]};
    }}
    QLineEdit:hover, QComboBox:hover {{ border-color: {c["muted"]}; }}
    QLineEdit:focus, QComboBox:focus {{ border: 1px solid {c["accent2"]}; }}
    QComboBox::drop-down {{ width: 28px; border: none; }}
    QComboBox QAbstractItemView {{
        color: {c["text"]};
        background: {c["popup"]};
        border: 1px solid {c["border"]};
        border-radius: 7px;
        outline: none;
        padding: 2px;
        selection-color: {c["popupSelectedText"]};
        selection-background-color: {c["popupSelected"]};
    }}
    QComboBox QAbstractItemView::item {{
        min-height: 28px;
        padding: 4px 9px;
        border-radius: 5px;
    }}
    QComboBox QAbstractItemView::item:hover {{
        color: {c["text"]};
        background: {c["popupHover"]};
    }}
    QComboBox QAbstractItemView::item:selected {{
        color: {c["popupSelectedText"]};
        background: {c["popupSelected"]};
    }}
    QListWidget, QListView {{
        color: {c["text"]};
        background: {c["popup"]};
        border: 1px solid {c["border"]};
        border-radius: 8px;
        padding: 5px;
        outline: none;
        selection-color: {c["popupSelectedText"]};
        selection-background-color: {c["popupSelected"]};
    }}
    QListWidget::item, QListView::item {{
        min-height: 30px;
        padding: 6px 9px;
        border-radius: 5px;
    }}
    QListWidget::item:hover, QListView::item:hover {{
        color: {c["text"]};
        background: {c["popupHover"]};
    }}
    QListWidget::item:selected, QListView::item:selected {{
        color: {c["popupSelectedText"]};
        background: {c["popupSelected"]};
    }}
    QComboBox QListView {{
        padding: 2px;
        border-radius: 7px;
    }}
    QComboBox QListView::item {{
        min-height: 28px;
        padding: 4px 9px;
        border-radius: 5px;
    }}
    QComboBox QListView::item:hover {{
        color: {c["text"]};
        background: {c["popupHover"]};
    }}
    QComboBox QListView::item:selected {{
        color: {c["popupSelectedText"]};
        background: {c["popupSelected"]};
    }}
    QCheckBox#FieldToggle {{
        spacing: 0px;
        padding: 0px;
        margin-left: 4px;
        background: transparent;
    }}
    QCheckBox#FieldToggle::indicator {{
        width: 22px; height: 22px; border-radius: 6px;
        border: 1px solid {c["muted"]}; background: transparent;
    }}
    QCheckBox#FieldToggle::indicator:checked {{
        background: {c["accent"]}; border-color: {c["accent2"]};
    }}
    QScrollBar:vertical {{ background: transparent; width: 9px; margin: 3px; }}
    QScrollBar::handle:vertical {{
        background: {c["border"]}; min-height: 28px; border-radius: 4px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QProgressBar {{
        min-height: 3px; max-height: 3px; border: none; background: {c["border"]};
    }}
    QProgressBar::chunk {{ background: {c["accent2"]}; }}
    QMenu {{
        background: {c["surface"]}; border: 1px solid {c["border"]};
        padding: 5px; border-radius: 6px;
    }}
    QMenu::item {{ padding: 7px 22px; border-radius: 4px; }}
    QMenu::item:selected {{ background: {c["accent"]}; color: white; }}
    """
