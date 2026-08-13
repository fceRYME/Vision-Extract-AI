from __future__ import annotations

from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtGui import QMouseEvent
from PyQt6.QtWidgets import QApplication, QHBoxLayout, QLabel, QPushButton, QWidget

from .icons import icon


class TitleBar(QWidget):
    def __init__(self, window):
        super().__init__(window)
        self._window = window
        self.setObjectName("TitleBar")
        self.setFixedHeight(48)
        self._drag_start: QPoint | None = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 8, 0)
        layout.setSpacing(8)

        app_icon = QLabel()
        app = QApplication.instance()
        app_icon.setPixmap((app.windowIcon() if app else icon("app", "#C4A35A")).pixmap(24, 24))
        layout.addWidget(app_icon)

        title = QLabel("Vision Extract AI")
        title.setObjectName("AppTitle")
        layout.addWidget(title)
        layout.addStretch(1)

        self.minimize_btn = self._button("minus", "Свернуть")
        self.maximize_btn = self._button("maximize", "Развернуть")
        self.close_btn = self._button("close", "Закрыть")
        self.close_btn.setProperty("role", "close")
        layout.addWidget(self.minimize_btn)
        layout.addWidget(self.maximize_btn)
        layout.addWidget(self.close_btn)

        self.minimize_btn.clicked.connect(window.showMinimized)
        self.maximize_btn.clicked.connect(self.toggle_maximized)
        self.close_btn.clicked.connect(window.close)

    def _button(self, icon_name: str, tooltip: str) -> QPushButton:
        button = QPushButton()
        button.setProperty("role", "title")
        button.setIcon(icon(icon_name))
        button.setToolTip(tooltip)
        button.setFixedSize(40, 32)
        return button

    def toggle_maximized(self) -> None:
        if self._window.isMaximized():
            self._window.showNormal()
        else:
            self._window.showMaximized()
        self.sync_maximized_state()

    def sync_maximized_state(self) -> None:
        if self._window.isMaximized():
            self.maximize_btn.setIcon(icon("restore"))
            self.maximize_btn.setToolTip("Восстановить")
        else:
            self.maximize_btn.setIcon(icon("maximize"))
            self.maximize_btn.setToolTip("Развернуть")

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            child = self.childAt(event.position().toPoint())
            if not isinstance(child, QPushButton):
                self._drag_start = event.position().toPoint()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_start is not None and event.buttons() & Qt.MouseButton.LeftButton:
            distance = (event.position().toPoint() - self._drag_start).manhattanLength()
            if distance >= QApplication.startDragDistance():
                self._drag_start = None
                handle = self._window.windowHandle()
                if handle:
                    handle.startSystemMove()
                    event.accept()
                    return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_start = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start = None
            self.toggle_maximized()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)
