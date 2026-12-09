"""Choose an approach, generate an image and see the result."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup, QHBoxLayout, QLabel, QPushButton, QTextEdit, QVBoxLayout,
    QWidget,
)

from frontend.aero import (
    BLUE, GREEN, ORANGE, AeroProgressBar, CommandLink, ImageView,
    details_html, main_instruction, orb_icon, set_role,
)

GROUPS = {
    "A": ("Basic", "Uses only the event's basic information. 1 AI call.",
          BLUE),
    "B": ("Context-aware", "Adds weather, season and surroundings. "
          "2 AI calls.", GREEN),
    "C": ("Feedback-based", "Checks its first image, then makes an improved "
          "one. 5 AI calls.", ORANGE),
}


class GenerationPanel(QWidget):

    generate_requested = Signal(object, str)  # EventRow, group
    open_image = Signal(object)  # path

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.row = None
        self.busy = False       # any background work is running
        self.generating = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 10, 14, 12)
        layout.setSpacing(4)
        layout.addWidget(main_instruction("How should the image be made?"))

        self.group_buttons = QButtonGroup(self)
        self.cards = {}
        for group, (title, description, color) in GROUPS.items():
            card = CommandLink(
                orb_icon(group, color), f"Group {group}: {title}", description
            )
            self.cards[group] = card
            self.group_buttons.addButton(card)
            layout.addWidget(card)
        self.cards["A"].setChecked(True)
        self.group_buttons.buttonToggled.connect(lambda *_: self._refresh())

        action = QHBoxLayout()
        action.setContentsMargins(0, 6, 0, 4)
        self.button = QPushButton("Generate image")
        self.button.setDefault(True)
        self.button.clicked.connect(self._on_generate)
        action.addWidget(self.button)
        self.progress = AeroProgressBar()
        self.progress.hide()
        action.addWidget(self.progress, 1)
        action.addStretch()
        layout.addLayout(action)

        self.message = QLabel()
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        self.message.setWordWrap(True)
        layout.addWidget(self.message)

        images = QHBoxLayout()
        self.initial_column, self.initial_view, _ = \
            self._image_column("First image", "")
        self.final_column, self.final_view, self.final_title = \
            self._image_column("", "Your image will appear here")
        images.addWidget(self.initial_column, 1)
        images.addWidget(self.final_column, 1)
        layout.addLayout(images, 3)

        self.details = QTextEdit()
        self.details.setReadOnly(True)
        self.details.setAccessibleName("Generation details")
        layout.addWidget(self.details, 1)

        self._clear_result()
        self._refresh()

    def _image_column(self, title, placeholder):
        column = QWidget()
        layout = QVBoxLayout(column)
        layout.setContentsMargins(0, 0, 0, 0)
        label = QLabel(title)
        set_role(label, "hint")
        view = ImageView(placeholder)
        view.clicked.connect(lambda: self.open_image.emit(view.path))
        layout.addWidget(label)
        layout.addWidget(view, 1)
        return column, view, label

    @property
    def group(self):
        for group, card in self.cards.items():
            if card.isChecked():
                return group

    # --- State -------------------------------------------------------------

    def set_event(self, row):
        self.row = row
        self._refresh()

    def set_busy(self, busy):
        self.busy = busy
        self._refresh()

    def _refresh(self):
        """Enable the button, or explain why it's disabled."""
        problem = self.controller.generation_problem(self.row, self.group)
        self.button.setEnabled(problem is None and not self.busy)
        for card in self.cards.values():
            card.setEnabled(not self.generating)

        if not self.generating:
            if problem:
                self._say(problem, error=bool(self.row))
            else:
                self._say(f"Ready to generate an image of "
                          f"\"{self.row.name}\".")

    def _say(self, text, error=False):
        set_role(self.message, "error" if error else "hint")
        self.message.setText(text)

    def _clear_result(self):
        self.initial_column.hide()
        self.initial_view.set_image(None)
        self.final_view.set_image(None)
        self.final_title.setText("")
        self.details.hide()

    # --- Generating --------------------------------------------------------

    def _on_generate(self):
        self.generate_requested.emit(self.row, self.group)

    def start(self):
        self.generating = True
        self._clear_result()
        self.final_view.placeholder = "Working on it..."
        self.progress.setValue(0)
        self.progress.show()
        self._say("Starting...")

    def show_progress(self, text, done, total):
        # Half a step ahead, so the bar shows movement during the first call.
        self.progress.setRange(0, total * 2)
        self.progress.setValue(min(done * 2 + 1, total * 2))
        step = min(done + 1, total)
        self._say(f"Step {step} of {total}: {text}" if total > 1 else text)

    def _stop(self):
        self.generating = False
        self.progress.hide()
        self.final_view.placeholder = "Your image will appear here"
        self.final_view.update()
        self._refresh()

    def finish(self, record, store):
        self._stop()
        self.final_view.set_image(store.get_image_path(record["filename"]))
        name = record["event"].get("name")
        self.final_title.setText(f"{name}, Group {record['group']}")

        initial = record.get("initial_filename")
        self.initial_column.setVisible(bool(initial))
        if initial:
            self.initial_view.set_image(store.get_image_path(initial))
            self.final_title.setText("Improved image")

        self.details.setHtml(details_html([
            ("First prompt", record.get("initial_prompt")),
            ("Feedback", record.get("feedback")),
            ("Prompt", record.get("prompt")),
        ]))
        self.details.show()
        self._say(f"Saved to the dataset as {record['filename']}.")

    def fail(self, text):
        self._stop()
        self._say(text, error=True)
