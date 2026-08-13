from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any, Callable

from PyQt6.QtCore import QEvent, QPoint, QSize, Qt, QThread, QTimer
from PyQt6.QtGui import QImage, QImageReader, QMouseEvent
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from google_client import (
    DriveItem,
    GoogleServices,
    build_google_services,
    download_drive_file,
    extract_drive_file_id,
    has_saved_token,
    list_drive_images,
    list_spreadsheets,
    revoke_credentials,
)
from integration_contract import build_processing_selection

from ..editor.image_view import ImageView
from .drive_picker import DrivePickerDialog
from .icons import icon
from .theme import THEMES, apply_theme, current_theme
from .title_bar import TitleBar
from .widgets import NoWheelComboBox
from .workers import Worker


class MainWindow(QMainWindow):
    BORDER_WIDTH = 7

    def __init__(self):
        super().__init__()
        self.services: GoogleServices | None = None
        self._threads: list[QThread] = []
        self._workers: list[Worker] = []
        self._theme = current_theme()
        self._source_link = ""
        self._build_ui()
        if has_saved_token():
            QTimer.singleShot(250, self.refresh_resources)
        else:
            self.status_label.setText("Нажмите «Обновить списки» для входа в Google")

    def _build_ui(self) -> None:
        self.setWindowTitle("Vision Extract AI")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(1280, 800)
        self.setMinimumSize(980, 640)

        root = QWidget()
        root.setObjectName("AppRoot")
        root.setMouseTracking(True)
        root.installEventFilter(self)
        self._chrome_root = root
        app = QApplication.instance()
        if isinstance(app, QApplication):
            app.installEventFilter(self)
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(
            self.BORDER_WIDTH,
            self.BORDER_WIDTH,
            self.BORDER_WIDTH,
            self.BORDER_WIDTH,
        )
        outer.setSpacing(0)
        self._outer_layout = outer

        frame = QWidget()
        frame.setObjectName("WindowFrame")
        outer.addWidget(frame)
        frame_layout = QVBoxLayout(frame)
        frame_layout.setContentsMargins(0, 0, 0, 0)
        frame_layout.setSpacing(0)

        self.title_bar = TitleBar(self)
        frame_layout.addWidget(self.title_bar)

        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(12, 6, 12, 10)
        body_layout.setSpacing(10)
        frame_layout.addWidget(body, 1)

        editor_frame = QWidget()
        editor_frame.setObjectName("EditorFrame")
        editor_layout = QHBoxLayout(editor_frame)
        editor_layout.setContentsMargins(0, 0, 0, 0)
        editor_layout.setSpacing(0)
        body_layout.addWidget(editor_frame, 1)

        editor_layout.addWidget(self._build_tool_rail())
        canvas_column = QVBoxLayout()
        canvas_column.setContentsMargins(0, 0, 0, 0)
        canvas_column.setSpacing(0)
        self.image_view = ImageView()
        self.image_view.image_loaded.connect(self._on_image_loaded)
        self.image_view.image_cleared.connect(self._on_image_cleared)
        self.image_view.load_error.connect(self._show_error)
        self.image_view.drive_url_requested.connect(self._load_drive_url)
        self.image_view.local_file_requested.connect(self._load_local_path)
        self.image_view.region_committed.connect(
            lambda: self._set_editor_mode(ImageView.MODE_PAN)
        )
        canvas_column.addWidget(self.image_view, 1)
        canvas_column.addWidget(self._build_zoom_bar())
        editor_layout.addLayout(canvas_column, 1)

        body_layout.addWidget(self._build_side_panel())
        frame_layout.addWidget(self._build_status_bar())
        self._set_editor_mode(ImageView.MODE_PAN)
        self._sync_window_state()

    def _build_tool_rail(self) -> QWidget:
        rail = QWidget()
        rail.setObjectName("ToolRail")
        rail.setFixedWidth(84)
        layout = QVBoxLayout(rail)
        layout.setContentsMargins(8, 16, 8, 12)
        layout.setSpacing(10)

        self.pan_btn = self._tool_button("hand", "Сдвинуть", True)
        self.region_btn = self._tool_button("select", "Выбрать")
        self.delete_image_btn = self._tool_button("trash", "Удалить", checkable=False)
        self.delete_image_btn.setEnabled(False)
        self.pan_btn.clicked.connect(lambda: self._set_editor_mode(ImageView.MODE_PAN))
        self.region_btn.clicked.connect(lambda: self._set_editor_mode(ImageView.MODE_SELECT))
        self.delete_image_btn.clicked.connect(self._clear_editor_image)
        layout.addWidget(self.pan_btn)
        layout.addWidget(self.region_btn)
        layout.addWidget(self.delete_image_btn)
        layout.addStretch(1)
        return rail

    def _tool_button(
        self, icon_name: str, text: str, checked: bool = False, checkable: bool = True
    ) -> QToolButton:
        button = QToolButton()
        button.setProperty("role", "tool")
        button.setText(text)
        button.setIcon(icon(icon_name))
        button.setIconSize(QSize(26, 26))
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        button.setCheckable(checkable)
        button.setChecked(checked)
        button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        return button

    def _build_zoom_bar(self) -> QWidget:
        bar = QWidget()
        bar.setFixedHeight(46)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(12, 6, 12, 6)
        layout.addStretch(1)
        minus = self._icon_button("minus", "Уменьшить")
        plus = self._icon_button("plus", "Увеличить")
        fit = self._icon_button("fit", "По размеру окна")
        self.zoom_label = QLabel("100%")
        self.zoom_label.setObjectName("ZoomLabel")
        self.zoom_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.zoom_label.setFixedWidth(56)
        minus.clicked.connect(self.image_view.zoom_out)
        plus.clicked.connect(self.image_view.zoom_in)
        fit.clicked.connect(self.image_view.fit_image)
        self.image_view.zoom_changed.connect(lambda value: self.zoom_label.setText(f"{value}%"))
        layout.addWidget(minus)
        layout.addWidget(self.zoom_label)
        layout.addWidget(plus)
        layout.addWidget(fit)
        return bar

    def _build_side_panel(self) -> QWidget:
        panel = QWidget()
        panel.setObjectName("SidePanel")
        panel.setFixedWidth(370)
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content = QWidget()
        content.setObjectName("SideContent")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        heading = QHBoxLayout()
        title = QLabel("Поля для распознавания")
        title.setObjectName("SectionTitle")
        heading.addWidget(title)
        heading.addStretch(1)
        self.theme_btn = self._icon_button(
            "sun" if self._theme == "dark" else "moon", "Сменить тему"
        )
        self.theme_btn.clicked.connect(self._toggle_theme)
        heading.addWidget(self.theme_btn)
        layout.addLayout(heading)

        self.design_edit, self.design_check = self._field(layout, "Номер дизайна")
        self.colors_edit, self.colors_check = self._field(layout, "Названия цветов")
        self.barcode_edit, self.barcode_check = self._field(layout, "Номер штрихкода")

        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(separator)

        control_title = QLabel("Управление")
        control_title.setObjectName("SectionTitle")
        layout.addWidget(control_title)

        self.upload_btn = QPushButton("Загрузить изображение")
        self.upload_btn.setIcon(icon("upload"))
        self.upload_btn.clicked.connect(self.open_drive_picker)
        self.process_btn = QPushButton("Запустить обработку")
        self.process_btn.setProperty("role", "primary")
        self.process_btn.setIcon(icon("play", "#FFFFFF"))
        self.process_btn.clicked.connect(self._processing_placeholder)
        self.save_btn = QPushButton("Записать в таблицу")
        self.save_btn.setIcon(icon("save"))
        self.save_btn.clicked.connect(self.save_to_sheets)
        layout.addWidget(self.upload_btn)
        layout.addWidget(self.process_btn)
        layout.addWidget(self.save_btn)

        input_hint = QLabel("Локальный файл: Ctrl+O  •  Вставка: Ctrl+V")
        input_hint.setObjectName("HintLabel")
        input_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(input_hint)

        self.settings_btn = QPushButton("Настройки таблиц")
        self.settings_btn.setIcon(icon("settings"))
        self.settings_btn.setCheckable(True)
        self.settings_btn.setChecked(True)
        self.settings_btn.clicked.connect(self._toggle_settings)
        layout.addWidget(self.settings_btn)
        self.settings_widget = self._build_sheets_settings()
        layout.addWidget(self.settings_widget)
        layout.addStretch(1)

        scroll.setWidget(content)
        panel_layout.addWidget(scroll)
        return panel

    def _field(self, layout: QVBoxLayout, label_text: str) -> tuple[QLineEdit, QCheckBox]:
        label = QLabel(label_text)
        label.setObjectName("FieldLabel")
        layout.addWidget(label)
        row = QHBoxLayout()
        row.setSpacing(16)
        edit = QLineEdit()
        edit.setPlaceholderText(f"Введите: {label_text.lower()}")
        check = QCheckBox()
        check.setObjectName("FieldToggle")
        check.setFixedSize(30, 38)
        check.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        row.addWidget(edit, 1)
        row.addWidget(check)
        layout.addLayout(row)
        return edit, check

    def _build_sheets_settings(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 2, 0, 0)
        layout.setSpacing(7)
        self.journal_combo = self._labeled_combo(layout, "Таблица-журнал")
        self.journal_sheet_combo = self._labeled_combo(layout, "Лист журнала")
        self.base_combo = self._labeled_combo(layout, "Таблица-база")
        self.base_sheet_combo = self._labeled_combo(layout, "Лист базы")
        self.journal_combo.currentIndexChanged.connect(self.on_journal_selected)
        self.base_combo.currentIndexChanged.connect(self.on_base_selected)
        self.refresh_btn = QPushButton("Обновить списки")
        self.refresh_btn.setIcon(icon("refresh"))
        self.refresh_btn.clicked.connect(self.refresh_resources)
        layout.addWidget(self.refresh_btn)
        return widget

    def _labeled_combo(self, layout: QVBoxLayout, label: str) -> NoWheelComboBox:
        title = QLabel(label)
        title.setObjectName("FieldLabel")
        combo = NoWheelComboBox(visible_rows=8)
        combo.setPlaceholderText(f"Выберите: {label.lower()}")
        layout.addWidget(title)
        layout.addWidget(combo)
        return combo

    def _build_status_bar(self) -> QWidget:
        bar = QWidget()
        bar.setObjectName("StatusBar")
        bar.setFixedHeight(42)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(14, 0, 12, 0)
        self.status_dot = QLabel("●")
        self._set_status_dot(False)
        self.status_label = QLabel("Готов к работе")
        self.status_label.setObjectName("HintLabel")
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setFixedWidth(110)
        self.progress.hide()
        logout = self._icon_button("close", "Выйти из Google-аккаунта")
        logout.clicked.connect(self.on_logout)
        layout.addWidget(self.status_dot)
        layout.addWidget(self.status_label)
        layout.addStretch(1)
        layout.addWidget(self.progress)
        layout.addWidget(logout)
        return bar

    def _icon_button(self, name: str, tooltip: str) -> QPushButton:
        button = QPushButton()
        button.setProperty("role", "icon")
        button.setIcon(icon(name))
        button.setToolTip(tooltip)
        button.setFixedSize(34, 32)
        return button

    def _set_editor_mode(self, mode: str) -> None:
        self.pan_btn.setChecked(mode == ImageView.MODE_PAN)
        self.region_btn.setChecked(mode == ImageView.MODE_SELECT)
        self.image_view.set_mode(mode)

    def _clear_editor_image(self) -> None:
        self.image_view.clear_image()

    def _toggle_settings(self, visible: bool) -> None:
        self.settings_widget.setVisible(visible)
        self.settings_btn.setIcon(icon("chevron" if visible else "settings"))

    def _toggle_theme(self) -> None:
        self._theme = "light" if self._theme == "dark" else "dark"
        app = QApplication.instance()
        if isinstance(app, QApplication):
            apply_theme(app, self._theme)
        self.theme_btn.setIcon(icon("sun" if self._theme == "dark" else "moon"))
        self.image_view.set_editor_theme(self._theme)
        self._set_status_dot(self.progress.isVisible())

    def _set_status_dot(self, busy: bool) -> None:
        colors = THEMES.get(self._theme, THEMES["dark"])
        color = colors["accent2"] if busy else colors["success"]
        self.status_dot.setStyleSheet(f"color: {color}")

    def refresh_resources(self) -> None:
        self._set_busy(True, "Авторизация и загрузка таблиц…")
        self._clear_combo(self.journal_combo)
        self._clear_combo(self.journal_sheet_combo)
        self._clear_combo(self.base_combo)
        self._clear_combo(self.base_sheet_combo)
        if not has_saved_token():
            try:
                QApplication.processEvents()
                self.services = build_google_services()
            except Exception as exc:
                self._worker_error("Не удалось авторизоваться", str(exc))
                return

        def task() -> tuple[GoogleServices, list[DriveItem]]:
            services = self.services or build_google_services()
            return services, list_spreadsheets(services.drive)

        self._run_worker(task, self._resources_loaded, "Не удалось загрузить таблицы")

    def _resources_loaded(self, payload: tuple[GoogleServices, list[DriveItem]]) -> None:
        self.services, spreadsheets = payload
        self._populate_combo(self.journal_combo, spreadsheets)
        self._populate_combo(self.base_combo, spreadsheets)
        self._set_busy(False, f"Google Drive подключён • таблиц: {len(spreadsheets)}")

    def on_journal_selected(self) -> None:
        self._load_sheets(self.journal_combo, self.journal_sheet_combo, "журнала")

    def on_base_selected(self) -> None:
        self._load_sheets(self.base_combo, self.base_sheet_combo, "базы")

    def _load_sheets(self, table_combo: QComboBox, sheet_combo: QComboBox, label: str) -> None:
        table = self._current_item(table_combo)
        self._clear_combo(sheet_combo)
        if not self.services or not table:
            return
        self._set_busy(True, f"Загрузка листов {label}…")

        def task() -> list[str]:
            data = self.services.sheets.spreadsheets().get(spreadsheetId=table.id).execute()
            return [sheet["properties"]["title"] for sheet in data.get("sheets", [])]

        self._run_worker(
            task,
            lambda sheets: self._sheets_loaded(sheet_combo, sheets),
            f"Не удалось загрузить листы {label}",
        )

    def _sheets_loaded(self, combo: QComboBox, sheets: list[str]) -> None:
        combo.blockSignals(True)
        combo.addItems(sheets)
        combo.blockSignals(False)
        self._set_busy(False, "Списки Google Sheets обновлены")

    def open_drive_picker(self) -> None:
        if not self.services:
            self._show_warning("Сначала подключитесь к Google Drive через «Обновить списки».")
            return
        self._set_busy(True, "Загрузка изображений с Google Drive…")
        self._run_worker(
            lambda: list_drive_images(self.services.drive),
            self._show_drive_picker,
            "Не удалось получить изображения Google Drive",
        )

    def _show_drive_picker(self, items: list[DriveItem]) -> None:
        self._set_busy(False, f"Изображений на Google Drive: {len(items)}")
        dialog = DrivePickerDialog(items, self)
        if dialog.exec() and dialog.selected_item:
            self._download_drive_item(dialog.selected_item)

    def _download_drive_item(self, item: DriveItem) -> None:
        if not self.services:
            return
        self._set_busy(True, f"Загрузка «{item.name}»…")
        self._run_worker(
            lambda: download_drive_file(self.services.drive, item.id),
            lambda data: self._drive_image_loaded(data, item),
            "Не удалось загрузить изображение",
        )

    def _load_drive_url(self, url: str) -> None:
        file_id = extract_drive_file_id(url)
        if not file_id:
            self._show_warning("Не удалось определить ID изображения в ссылке Google Drive.")
            return
        if not self.services:
            self._show_warning("Сначала подключитесь к Google Drive.")
            return
        item = DriveItem(file_id, "Изображение Google Drive")
        self._download_drive_item(item)

    def _drive_image_loaded(self, data: bytes, item: DriveItem) -> None:
        image = QImage.fromData(data)
        if image.isNull():
            self._show_error("Файл Google Drive не является поддерживаемым изображением.")
            return
        self.image_view.set_image(image, item.name)
        self._source_link = f"https://drive.google.com/file/d/{item.id}/view"
        self._set_busy(False, f"Открыто: {item.name}")

    def open_local_image(self) -> None:
        filters = "Изображения (*.jpg *.jpeg *.png *.bmp *.tif *.tiff *.webp)"
        path, _ = QFileDialog.getOpenFileName(self, "Открыть изображение", "", filters)
        if path:
            self._load_local_path(path)

    def _load_local_path(self, path: str) -> None:
        self._set_busy(True, "Загрузка изображения…")

        def task() -> tuple[QImage, str]:
            reader = QImageReader(path)
            reader.setAutoTransform(True)
            image = reader.read()
            if image.isNull():
                raise ValueError(reader.errorString() or "Не удалось открыть изображение")
            return image, path

        self._run_worker(
            task,
            self._local_image_loaded,
            "Не удалось загрузить изображение",
        )

    def _local_image_loaded(self, payload: tuple[QImage, str]) -> None:
        image, path = payload
        self.image_view.set_image(image, Path(path).name)
        self._source_link = ""
        self._set_busy(False, f"Открыто: {Path(path).name}")

    def _on_image_loaded(self, name: str) -> None:
        self.delete_image_btn.setEnabled(True)
        self.status_label.setText(f"Открыто: {name}")

    def _on_image_cleared(self) -> None:
        self._source_link = ""
        self.delete_image_btn.setEnabled(False)
        self.status_label.setText("Изображение удалено")

    def _processing_placeholder(self) -> None:
        QMessageBox.information(
            self,
            "Распознавание",
            "Редактор готов к подключению распознавания.\n"
            "На текущем этапе заполните три поля вручную.",
        )

    def save_to_sheets(self) -> None:
        journal = self._current_item(self.journal_combo)
        base = self._current_item(self.base_combo)
        if not self.services:
            self._show_warning("Сначала подключитесь к Google Drive.")
            return
        try:
            selection = build_processing_selection(
                design_number=self.design_edit.text(),
                color_names=self.colors_edit.text(),
                barcode=self.barcode_edit.text(),
                journal_id=journal.id if journal else "",
                base_id=base.id if base else "",
                journal_sheet=self.journal_sheet_combo.currentText(),
                base_sheet=self.base_sheet_combo.currentText(),
                source_link=self._source_link,
            )
        except ValueError as exc:
            self._show_warning(str(exc))
            return

        self._set_busy(True, "Запись данных в Google Sheets…")

        def task() -> str:
            from core_processor import run_full_processing

            return run_full_processing(
                selection.design_number,
                selection.barcode,
                selection.color_names,
                selection.journal_id,
                selection.base_id,
                selection.journal_sheet,
                selection.base_sheet,
                selection.source_link,
                self.services,
            )

        self._run_worker(task, self._processing_finished, "Ошибка записи в таблицу")

    def _processing_finished(self, result: str) -> None:
        self._set_busy(False, result)
        QMessageBox.information(self, "Google Sheets", result)

    def on_logout(self) -> None:
        if (
            QMessageBox.question(
                self,
                "Выход из аккаунта",
                "Удалить сохранённую авторизацию Google?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            == QMessageBox.StandardButton.Yes
        ):
            revoke_credentials()
            self.services = None
            self.status_label.setText("Авторизация Google удалена")

    def keyPressEvent(self, event) -> None:
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_O:
                self.open_local_image()
                return
            if event.key() == Qt.Key.Key_V and not isinstance(self.focusWidget(), QLineEdit):
                if not self.image_view.paste_from_clipboard():
                    self._show_warning("В буфере обмена нет изображения, файла или ссылки Drive.")
                return
        super().keyPressEvent(event)

    def eventFilter(self, watched, event) -> bool:
        root = getattr(self, "_chrome_root", None)
        if watched is root:
            if event.type() == QEvent.Type.MouseButtonPress:
                if (
                    isinstance(event, QMouseEvent)
                    and event.button() == Qt.MouseButton.LeftButton
                    and not self.isMaximized()
                ):
                    edges = self._edges_at(event.position().toPoint())
                    handle = self.windowHandle()
                    if edges and handle and handle.startSystemResize(edges):
                        event.accept()
                        return True
            elif event.type() == QEvent.Type.MouseMove:
                if isinstance(event, QMouseEvent):
                    self._update_resize_cursor(event.position().toPoint())
            elif event.type() == QEvent.Type.Leave:
                self._clear_resize_cursor()
        elif isinstance(watched, QWidget) and watched.window() is self:
            if event.type() in (QEvent.Type.Enter, QEvent.Type.MouseMove):
                self._clear_resize_cursor()
        return super().eventFilter(watched, event)

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            self._sync_window_state()

    def _edges_at(self, point: QPoint) -> Qt.Edge:
        edges = Qt.Edge(0)
        root = getattr(self, "_chrome_root", self)
        if point.x() <= self.BORDER_WIDTH:
            edges |= Qt.Edge.LeftEdge
        elif point.x() >= root.width() - self.BORDER_WIDTH:
            edges |= Qt.Edge.RightEdge
        if point.y() <= self.BORDER_WIDTH:
            edges |= Qt.Edge.TopEdge
        elif point.y() >= root.height() - self.BORDER_WIDTH:
            edges |= Qt.Edge.BottomEdge
        return edges

    def _update_resize_cursor(self, point: QPoint) -> None:
        root = getattr(self, "_chrome_root", None)
        if root is None:
            return
        if self.isMaximized():
            self._clear_resize_cursor()
            return
        edges = self._edges_at(point)
        if edges in (Qt.Edge.LeftEdge, Qt.Edge.RightEdge):
            root.setCursor(Qt.CursorShape.SizeHorCursor)
        elif edges in (Qt.Edge.TopEdge, Qt.Edge.BottomEdge):
            root.setCursor(Qt.CursorShape.SizeVerCursor)
        elif edges in (
            Qt.Edge.TopEdge | Qt.Edge.LeftEdge,
            Qt.Edge.BottomEdge | Qt.Edge.RightEdge,
        ):
            root.setCursor(Qt.CursorShape.SizeFDiagCursor)
        elif edges:
            root.setCursor(Qt.CursorShape.SizeBDiagCursor)
        else:
            self._clear_resize_cursor()

    def _clear_resize_cursor(self) -> None:
        root = getattr(self, "_chrome_root", None)
        if root is not None:
            root.unsetCursor()

    def _sync_window_state(self) -> None:
        margin = 0 if self.isMaximized() else self.BORDER_WIDTH
        outer = getattr(self, "_outer_layout", None)
        if outer is not None:
            outer.setContentsMargins(margin, margin, margin, margin)
        self._clear_resize_cursor()
        if hasattr(self, "title_bar"):
            self.title_bar.sync_maximized_state()

    def _populate_combo(self, combo: QComboBox, items: list[DriveItem]) -> None:
        combo.blockSignals(True)
        combo.clear()
        counts = Counter(item.name for item in items)
        for item in items:
            label = item.name if counts[item.name] == 1 else f"{item.name} ({item.id[:8]})"
            combo.addItem(label, item)
        combo.blockSignals(False)

    @staticmethod
    def _clear_combo(combo: QComboBox) -> None:
        combo.blockSignals(True)
        combo.clear()
        combo.blockSignals(False)

    @staticmethod
    def _current_item(combo: QComboBox) -> DriveItem | None:
        item = combo.currentData()
        return item if isinstance(item, DriveItem) else None

    def _set_busy(self, busy: bool, status: str | None = None) -> None:
        self.progress.setVisible(busy)
        self._set_status_dot(busy)
        if status:
            self.status_label.setText(status)

    def _show_warning(self, message: str) -> None:
        self.status_label.setText(message)
        QMessageBox.warning(self, "Vision Extract AI", message)

    def _show_error(self, message: str) -> None:
        self._set_busy(False, message)
        QMessageBox.critical(self, "Vision Extract AI", message)

    def _worker_error(self, prefix: str, message: str) -> None:
        self._show_error(f"{prefix}: {message}")

    def _run_worker(
        self,
        task: Callable[[], Any],
        on_success: Callable[[Any], None],
        error_prefix: str,
    ) -> None:
        thread = QThread(self)
        worker = Worker(task)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.result.connect(on_success)
        worker.error.connect(lambda message: self._worker_error(error_prefix, message))
        worker.finished.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(lambda: self._cleanup_worker(thread, worker))
        self._threads.append(thread)
        self._workers.append(worker)
        thread.start()

    def _cleanup_worker(self, thread: QThread, worker: Worker) -> None:
        if thread in self._threads:
            self._threads.remove(thread)
        if worker in self._workers:
            self._workers.remove(worker)
