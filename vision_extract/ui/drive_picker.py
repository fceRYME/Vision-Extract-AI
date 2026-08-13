from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
)

from google_client import DriveItem
from .icons import icon


class DrivePickerDialog(QDialog):
    def __init__(self, items: list[DriveItem], parent=None):
        super().__init__(parent)
        self._items = items
        self.selected_item: DriveItem | None = None
        self.setWindowTitle("Изображения Google Drive")
        self.resize(680, 520)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        title = QLabel("Выберите изображение с Google Drive")
        title.setObjectName("SectionTitle")
        layout.addWidget(title)

        hint = QLabel("Показаны доступные изображения JPEG, PNG, BMP, TIFF и WebP")
        hint.setObjectName("HintLabel")
        layout.addWidget(hint)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск по названию изображения")
        self.search.textChanged.connect(self._filter)
        layout.addWidget(self.search)

        self.list_widget = QListWidget()
        self.list_widget.setAlternatingRowColors(False)
        self.list_widget.itemDoubleClicked.connect(lambda _: self._accept_selected())
        layout.addWidget(self.list_widget, 1)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        cancel = QPushButton("Отмена")
        select = QPushButton("Открыть изображение")
        select.setProperty("role", "primary")
        select.setIcon(icon("upload", "#FFFFFF"))
        cancel.clicked.connect(self.reject)
        select.clicked.connect(self._accept_selected)
        buttons.addWidget(cancel)
        buttons.addWidget(select)
        layout.addLayout(buttons)
        self._populate(items)

    def _populate(self, items: list[DriveItem]) -> None:
        self.list_widget.clear()
        for drive_item in items:
            item = QListWidgetItem(icon("app", "#C4A35A"), drive_item.name)
            item.setData(Qt.ItemDataRole.UserRole, drive_item)
            self.list_widget.addItem(item)
        if self.list_widget.count():
            self.list_widget.setCurrentRow(0)

    def _filter(self, value: str) -> None:
        query = value.strip().casefold()
        self._populate([item for item in self._items if query in item.name.casefold()])

    def _accept_selected(self) -> None:
        current = self.list_widget.currentItem()
        if not current:
            return
        selected = current.data(Qt.ItemDataRole.UserRole)
        if isinstance(selected, DriveItem):
            self.selected_item = selected
            self.accept()
