from __future__ import annotations

from enum import Enum

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QGraphicsItem,
    QGraphicsSceneContextMenuEvent,
    QGraphicsSceneHoverEvent,
    QGraphicsSceneMouseEvent,
    QMenu,
)


class Handle(Enum):
    NONE = 0
    TOP_LEFT = 1
    TOP = 2
    TOP_RIGHT = 3
    RIGHT = 4
    BOTTOM_RIGHT = 5
    BOTTOM = 6
    BOTTOM_LEFT = 7
    LEFT = 8


class RegionItem(QGraphicsItem):
    HANDLE_SIZE = 11.0
    MIN_SIZE = 12.0

    def __init__(self, rect: QRectF, color: QColor | None = None):
        super().__init__()
        self._rect = rect.normalized()
        self._color = color or QColor("#C4A35A")
        self._active_handle = Handle.NONE
        self._press_pos = QPointF()
        self._press_rect = QRectF()
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        self.setAcceptHoverEvents(True)
        self.setZValue(10)

    def rect(self) -> QRectF:
        return QRectF(self._rect)

    def set_rect(self, rect: QRectF) -> None:
        self.prepareGeometryChange()
        self._rect = rect.normalized()
        self.update()

    def boundingRect(self) -> QRectF:
        margin = self.HANDLE_SIZE + 2
        return self._rect.adjusted(-margin, -margin, margin, margin)

    def shape(self) -> QPainterPath:
        path = QPainterPath()
        path.addRect(self._rect)
        if self.isSelected():
            for handle_rect in self._handle_rects().values():
                path.addRect(handle_rect)
        return path

    def paint(self, painter: QPainter, option, widget=None) -> None:
        del option, widget
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        fill = QColor(self._color)
        fill.setAlpha(28 if self.isSelected() else 18)
        painter.setBrush(fill)
        pen = QPen(self._color, 2.0)
        pen.setCosmetic(True)
        painter.setPen(pen)
        painter.drawRoundedRect(self._rect, 2, 2)
        if self.isSelected():
            painter.setPen(QPen(QColor("#FFFFFF"), 1))
            painter.setBrush(self._color)
            for handle_rect in self._handle_rects().values():
                painter.drawRoundedRect(handle_rect, 2, 2)

    def hoverMoveEvent(self, event: QGraphicsSceneHoverEvent) -> None:
        handle = self._handle_at(event.pos())
        cursors = {
            Handle.TOP_LEFT: Qt.CursorShape.SizeFDiagCursor,
            Handle.BOTTOM_RIGHT: Qt.CursorShape.SizeFDiagCursor,
            Handle.TOP_RIGHT: Qt.CursorShape.SizeBDiagCursor,
            Handle.BOTTOM_LEFT: Qt.CursorShape.SizeBDiagCursor,
            Handle.TOP: Qt.CursorShape.SizeVerCursor,
            Handle.BOTTOM: Qt.CursorShape.SizeVerCursor,
            Handle.LEFT: Qt.CursorShape.SizeHorCursor,
            Handle.RIGHT: Qt.CursorShape.SizeHorCursor,
        }
        self.setCursor(cursors.get(handle, Qt.CursorShape.SizeAllCursor))
        super().hoverMoveEvent(event)

    def mousePressEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        self._active_handle = self._handle_at(event.pos())
        self._press_pos = event.pos()
        self._press_rect = QRectF(self._rect)
        if self._active_handle != Handle.NONE:
            self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, False)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        if self._active_handle == Handle.NONE:
            super().mouseMoveEvent(event)
            return
        delta = event.pos() - self._press_pos
        rect = QRectF(self._press_rect)
        if self._active_handle in (Handle.TOP_LEFT, Handle.LEFT, Handle.BOTTOM_LEFT):
            rect.setLeft(min(rect.right() - self.MIN_SIZE, rect.left() + delta.x()))
        if self._active_handle in (Handle.TOP_RIGHT, Handle.RIGHT, Handle.BOTTOM_RIGHT):
            rect.setRight(max(rect.left() + self.MIN_SIZE, rect.right() + delta.x()))
        if self._active_handle in (Handle.TOP_LEFT, Handle.TOP, Handle.TOP_RIGHT):
            rect.setTop(min(rect.bottom() - self.MIN_SIZE, rect.top() + delta.y()))
        if self._active_handle in (Handle.BOTTOM_LEFT, Handle.BOTTOM, Handle.BOTTOM_RIGHT):
            rect.setBottom(max(rect.top() + self.MIN_SIZE, rect.bottom() + delta.y()))
        self.prepareGeometryChange()
        self._rect = rect
        self.update()

    def mouseReleaseEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        self._active_handle = Handle.NONE
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
        super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event: QGraphicsSceneContextMenuEvent) -> None:
        menu = QMenu()
        delete_action = menu.addAction("Удалить область")
        selected = menu.exec(event.screenPos())
        if selected == delete_action and self.scene():
            self.scene().removeItem(self)

    def _handle_rects(self) -> dict[Handle, QRectF]:
        r = self._rect
        half = self.HANDLE_SIZE / 2

        def box(point: QPointF) -> QRectF:
            return QRectF(point.x() - half, point.y() - half, self.HANDLE_SIZE, self.HANDLE_SIZE)

        return {
            Handle.TOP_LEFT: box(r.topLeft()),
            Handle.TOP: box(QPointF(r.center().x(), r.top())),
            Handle.TOP_RIGHT: box(r.topRight()),
            Handle.RIGHT: box(QPointF(r.right(), r.center().y())),
            Handle.BOTTOM_RIGHT: box(r.bottomRight()),
            Handle.BOTTOM: box(QPointF(r.center().x(), r.bottom())),
            Handle.BOTTOM_LEFT: box(r.bottomLeft()),
            Handle.LEFT: box(QPointF(r.left(), r.center().y())),
        }

    def _handle_at(self, point: QPointF) -> Handle:
        if not self.isSelected():
            return Handle.NONE
        for handle, rect in self._handle_rects().items():
            if rect.contains(point):
                return handle
        return Handle.NONE
