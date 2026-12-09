"""Browse and filter generated images and their metadata (SRS 3.2.5)."""

from PySide6.QtCore import (
    QAbstractListModel, QModelIndex, QRectF, QSize, Qt, QThreadPool, Signal,
    Slot,
)
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup, QComboBox, QHBoxLayout, QLabel, QLineEdit, QListView,
    QPushButton, QSplitter, QStyle, QStyledItemDelegate, QTextEdit,
    QVBoxLayout, QWidget,
)

from dataset_store import DatasetError
from frontend.aero import (
    ImageView, details_html, main_instruction, read_image, set_role,
    vertical_gradient,
)

THUMBNAIL_SIZE = 112
CELL_SIZE = QSize(136, 172)


def event_of(record):
    event = record.get("event")
    return event if isinstance(event, dict) else {}


def event_label(record):
    return str(event_of(record).get("name")
               or f"Event {record.get('event_id')}")


def created_label(record):
    return str(record.get("created_at") or "").replace("T", " ")


class RecordModel(QAbstractListModel):
    """Dataset records. Thumbnails load in the background when first seen."""

    _loaded = Signal(str, QImage)

    def __init__(self, store, parent=None):
        super().__init__(parent)
        self.store = store
        self.records = []
        self._thumbnails = {}  # filename -> QPixmap (null if unreadable)
        self._pending = set()
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(2)
        self._loaded.connect(self._on_loaded)

    def set_records(self, records):
        self.beginResetModel()
        self.records = records
        # Try unreadable images again: they may have been fixed or restored.
        self._thumbnails = {
            name: pixmap for name, pixmap in self._thumbnails.items()
            if not pixmap.isNull()
        }
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.records)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or index.row() >= len(self.records):
            return None
        record = self.records[index.row()]

        if role == Qt.ItemDataRole.DisplayRole:
            date = created_label(record)[:10]
            return f"{event_label(record)}\n" \
                   f"Group {record.get('group')}  {date}"
        if role == Qt.ItemDataRole.ToolTipRole:
            return str(record.get("filename"))
        return None

    def thumbnail(self, row):
        """Return the thumbnail, or None if it is still loading."""
        filename = str(self.records[row].get("filename"))
        if filename in self._thumbnails:
            return self._thumbnails[filename]

        if filename not in self._pending:
            self._pending.add(filename)
            path = self.store.get_image_path(filename)
            self._pool.start(lambda: self._load(filename, path))
        return None

    def _load(self, filename, path):  # runs on a pool thread
        image = read_image(path, THUMBNAIL_SIZE * 2)
        try:
            self._loaded.emit(filename, image)
        except RuntimeError:
            pass  # the window was closed

    @Slot(str, QImage)
    def _on_loaded(self, filename, image):
        self._pending.discard(filename)
        self._thumbnails[filename] = QPixmap.fromImage(image)
        for row, record in enumerate(self.records):
            if record.get("filename") == filename:
                index = self.index(row)
                self.dataChanged.emit(index, index)

    def stop(self):
        self._pool.clear()
        self._pool.waitForDone(2000)


class ThumbnailDelegate(QStyledItemDelegate):
    """Draws one image as a Windows 7 Explorer thumbnail."""

    def sizeHint(self, option, index):
        return CELL_SIZE

    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        cell = QRectF(option.rect).adjusted(2.5, 2.5, -2.5, -2.5)

        selected = option.state & QStyle.StateFlag.State_Selected
        hovered = option.state & QStyle.StateFlag.State_MouseOver
        if selected or hovered:
            colors = ("#dcebfc", "#c1dbfc", "#7da2ce") if selected \
                else ("#fafcfe", "#ebf3fd", "#b8d6fb")
            painter.setBrush(
                vertical_gradient(cell, (0, colors[0]), (1, colors[1]))
            )
            painter.setPen(QPen(QColor(colors[2]), 1))
            painter.drawRoundedRect(cell, 3, 3)

        self._paint_thumbnail(painter, cell, index)

        text = QRectF(cell.x() + 4, cell.bottom() - 40, cell.width() - 8, 36)
        painter.setPen(QColor("#1e1e1e"))
        for number, line in enumerate(index.data().split("\n")):
            line = option.fontMetrics.elidedText(
                line, Qt.TextElideMode.ElideRight, int(text.width())
            )
            painter.drawText(
                QRectF(text.x(), text.y() + number * 18, text.width(), 18),
                Qt.AlignmentFlag.AlignCenter, line
            )
            painter.setPen(QColor("#5a6472"))
        painter.restore()

    def _paint_thumbnail(self, painter, cell, index):
        area = QRectF(
            cell.center().x() - THUMBNAIL_SIZE / 2, cell.y() + 6,
            THUMBNAIL_SIZE, THUMBNAIL_SIZE
        )
        pixmap = index.model().thumbnail(index.row())

        if pixmap is None or pixmap.isNull():
            painter.setPen(QPen(QColor("#d3dce7"), 1))
            painter.setBrush(QColor("#f7fafd"))
            painter.drawRect(area)
            painter.setPen(QColor("#7b8794"))
            painter.drawText(
                area, Qt.AlignmentFlag.AlignCenter,
                "Loading..." if pixmap is None else "Missing"
            )
            return

        size = pixmap.size().scaled(
            THUMBNAIL_SIZE - 8, THUMBNAIL_SIZE - 8,
            Qt.AspectRatioMode.KeepAspectRatio
        )
        picture = QRectF(0, 0, size.width(), size.height())
        picture.moveCenter(area.center())
        frame = picture.adjusted(-4, -4, 4, 4)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 35))
        painter.drawRect(frame.translated(2, 2))
        painter.setPen(QPen(QColor("#b4bfcc"), 1))
        painter.setBrush(QColor("white"))
        painter.drawRect(frame)
        painter.drawPixmap(picture, pixmap, QRectF(pixmap.rect()))


class DatasetViewer(QWidget):

    open_image = Signal(object)  # path
    count_changed = Signal(int)

    def __init__(self, store):
        super().__init__()
        self.store = store
        self.record = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 12)
        layout.addWidget(main_instruction("Browse your images"))
        layout.addLayout(self._build_filters())

        self.message = QLabel()
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        self.message.setWordWrap(True)
        layout.addWidget(self.message)

        self.model = RecordModel(store, self)
        self.view = QListView()
        self.view.setAccessibleName("Images")
        self.view.setModel(self.model)
        self.view.setItemDelegate(ThumbnailDelegate(self.view))
        self.view.setViewMode(QListView.ViewMode.IconMode)
        self.view.setResizeMode(QListView.ResizeMode.Adjust)
        self.view.setMovement(QListView.Movement.Static)
        self.view.setUniformItemSizes(True)
        self.view.setMouseTracking(True)
        self.view.setVerticalScrollMode(
            QListView.ScrollMode.ScrollPerPixel
        )
        self.view.selectionModel().currentChanged.connect(
            lambda current, _: self._show(current.row())
        )
        self.view.doubleClicked.connect(lambda _: self._open())

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(8)
        splitter.addWidget(self.view)
        splitter.addWidget(self._build_details())
        splitter.setSizes([560, 330])
        splitter.setStretchFactor(0, 1)
        splitter.setChildrenCollapsible(False)
        layout.addWidget(splitter, 1)

        self._show(-1)

    def _build_filters(self):
        self.event_filter = QComboBox()
        self.event_filter.setAccessibleName("Filter by event")
        self.event_filter.addItem("All events", None)
        self.group_filter = QComboBox()
        self.group_filter.setAccessibleName("Filter by group")
        self.group_filter.addItem("All groups", None)
        for group in "ABC":
            self.group_filter.addItem(f"Group {group}", group)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search prompts, names and locations")
        self.search.setAccessibleName("Search")
        self.search.setClearButtonEnabled(True)
        self.clear_button = QPushButton("Clear filters")

        self.event_filter.currentIndexChanged.connect(
            lambda _: self.apply_filters()
        )
        self.group_filter.currentIndexChanged.connect(
            lambda _: self.apply_filters()
        )
        self.search.textChanged.connect(lambda _: self.apply_filters())
        self.clear_button.clicked.connect(self.clear_filters)

        row = QHBoxLayout()
        row.addWidget(self.event_filter)
        row.addWidget(self.group_filter)
        row.addWidget(self.search, 1)
        row.addWidget(self.clear_button)
        return row

    def _build_details(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)

        self.image = ImageView("Select an image to see its details")
        self.image.clicked.connect(self._open)
        layout.addWidget(self.image, 3)

        # Group C only: switch between the two images.
        self.versions = QWidget()
        versions = QHBoxLayout(self.versions)
        versions.setContentsMargins(0, 0, 0, 0)
        self.final_button = QPushButton("Improved image")
        self.initial_button = QPushButton("First image")
        buttons = QButtonGroup(self)
        for button in (self.final_button, self.initial_button):
            button.setCheckable(True)
            buttons.addButton(button)
            versions.addWidget(button)
        self.final_button.setChecked(True)
        buttons.buttonToggled.connect(lambda *_: self._show_image())
        layout.addWidget(self.versions)

        self.details = QTextEdit()
        self.details.setReadOnly(True)
        self.details.setAccessibleName("Image details")
        layout.addWidget(self.details, 2)
        return panel

    # --- Loading and filtering ---------------------------------------------

    def refresh(self):
        """Reload the dataset from disk."""
        try:
            records = self.store.filter_records()
        except DatasetError as error:
            self.model.set_records([])
            self._show(-1)
            self._say(f"The dataset could not be read. {error}", error=True)
            self.count_changed.emit(0)
            return

        names = {}
        for record in records:
            key = record.get("event_id")
            if isinstance(key, (int, str)):
                names[key] = event_label(record)

        current = self.event_filter.currentData()
        self.event_filter.blockSignals(True)
        self.event_filter.clear()
        self.event_filter.addItem("All events", None)
        for event_id, name in names.items():
            self.event_filter.addItem(f"{name} ({event_id})", event_id)
        if current is not None:
            self.event_filter.setCurrentIndex(
                max(self.event_filter.findData(current), 0)
            )
        self.event_filter.blockSignals(False)

        self.count_changed.emit(len(records))
        self.apply_filters()

    def apply_filters(self):
        try:
            records = self.store.filter_records(
                event_id=self.event_filter.currentData(),
                group=self.group_filter.currentData(),
                text=self.search.text().strip() or None,
            )
        except DatasetError as error:
            self._say(f"The dataset could not be read. {error}", error=True)
            return

        records.reverse()  # newest first
        selected_id = self.record.get("image_id") if self.record else None
        self.model.set_records(records)

        filtered = self.event_filter.currentIndex() > 0 or \
            self.group_filter.currentIndex() > 0 or \
            bool(self.search.text().strip())
        self.clear_button.setEnabled(filtered)
        if records:
            noun = "image" if len(records) == 1 else "images"
            self._say(f"{len(records)} {noun}")
        elif filtered:
            self._say("No images match these filters.")
        else:
            self._say("No images yet. Generate one to start your dataset.")

        for row, record in enumerate(records):
            if selected_id and record.get("image_id") == selected_id:
                self.view.setCurrentIndex(self.model.index(row))
                return
        self._show(-1)

    def clear_filters(self):
        for widget in (self.event_filter, self.group_filter, self.search):
            widget.blockSignals(True)
        self.event_filter.setCurrentIndex(0)
        self.group_filter.setCurrentIndex(0)
        self.search.clear()
        for widget in (self.event_filter, self.group_filter, self.search):
            widget.blockSignals(False)
        self.apply_filters()

    def _say(self, text, error=False):
        set_role(self.message, "error" if error else "hint")
        self.message.setText(text)

    # --- Details -----------------------------------------------------------

    def _show(self, row):
        if not 0 <= row < len(self.model.records):
            self.record = None
            self.versions.hide()
            self.image.set_image(None)
            self.details.clear()
            return

        record = self.record = self.model.records[row]
        event = event_of(record)
        self.versions.setVisible(bool(record.get("initial_filename")))
        self.final_button.setChecked(True)
        self._show_image()
        self.details.setHtml(details_html([
            ("Event", event_label(record)),
            ("Event ID", record.get("event_id")),
            ("Location", event.get("location")),
            ("Event date", event.get("date")),
            ("Group", record.get("group")),
            ("Created", created_label(record)),
            ("Prompt", record.get("prompt")),
            ("First prompt", record.get("initial_prompt")),
            ("Feedback", record.get("feedback")),
            ("File", record.get("filename")),
        ]))

    def _show_image(self):
        if self.record is None:
            return
        key = "initial_filename" if self.initial_button.isChecked() \
            else "filename"
        self.image.set_image(
            self.store.get_image_path(str(self.record.get(key)))
        )

    def _open(self):
        if self.image.has_image:
            self.open_image.emit(self.image.path)
