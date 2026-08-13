from __future__ import annotations

from functools import lru_cache

from PyQt6.QtCore import QByteArray, Qt
from PyQt6.QtGui import QIcon, QPainter, QPixmap
from PyQt6.QtSvg import QSvgRenderer


_PATHS = {
    "app": (
        '<rect x="4" y="4" width="16" height="16" rx="5" fill="none"/>'
        '<path d="M9 9h6v6H9z"/><path d="M12 6v2M12 16v2M6 12h2M16 12h2"/>'
    ),
    "hand": (
        '<path d="M8.5 11V6.8a1.3 1.3 0 0 1 2.6 0V10 5.7a1.3 1.3 0 0 1 2.6 0V10 7a1.3 1.3 0 0 1 2.6 0v4-2a1.3 1.3 0 0 1 2.6 0v4.4c0 4.2-2.3 6.6-6.1 6.6h-1.2c-2 0-3.4-.8-4.6-2.2l-2.6-3.1a1.35 1.35 0 0 1 2-1.8l2.1 1.8z"/>'
    ),
    "select": '<path d="M5 8V5h3M16 5h3v3M19 16v3h-3M8 19H5v-3"/><rect x="8" y="8" width="8" height="8" rx="1"/>',
    "upload": '<path d="M12 16V5M8 9l4-4 4 4"/><path d="M5 15v4h14v-4"/>',
    "play": '<path d="M8 5.5v13l11-6.5z"/>',
    "save": '<path d="M5 4h12l2 2v14H5z"/><path d="M8 4v6h8V4M8 20v-7h8v7"/>',
    "refresh": '<path d="M19 8a7 7 0 1 0 1 6"/><path d="M19 4v4h-4"/>',
    "chevron": '<path d="m8 10 4 4 4-4"/>',
    "settings": '<circle cx="12" cy="12" r="3"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6 7 7M17 17l1.4 1.4M18.4 5.6 17 7M7 17l-1.4 1.4"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M19.1 4.9l-1.4 1.4M6.3 17.7l-1.4 1.4"/>',
    "moon": '<path d="M20 15.2A8 8 0 0 1 8.8 4 8.3 8.3 0 1 0 20 15.2z"/>',
    "minus": '<path d="M6 12h12"/>',
    "plus": '<path d="M6 12h12M12 6v12"/>',
    "fit": '<path d="M9 5H5v4M15 5h4v4M19 15v4h-4M5 15v4h4"/><rect x="8" y="8" width="8" height="8" rx="1"/>',
    "trash": '<path d="M5 7h14M10 11v6M14 11v6M8 7l1-3h6l1 3M7 7l1 13h8l1-13"/>',
    "close": '<path d="m7 7 10 10M17 7 7 17"/>',
    "maximize": '<rect x="6" y="6" width="12" height="12" rx="1"/>',
    "restore": '<path d="M8 8V5h11v11h-3M5 8h11v11H5z"/>',
}


@lru_cache(maxsize=128)
def icon(name: str, color: str = "#CBD5E1") -> QIcon:
    body = _PATHS[name]
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" '
        'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    ).format(color=color, body=body)
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    result = QIcon()
    for size in (16, 20, 24, 32, 48):
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        renderer.render(painter)
        painter.end()
        result.addPixmap(pixmap)
    return result
