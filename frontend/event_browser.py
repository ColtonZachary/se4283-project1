"""Event list: view and select an event (SRS 3.2.1)."""

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QLabel, QListWidget, QListWidgetItem, QTextEdit, QVBoxLayout, QWidget,
)

from frontend.aero import (
    BLUE, RED, details_html, main_instruction, orb_icon, set_role,
)


class EventBrowser(QWidget):

    event_selected = Signal(object)  # EventRow or None

    def __init__(self):
        super().__init__()
        self.rows = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 6, 12)
        layout.addWidget(main_instruction("Choose an event"))

        self.list = QListWidget()
        self.list.setIconSize(QSize(28, 28))
        self.list.setAccessibleName("Events")
        self.list.currentRowChanged.connect(self._on_row_changed)
        layout.addWidget(self.list, 3)

        self.problem = QLabel()
        self.problem.setTextFormat(Qt.TextFormat.PlainText)
        self.problem.setWordWrap(True)
        set_role(self.problem, "error")
        self.problem.hide()
        layout.addWidget(self.problem)

        self.details = QTextEdit()
        self.details.setReadOnly(True)
        self.details.setAccessibleName("Event details")
        layout.addWidget(self.details, 4)

    @property
    def selected(self):
        index = self.list.currentRow()
        return self.rows[index] if 0 <= index < len(self.rows) else None

    def set_rows(self, rows):
        """Show these events, keeping the current selection if possible."""
        previous = self.selected
        previous_id = previous.event.get("event_id") if previous else None

        self.list.blockSignals(True)
        self.list.clear()
        self.rows = rows
        for row in rows:
            location = row.event.get("location") or "Unknown location"
            subtitle = "Can't be used" if row.errors else location
            icon = orb_icon("!", RED, 28) if row.errors \
                else orb_icon(row.name[:1].upper(), BLUE, 28)
            item = QListWidgetItem(icon, f"{row.name}\n{subtitle}")
            self.list.addItem(item)

        index = 0 if rows else -1
        for position, row in enumerate(rows):
            if previous_id and row.event.get("event_id") == previous_id:
                index = position
                break
        self.list.setCurrentRow(index)
        self.list.blockSignals(False)
        self._on_row_changed(index)

    def _on_row_changed(self, index):
        row = self.selected

        self.problem.setVisible(bool(row and row.errors))
        if row is None:
            self.details.clear()
        else:
            event = row.event
            context = event.get("context")
            context = context if isinstance(context, dict) else {}
            self.problem.setText("\n".join(row.errors))
            self.details.setHtml(details_html(
                [
                    ("Description", event.get("description")),
                    ("Location", event.get("location")),
                    ("Date", event.get("date")),
                    ("Time", event.get("time")),
                    ("Event ID", event.get("event_id")),
                ] + [
                    (str(key).replace("_", " ").capitalize(), value)
                    for key, value in context.items()
                ]
            ))

        self.event_selected.emit(row)
