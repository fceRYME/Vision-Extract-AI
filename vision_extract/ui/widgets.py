from __future__ import annotations

from PyQt6.QtCore import QModelIndex, QPoint, Qt
from PyQt6.QtWidgets import (
    QApplication,
    QAbstractItemView,
    QComboBox,
    QFrame,
    QListView,
    QVBoxLayout,
)


class ComboPopupView(QListView):
    """Popup list that scrolls by wheel only, without mouse-drag auto scrolling."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAutoScroll(False)

    def mouseMoveEvent(self, event) -> None:
        if event.buttons() & Qt.MouseButton.LeftButton:
            event.accept()
            return
        super().mouseMoveEvent(event)


class NoWheelComboBox(QComboBox):
    """Combo box that does not change selection on accidental wheel hover."""

    def __init__(self, parent=None, visible_rows: int = 8):
        super().__init__(parent)
        self._visible_rows = visible_rows
        self._popup_frame: QFrame | None = None
        view = ComboPopupView(self)
        view.setUniformItemSizes(True)
        view.setSpacing(0)
        view.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        view.clicked.connect(self._select_popup_index)
        self.setView(view)
        self.setMaxVisibleItems(visible_rows)

    def wheelEvent(self, event) -> None:
        event.ignore()

    def showPopup(self) -> None:
        if self.count() == 0:
            return
        self._ensure_popup_frame()
        hint_height = max(1, self.view().sizeHintForRow(0))
        row_height = max(30, hint_height)
        visible_count = min(max(1, self.count()), self._visible_rows)
        popup_height = row_height * visible_count + self.view().frameWidth() * 2 + 8
        popup_width = max(self.width(), self.view().sizeHintForColumn(0) + 42)
        self.view().setMinimumWidth(self.width())
        self.view().setFixedHeight(popup_height)
        self.view().setMaximumHeight(popup_height)
        self.view().setCurrentIndex(self.model().index(self.currentIndex(), 0))
        self._popup_frame.setFixedSize(popup_width, popup_height)
        self._popup_frame.move(self._popup_position(popup_width, popup_height))
        self._popup_frame.show()
        self.view().setFocus(Qt.FocusReason.PopupFocusReason)

    def hidePopup(self) -> None:
        if self._popup_frame is not None:
            self._popup_frame.hide()

    def _ensure_popup_frame(self) -> None:
        if self._popup_frame is not None:
            return
        self._popup_frame = QFrame(None, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self._popup_frame.setObjectName("ComboPopupFrame")
        layout = QVBoxLayout(self._popup_frame)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.view().setParent(self._popup_frame)
        layout.addWidget(self.view())

    def _popup_position(self, popup_width: int, popup_height: int) -> QPoint:
        below = self.mapToGlobal(QPoint(0, self.height()))
        above = self.mapToGlobal(QPoint(0, 0))
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return below
        available = screen.availableGeometry()
        below_space = available.bottom() - below.y() + 1
        above_space = above.y() - available.top()
        if below_space >= popup_height or below_space >= above_space:
            y = min(below.y(), available.bottom() - popup_height + 1)
        else:
            y = max(available.top(), above.y() - popup_height)
        x = min(max(available.left(), below.x()), available.right() - popup_width + 1)
        return QPoint(x, y)

    def _select_popup_index(self, index: QModelIndex) -> None:
        if index.isValid():
            self.setCurrentIndex(index.row())
        self.hidePopup()
