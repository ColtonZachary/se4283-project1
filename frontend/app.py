"""Main window. Start it with `python gui.py` from the project root."""

import sys

from PySide6.QtCore import QSize, Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QFrame, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QPushButton, QSizePolicy, QSplitter, QStackedWidget,
    QTextEdit, QVBoxLayout, QWidget,
)

from config import PROJECT_ROOT, ConfigError, load_config
from frontend.aero import (
    BLUE, GREEN, RED, AeroDialog, AeroFrame, apply_theme, orb_icon,
)
from frontend.controller import AppController, EventLoadError, describe_error
from frontend.dataset_viewer import DatasetViewer
from frontend.event_browser import EventBrowser
from frontend.generation_panel import GenerationPanel
from frontend.tasks import BackgroundTask
from logging_setup import configure_logging

TITLE = "Synthetic Image Dataset Generator"


class MainWindow(AeroFrame, QWidget):

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.setup_frame(
            TITLE, orb_icon("S", BLUE), ("minimize", "maximize", "close"),
            resizable=True
        )
        self.setMinimumSize(940, 660)
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1180, screen.width()), min(800, screen.height()))

        self.generation = BackgroundTask(self)
        self.validation = BackgroundTask(self)

        self.events = EventBrowser()
        self.panel = GenerationPanel(controller)
        self.viewer = DatasetViewer(controller.store)

        layout = QVBoxLayout(self.body)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(0)
        layout.addWidget(self._build_command_bar())
        middle = QHBoxLayout()
        middle.setSpacing(0)
        middle.addWidget(self._build_navigation())
        middle.addWidget(self._build_pages(), 1)
        layout.addLayout(middle, 1)
        layout.addWidget(self._build_details_pane())

        self._connect()
        self.reload_events()
        self.viewer.refresh()

    # --- Layout ------------------------------------------------------------

    def _build_command_bar(self):
        bar = QFrame()
        bar.setObjectName("commandBar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(6, 3, 6, 3)
        layout.setSpacing(2)

        self.load_button = QPushButton("Load events...")
        self.reload_button = QPushButton("Reload")
        self.reload_button.setToolTip("Reload the events file and dataset")
        self.validate_button = QPushButton("Validate dataset")
        self.folder_button = QPushButton("Open image folder")
        for button in (self.load_button, self.reload_button,
                       self.validate_button, self.folder_button):
            layout.addWidget(button)
        layout.addStretch()
        return bar

    def _build_navigation(self):
        self.nav = QListWidget()
        self.nav.setObjectName("nav")
        self.nav.setAccessibleName("Pages")
        self.nav.setFixedWidth(166)
        self.nav.setIconSize(QSize(20, 20))
        for text, icon in (("Generate images", orb_icon("+", GREEN, 20)),
                           ("Browse dataset", orb_icon("≡", BLUE, 20))):
            item = QListWidgetItem(icon, text)
            item.setSizeHint(QSize(0, 36))
            self.nav.addItem(item)
        return self.nav

    def _build_pages(self):
        generate_page = QSplitter(Qt.Orientation.Horizontal)
        generate_page.setHandleWidth(8)
        generate_page.addWidget(self.events)
        generate_page.addWidget(self.panel)
        generate_page.setSizes([300, 680])
        generate_page.setStretchFactor(1, 1)
        generate_page.setChildrenCollapsible(False)

        self.pages = QStackedWidget()
        self.pages.addWidget(generate_page)
        self.pages.addWidget(self.viewer)
        return self.pages

    def _build_details_pane(self):
        pane = QFrame()
        pane.setObjectName("detailsPane")
        layout = QHBoxLayout(pane)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(10)

        self._status_icons = {
            "ok": orb_icon("i", BLUE, 24),
            "busy": orb_icon("…", GREEN, 24),
            "error": orb_icon("!", RED, 24),
        }
        self.status_icon = QLabel()
        layout.addWidget(self.status_icon)

        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        # A long message must never widen the window.
        self.status.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        layout.addWidget(self.status, 1)

        self.count = QLabel()
        self.count.setObjectName("hint")
        layout.addWidget(self.count)
        return pane

    def _connect(self):
        self.load_button.clicked.connect(self._choose_events_file)
        self.reload_button.clicked.connect(self._reload_all)
        self.validate_button.clicked.connect(lambda: self.validate())
        self.folder_button.clicked.connect(self._open_folder)
        self.nav.currentRowChanged.connect(self.pages.setCurrentIndex)
        self.nav.setCurrentRow(0)

        self.events.event_selected.connect(self.panel.set_event)
        self.panel.generate_requested.connect(self.generate)
        self.panel.open_image.connect(self._open_path)
        self.viewer.open_image.connect(self._open_path)
        self.viewer.count_changed.connect(
            lambda count: self.count.setText(
                f"{count} image{'' if count == 1 else 's'} in the dataset"
            )
        )

        self.generation.progress.connect(self._on_progress)
        self.generation.succeeded.connect(self._on_generated)
        self.generation.failed.connect(self._on_generation_failed)
        self.validation.succeeded.connect(self._on_validated)
        self.validation.failed.connect(self._on_validation_failed)

    def set_status(self, text, kind="ok"):
        lines = text.splitlines()
        self.status.setText(lines[0] if lines else "")
        self.status.setToolTip(text)
        self.status_icon.setPixmap(
            self._status_icons[kind].pixmap(QSize(24, 24))
        )

    def _update_busy(self):
        # One at a time: validating during a save could report false problems.
        busy = self.generation.is_running or self.validation.is_running
        self.panel.set_busy(busy)
        self.validate_button.setEnabled(not busy)

    # --- Events ------------------------------------------------------------

    def reload_events(self, path=None):
        try:
            rows = self.controller.load_events(path)
        except EventLoadError as error:
            self.set_status(describe_error(error), "error")
            return False

        self.events.set_rows(rows)
        bad = sum(1 for row in rows if row.errors)
        noun = "event" if len(rows) == 1 else "events"
        text = f"Loaded {len(rows)} {noun} from " \
               f"{self.controller.events_file.name}"
        if bad:
            self.set_status(f"{text}. {bad} can't be used.", "error")
        else:
            self.set_status(f"{text}.")
        return True

    def _choose_events_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Load events", str(self.controller.events_file.parent),
            "Event files (*.json)"
        )
        if path and self.reload_events(path):
            self.nav.setCurrentRow(0)

    def _reload_all(self):
        self.reload_events()
        self.viewer.refresh()

    # --- Generating --------------------------------------------------------

    def generate(self, row, group):
        if self.generation.is_running or self.validation.is_running:
            return
        self.panel.start()
        self.generation.start(
            lambda report: self.controller.generate(row.event, group, report)
        )
        self._update_busy()
        self.set_status(f"Generating a Group {group} image...", "busy")

    def _on_progress(self, text, done, total):
        self.panel.show_progress(text, done, total)
        self.set_status(text, "busy")

    def _on_generated(self, record):
        self._update_busy()
        self.panel.finish(record, self.controller.store)
        self.viewer.refresh()
        self.set_status(f"Image saved: {record['filename']}")

    def _on_generation_failed(self, message):
        self._update_busy()
        self.panel.fail(message)
        self.set_status("The image could not be generated.", "error")

    # --- Validating --------------------------------------------------------

    def validate(self, fix=False):
        if self.generation.is_running or self.validation.is_running:
            return
        self.validation.start(lambda _: self.controller.validate(fix))
        self._update_busy()
        self.set_status("Validating the dataset...", "busy")

    def _on_validated(self, report):
        self._update_busy()
        self.viewer.refresh()
        count = len(report.issues)
        if count:
            noun = "problem" if count == 1 else "problems"
            self.set_status(f"Validation found {count} {noun}.", "error")
        else:
            self.set_status("Validation found no problems.")
        self._show_report(report)

    def _on_validation_failed(self, message):
        self._update_busy()
        self.set_status(message, "error")

    def _show_report(self, report):
        count = len(report.issues)
        heading = "No problems found" if not count else \
            f"{count} problem{'' if count == 1 else 's'} found"
        message = f"Checked {report.records_checked} records and " \
                  f"{report.images_checked} images."
        if report.normalized:
            message += f" Converted {len(report.normalized)} to RGB PNG."

        dialog = AeroDialog(self, "Dataset validation", heading, message)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        if count:
            issues = QTextEdit()
            issues.setReadOnly(True)
            issues.setPlainText("\n".join(str(i) for i in report.issues))
            issues.setMinimumSize(560, 200)
            dialog.content.addWidget(issues)
        if any(issue.kind == "wrong-format" for issue in report.issues):
            def convert():
                dialog.accept()
                self.validate(fix=True)
            dialog.add_button("Convert images to PNG", convert)
        dialog.add_button("Close", dialog.accept, default=True)
        self.report_dialog = dialog
        dialog.open()

    # --- Opening files and closing -----------------------------------------

    def _open_path(self, path):
        url = QUrl.fromLocalFile(str(path))
        if not QDesktopServices.openUrl(url):
            self.set_status(f"Could not open {path}", "error")

    def _open_folder(self):
        folder = self.controller.store.images_dir
        if folder.is_dir():
            self._open_path(folder)
        else:
            self.set_status("There are no images yet.")

    def closeEvent(self, event):
        if self.generation.is_running and not self._confirm_close():
            event.ignore()
            return
        self.viewer.model.stop()
        event.accept()

    def _confirm_close(self):
        dialog = AeroDialog(
            self, TITLE, "An image is still being generated",
            "If you close now, the image will be lost."
        )
        dialog.add_button("Close anyway", dialog.accept)
        dialog.add_button("Keep working", dialog.reject, default=True)
        return dialog.exec() == AeroDialog.DialogCode.Accepted


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(TITLE)
    apply_theme(app)

    try:
        config = load_config()
    except ConfigError as error:
        dialog = AeroDialog(None, TITLE, "The settings could not be loaded",
                            str(error))
        dialog.add_button("Close", dialog.accept, default=True)
        dialog.exec()
        return 1

    log_file = config.get("logging", {}).get("log_file", "logs/errors.log")
    configure_logging(PROJECT_ROOT / log_file)

    window = MainWindow(AppController(config))
    window.show()
    return app.exec()
