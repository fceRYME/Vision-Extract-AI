from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QEvent, QMimeData, QPoint, QPointF, QRectF, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import (
    QColor,
    QDragEnterEvent,
    QDropEvent,
    QFont,
    QImage,
    QImageReader,
    QKeyEvent,
    QKeySequence,
    QPainter,
    QPen,
    QPixmap,
    QWheelEvent,
)
from PyQt6.QtWidgets import QApplication, QGraphicsPixmapItem, QGraphicsScene, QGraphicsView

from ..ui.theme import THEMES, current_theme
from .region_item import RegionItem


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


class ImageView(QGraphicsView):
    zoom_changed = pyqtSignal(int)
    image_loaded = pyqtSignal(str)
    image_cleared = pyqtSignal()
    load_error = pyqtSignal(str)
    drive_url_requested = pyqtSignal(str)
    local_file_requested = pyqtSignal(str)
    region_committed = pyqtSignal()

    MODE_PAN = "pan"
    MODE_SELECT = "select"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self._image_item: QGraphicsPixmapItem | None = None
        self._source_path = ""
        self._mode = self.MODE_PAN
        self._panning = False
        self._pan_start = QPoint()
        self._draw_start: QPointF | None = None
        self._draft_item: RegionItem | None = None
        self._zoom = 1.0
        self._hint_color = QColor(THEMES["dark"]["muted"])
        self._region_color = QColor(THEMES["dark"]["accent2"])

        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self.viewport().installEventFilter(self)
        self.setMouseTracking(True)
        self.setRenderHints(
            QPainter.RenderHint.Antialiasing
            | QPainter.RenderHint.SmoothPixmapTransform
            | QPainter.RenderHint.TextAntialiasing
        )
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.MinimalViewportUpdate)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFrameShape(QGraphicsView.Shape.NoFrame)
        self.set_editor_theme(current_theme())
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    @property
    def has_image(self) -> bool:
        return self._image_item is not None

    def set_editor_theme(self, name: str) -> None:
        colors = THEMES.get(name, THEMES["dark"])
        self.setBackgroundBrush(QColor(colors["canvas"]))
        self._hint_color = QColor(colors["muted"])
        self._region_color = QColor(colors["accent2"])
        self.viewport().update()

    def set_mode(self, mode: str) -> None:
        self._reset_interaction(remove_draft=True)
        self._mode = mode
        self.setCursor(Qt.CursorShape.CrossCursor)

    def load_image(self, path: str) -> bool:
        reader = QImageReader(path)
        reader.setAutoTransform(True)
        image = reader.read()
        if image.isNull():
            self.load_error.emit(reader.errorString() or "Не удалось открыть изображение")
            return False
        self.set_image(image, Path(path).name)
        self._source_path = path
        return True

    def set_image(self, image: QImage, name: str = "Изображение из буфера") -> None:
        self._reset_interaction()
        self._scene.clear()
        pixmap = QPixmap.fromImage(image)
        self._image_item = self._scene.addPixmap(pixmap)
        self._image_item.setZValue(0)
        self._scene.setSceneRect(QRectF(pixmap.rect()))
        self._source_path = ""
        self.fit_image()
        self.image_loaded.emit(name)
        self.viewport().update()

    def fit_image(self) -> None:
        if not self._image_item:
            return
        self.resetTransform()
        self.fitInView(self._image_item.boundingRect(), Qt.AspectRatioMode.KeepAspectRatio)
        self._zoom = self.transform().m11()
        self._emit_zoom()

    def zoom_in(self) -> None:
        self._apply_zoom(1.2)

    def zoom_out(self) -> None:
        self._apply_zoom(1 / 1.2)

    def clear_regions(self) -> None:
        for item in list(self._scene.items()):
            if isinstance(item, RegionItem):
                self._scene.removeItem(item)

    def clear_image(self) -> None:
        self._reset_interaction()
        self._scene.clear()
        self._image_item = None
        self._source_path = ""
        self._scene.setSceneRect(QRectF())
        self.resetTransform()
        self._zoom = 1.0
        self._emit_zoom()
        self.viewport().update()
        self.image_cleared.emit()

    def wheelEvent(self, event: QWheelEvent) -> None:
        self._apply_zoom(1.18 if event.angleDelta().y() > 0 else 1 / 1.18)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._mode == self.MODE_PAN:
            self._panning = True
            self._pan_start = event.position().toPoint()
            event.accept()
            return

        region_item = self.itemAt(event.position().toPoint())
        if event.button() == Qt.MouseButton.LeftButton and isinstance(region_item, RegionItem):
            super().mousePressEvent(event)
            return

        if (
            event.button() == Qt.MouseButton.LeftButton
            and self._mode == self.MODE_SELECT
            and self._image_item
            and self._draft_item is None
        ):
            point = self.mapToScene(event.position().toPoint())
            if self._image_item.boundingRect().contains(point):
                self._draw_start = point
                self._draft_item = RegionItem(QRectF(point, point), self._region_color)
                self._scene.addItem(self._draft_item)
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._panning:
            delta = event.position().toPoint() - self._pan_start
            self._pan_start = event.position().toPoint()
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - delta.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - delta.y())
            event.accept()
            return
        if self._draw_start is not None and self._draft_item is not None:
            end = self.mapToScene(event.position().toPoint())
            bounds = self._image_item.boundingRect() if self._image_item else QRectF()
            end.setX(max(bounds.left(), min(bounds.right(), end.x())))
            end.setY(max(bounds.top(), min(bounds.bottom(), end.y())))
            new_rect = QRectF(self._draw_start, end).normalized()
            self._draft_item.set_rect(new_rect)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if self._panning and event.button() == Qt.MouseButton.LeftButton:
            self._panning = False
            self.setCursor(Qt.CursorShape.CrossCursor)
            event.accept()
            return
        if self._draft_item is not None and event.button() == Qt.MouseButton.LeftButton:
            committed = False
            if self._draft_item.rect().width() < 12 or self._draft_item.rect().height() < 12:
                self._scene.removeItem(self._draft_item)
            else:
                self._scene.clearSelection()
                self._draft_item.setSelected(True)
                committed = True
            self._draft_item = None
            self._draw_start = None
            if committed:
                self.region_committed.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.matches(QKeySequence.StandardKey.Paste):
            self.paste_from_clipboard()
            return
        if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            for item in list(self._scene.selectedItems()):
                if isinstance(item, RegionItem):
                    self._scene.removeItem(item)
            return
        super().keyPressEvent(event)

    def paste_from_clipboard(self) -> bool:
        mime = QApplication.clipboard().mimeData()
        return self._handle_mime_data(mime)

    def eventFilter(self, watched, event) -> bool:
        if watched is self.viewport() and event.type() in (
            QEvent.Type.DragEnter,
            QEvent.Type.DragMove,
        ):
            return self._accept_drag_event(event)
        if watched is self.viewport() and event.type() == QEvent.Type.Drop:
            return self._handle_drop_event(event)
        return super().eventFilter(watched, event)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        self._accept_drag_event(event)

    def dragMoveEvent(self, event) -> None:
        self._accept_drag_event(event)

    def dropEvent(self, event: QDropEvent) -> None:
        self._handle_drop_event(event)

    def drawForeground(self, painter: QPainter, rect: QRectF) -> None:
        super().drawForeground(painter, rect)
        if self._image_item:
            return
        painter.save()
        painter.resetTransform()
        viewport_rect = self.viewport().rect()
        painter.setPen(QPen(self._hint_color))
        font = painter.font()
        font.setPointSize(13)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        painter.drawText(
            viewport_rect.adjusted(20, -14, -20, -20),
            Qt.AlignmentFlag.AlignCenter,
            "Перетащите изображение сюда",
        )
        font.setPointSize(10)
        font.setWeight(QFont.Weight.Normal)
        painter.setFont(font)
        painter.drawText(
            viewport_rect.adjusted(20, 28, -20, -20),
            Qt.AlignmentFlag.AlignCenter,
            "или используйте кнопку «Загрузить изображение»",
        )
        painter.restore()

    def _handle_urls(self, urls: list[QUrl]) -> bool:
        for url in urls:
            if url.isLocalFile():
                path = Path(url.toLocalFile())
                if path.suffix.lower() in IMAGE_EXTENSIONS:
                    self.local_file_requested.emit(str(path))
                    return True
            elif "drive.google.com" in url.host() or "docs.google.com" in url.host():
                self.drive_url_requested.emit(url.toString())
                return True
        return False

    def _accept_drag_event(self, event) -> bool:
        if self._mime_can_load(event.mimeData()):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            return True
        event.ignore()
        return False

    def _handle_drop_event(self, event) -> bool:
        if self._handle_mime_data(event.mimeData()):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            return True
        self.load_error.emit("Поддерживаются изображения, локальные файлы и ссылки Google Drive.")
        event.ignore()
        return False

    def _mime_can_load(self, mime: QMimeData) -> bool:
        if mime.hasImage():
            return True
        if mime.hasUrls() and any(self._url_can_load(url) for url in mime.urls()):
            return True
        text = mime.text().strip()
        return bool(text) and self._text_can_load(text)

    def _handle_mime_data(self, mime: QMimeData) -> bool:
        if mime.hasImage():
            image = qvariant_to_image(mime.imageData())
            if image.isNull():
                image = QApplication.clipboard().image()
            if not image.isNull():
                self.set_image(image)
                return True
        if mime.hasUrls() and self._handle_urls(mime.urls()):
            return True
        text = mime.text().strip()
        if self._text_can_load(text):
            return self._handle_text(text)
        return False

    def _url_can_load(self, url: QUrl) -> bool:
        if url.isLocalFile():
            return Path(url.toLocalFile()).suffix.lower() in IMAGE_EXTENSIONS
        return url.host() in {"drive.google.com", "docs.google.com"}

    def _text_can_load(self, text: str) -> bool:
        if text.startswith(("https://drive.google.com/", "https://docs.google.com/")):
            return True
        path = Path(text.strip().strip('"'))
        return path.exists() and path.suffix.lower() in IMAGE_EXTENSIONS

    def _handle_text(self, text: str) -> bool:
        value = text.strip()
        if value.startswith(("https://drive.google.com/", "https://docs.google.com/")):
            self.drive_url_requested.emit(value)
            return True
        path = Path(value.strip('"'))
        if path.exists() and path.suffix.lower() in IMAGE_EXTENSIONS:
            self.local_file_requested.emit(str(path))
            return True
        return False

    def _apply_zoom(self, factor: float) -> None:
        if not self._image_item:
            return
        next_zoom = self.transform().m11() * factor
        if next_zoom < 0.02 or next_zoom > 16.0:
            return
        self.scale(factor, factor)
        self._zoom = self.transform().m11()
        self._emit_zoom()

    def _emit_zoom(self) -> None:
        self.zoom_changed.emit(max(1, round(self.transform().m11() * 100)))

    def _reset_interaction(self, remove_draft: bool = False) -> None:
        if remove_draft and self._draft_item is not None and self._draft_item.scene() is self._scene:
            self._scene.removeItem(self._draft_item)
        self._draft_item = None
        self._draw_start = None
        self._panning = False


def qvariant_to_image(value) -> QImage:
    if isinstance(value, QImage):
        return value
    if isinstance(value, QPixmap):
        return value.toImage()
    return QImage()
