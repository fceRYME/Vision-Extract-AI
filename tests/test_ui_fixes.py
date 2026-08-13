import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl
from PyQt6.QtGui import QImage, QWheelEvent
from PyQt6.QtWidgets import QAbstractItemView, QApplication

from vision_extract.editor.image_view import ImageView
from vision_extract.ui.widgets import NoWheelComboBox


_APP = None


def app():
    global _APP
    _APP = QApplication.instance() or _APP or QApplication([])
    return _APP


def test_image_view_accepts_local_file_url_drop(tmp_path):
    app()
    path = tmp_path / "sample.png"
    image = QImage(16, 16, QImage.Format.Format_RGB32)
    image.fill(0xFFAA00CC)
    assert image.save(str(path))

    view = ImageView()
    seen = []
    view.local_file_requested.connect(seen.append)
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(path))])

    assert view._mime_can_load(mime)
    assert view._handle_mime_data(mime)
    assert seen == [str(path)]


def test_image_view_rejects_unsupported_local_file(tmp_path):
    app()
    path = tmp_path / "sample.txt"
    path.write_text("not an image", encoding="utf-8")
    view = ImageView()
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(path))])

    assert not view._mime_can_load(mime)


def test_field_toggles_keep_fixed_size(monkeypatch):
    app()
    import vision_extract.ui.main_window as main_window

    monkeypatch.setattr(main_window, "has_saved_token", lambda: False)
    window = main_window.MainWindow()
    try:
        toggle = window.design_check
        before = toggle.sizeHint()
        assert toggle.text() == ""
        toggle.setChecked(True)
        assert toggle.text() == ""
        assert toggle.minimumWidth() == toggle.maximumWidth() == 30
        assert toggle.sizeHint() == before
    finally:
        window.close()


def test_no_wheel_combo_uses_limited_popup_view():
    app()
    combo = NoWheelComboBox(visible_rows=8)
    combo.addItems([f"Table {index}" for index in range(20)])
    combo.setCurrentIndex(0)

    assert combo.maxVisibleItems() == 8
    wheel = QWheelEvent(
        QPointF(10, 10),
        QPointF(10, 10),
        QPoint(0, 0),
        QPoint(0, -120),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.ScrollUpdate,
        False,
    )
    combo.wheelEvent(wheel)
    assert combo.currentIndex() == 0

    combo.showPopup()
    try:
        row_height = max(30, combo.view().sizeHintForRow(0))
        visible_height = row_height * 8

        assert combo.view().verticalScrollMode() == QAbstractItemView.ScrollMode.ScrollPerPixel
        assert not combo.view().hasAutoScroll()
        assert combo.view().maximumHeight() < row_height * combo.count()
        assert combo.view().maximumHeight() >= visible_height
    finally:
        combo.hidePopup()
