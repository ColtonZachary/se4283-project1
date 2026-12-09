"""Windows 7 Aero look: glass window frame, glossy controls and stylesheet."""

import html
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor, QFont, QIcon, QImageReader, QLinearGradient, QPainter,
    QPainterPath, QPalette, QPen, QPixmap, QPolygonF, QRadialGradient,
)
from PySide6.QtWidgets import (
    QAbstractButton, QDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout,
    QLabel, QProgressBar, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

ASSETS = Path(__file__).resolve().parent / "assets"

FRAME_WIDTH = 8
CORNER_RADIUS = 7

BLUE = "#2a78c8"
GREEN = "#3f9b2f"
ORANGE = "#e08a1e"
RED = "#c43c2c"

STYLESHEET = """
QWidget { color: #1e1e1e; }
QToolTip { background: #fafafa; border: 1px solid #767676; padding: 3px; }

/* Window contents, inside the glass frame */
#aeroBody { background: white; border: 1px solid #56779b; }
#mainInstruction { color: #003399; font-size: 12pt; }
#hint { color: #5a6472; }
#error { color: #a31515; }

/* Explorer-style command bar */
#commandBar {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #fbfdff, stop:0.49 #e9f1fa, stop:0.5 #dde8f5, stop:1 #d5e3f3);
    border: none; border-bottom: 1px solid #a0afc3;
}
#commandBar QPushButton {
    background: transparent; border: 1px solid transparent;
    color: #1e395b; padding: 4px 10px; min-width: 0;
}
#commandBar QPushButton:hover {
    border: 1px solid #a9bfd8;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #ffffff, stop:0.49 #eef5fd, stop:0.5 #dfebf8, stop:1 #eaf3fc);
}
#commandBar QPushButton:pressed { background: #cfdff0; }
#commandBar QPushButton:focus { border: 1px solid #a9bfd8; }
#commandBar QPushButton:disabled { color: #95a2b3; }

/* Navigation pane and details (status) pane */
#nav {
    background: #f5f9fd; border: none; border-right: 1px solid #d6e1ee;
    padding: 8px 4px; outline: none;
}
#nav::item { padding: 7px 6px; }
#detailsPane {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #f6f9fd, stop:1 #e3ecf7);
    border: none; border-top: 1px solid #cbd8e8;
}

/* Lists */
QListWidget, QListView {
    background: white; border: 1px solid #c8d3e0; outline: none;
    show-decoration-selected: 1;
}
QListWidget::item {
    border: 1px solid transparent; border-radius: 3px; padding: 4px;
    color: #1e1e1e;
}
QListWidget::item:hover {
    border: 1px solid #b8d6fb;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #fafcfe, stop:1 #ebf3fd);
}
QListWidget::item:selected {
    border: 1px solid #7da2ce;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #dcebfc, stop:1 #c1dbfc);
}

/* Buttons */
QPushButton, QComboBox {
    border: 1px solid #707070; border-radius: 3px; padding: 4px 12px;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #f4f4f4, stop:0.49 #ebebeb, stop:0.5 #dddddd, stop:1 #cfcfcf);
}
QPushButton { min-width: 64px; }
QPushButton:hover, QComboBox:hover {
    border: 1px solid #3c7fb1;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #eaf6fd, stop:0.49 #d9f0fc, stop:0.5 #bee6fd, stop:1 #a7d9f5);
}
QPushButton:pressed, QPushButton:checked, QComboBox:on {
    border: 1px solid #2c628b;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #e5f4fc, stop:0.49 #c4e5f6, stop:0.5 #98d1ef, stop:1 #68b3db);
}
QPushButton:focus, QPushButton:default, QComboBox:focus {
    border: 1px solid #3c9fd8;
}
QPushButton:disabled, QComboBox:disabled {
    background: #f4f4f4; border: 1px solid #adb2b5; color: #838383;
}

/* Large selectable options, like Windows 7 command links */
#commandLink {
    background: transparent; border: 1px solid transparent;
    border-radius: 4px; text-align: left;
}
#commandLink:hover, #commandLink:focus {
    border: 1px solid #b8d6fb;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #fdfeff, stop:1 #eef5fd);
}
#commandLink:checked {
    border: 1px solid #7da2ce;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #e6f1fd, stop:1 #cde2fc);
}
#commandLink:checked:focus { border: 1px solid #2c628b; }
#commandLinkTitle { color: #151c8c; font-size: 11pt; }
#commandLinkTitle:disabled, #commandLinkText:disabled { color: #9a9a9a; }
#commandLinkText { color: #3c4450; }

/* Fields */
QLineEdit, QTextEdit {
    background: white; border: 1px solid #b4bac4; border-radius: 2px;
    padding: 3px; selection-background-color: #3399ff;
}
QLineEdit:hover, QLineEdit:focus { border: 1px solid #3d7bad; }
QComboBox { padding: 3px 24px 3px 8px; }
QComboBox::drop-down { border: none; width: 20px; }
QComboBox::down-arrow { image: url("@ASSETS@/arrow.png"); }
QComboBox QAbstractItemView {
    background: white; border: 1px solid #7a8798; color: #1e1e1e;
    selection-background-color: #cfe4fc; selection-color: #1e1e1e;
}

/* Bottom strip of dialogs */
#buttonStrip {
    background: #f0f0f0; border: none; border-top: 1px solid #dfdfdf;
}

QSplitter::handle { background: transparent; }

/* Scroll bars */
QScrollBar:vertical { background: #efeff0; width: 16px; margin: 0; }
QScrollBar:horizontal { background: #efeff0; height: 16px; margin: 0; }
QScrollBar::handle:vertical {
    border: 1px solid #9a9a9a; border-radius: 3px; margin: 1px;
    min-height: 28px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #f6f6f6, stop:0.49 #e9e9eb, stop:0.5 #d8d9dc, stop:1 #c2c4c8);
}
QScrollBar::handle:horizontal {
    border: 1px solid #9a9a9a; border-radius: 3px; margin: 1px;
    min-width: 28px;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #f6f6f6, stop:0.49 #e9e9eb, stop:0.5 #d8d9dc, stop:1 #c2c4c8);
}
QScrollBar::handle:vertical:hover {
    border: 1px solid #3c7fb1;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #e3f4fc, stop:0.49 #d6eefb, stop:0.5 #a9dbf6, stop:1 #9cd0ee);
}
QScrollBar::handle:horizontal:hover {
    border: 1px solid #3c7fb1;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #e3f4fc, stop:0.49 #d6eefb, stop:0.5 #a9dbf6, stop:1 #9cd0ee);
}
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: none; }
"""


def apply_theme(app):
    app.setStyle("Fusion")
    # Aero is a light theme: ignore the system's dark mode.
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)

    palette = app.palette()
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#7b8794"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#3399ff"))
    app.setPalette(palette)

    app.setFont(QFont("Segoe UI", 9))
    app.setStyleSheet(STYLESHEET.replace("@ASSETS@", ASSETS.as_posix()))


# --- Helpers ---------------------------------------------------------------

def vertical_gradient(rect, *stops):
    gradient = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    for position, color in stops:
        gradient.setColorAt(position, QColor(color))
    return gradient


def orb_icon(text, color=BLUE, size=32):
    """A glossy round icon, like the Windows 7 Start orb."""
    scale = 2  # stays sharp on high-DPI screens
    pixmap = QPixmap(size * scale, size * scale)
    pixmap.setDevicePixelRatio(scale)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    base = QColor(color)
    ball = QRectF(1, 1, size - 2, size - 2)
    fill = QRadialGradient(QPointF(size / 2, size * 0.85), size * 0.8)
    fill.setColorAt(0, base.lighter(165))
    fill.setColorAt(0.6, base)
    fill.setColorAt(1, base.darker(130))
    painter.setBrush(fill)
    painter.setPen(QPen(base.darker(170), 1))
    painter.drawEllipse(ball)

    font = QFont("Segoe UI")
    font.setPixelSize(int(size * 0.52))
    font.setBold(True)
    painter.setFont(font)
    painter.setPen(QColor("white"))
    painter.drawText(ball, Qt.AlignmentFlag.AlignCenter, text)

    shine = QRectF(size * 0.16, size * 0.07, size * 0.68, size * 0.42)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(vertical_gradient(
        shine, (0, QColor(255, 255, 255, 190)), (1, QColor(255, 255, 255, 25))
    ))
    painter.drawEllipse(shine)
    painter.end()

    return QIcon(pixmap)


def details_html(pairs):
    """Render (label, value) pairs as a small table; empty values are left out.

    Values come from files and AI models, so they are always escaped.
    """
    rows = []
    for label, value in pairs:
        if value in (None, ""):
            continue
        text = html.escape(str(value)).replace("\n", "<br>")
        rows.append(
            "<tr><td style='color:#5a6472; padding:2px 10px 2px 0; "
            f"white-space:nowrap'>{html.escape(label)}</td>"
            f"<td style='padding:2px 0'>{text}</td></tr>"
        )
    return f"<table>{''.join(rows)}</table>"


def main_instruction(text):
    label = QLabel(text)
    label.setObjectName("mainInstruction")
    return label


def set_role(label, role):
    """Switch a label's stylesheet role, e.g. 'hint' or 'error'."""
    if label.objectName() != role:
        label.setObjectName(role)
        label.style().unpolish(label)
        label.style().polish(label)


# --- Window frame ----------------------------------------------------------

class CaptionButton(QAbstractButton):
    """A glossy minimize, maximize or close button."""

    SIZES = {"minimize": 29, "maximize": 27, "close": 49}

    def __init__(self, kind, parent=None):
        super().__init__(parent)
        self.kind = kind
        self.setFixedSize(self.SIZES[kind], 20)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setToolTip(kind.capitalize())
        self.setAccessibleName(kind.capitalize())

    def enterEvent(self, event):
        self.update()

    def leaveEvent(self, event):
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Extends above the top edge so only the bottom corners look rounded.
        rect = QRectF(0.5, -5.5, self.width() - 1, self.height() + 5)
        red = self.kind == "close" and (
            self.underMouse() or self.window().isActiveWindow()
        )

        if red:
            colors = ["#f0b8ac", "#d9705c", "#bd3a20", "#e58a66"]
        elif self.underMouse():
            colors = ["#e4f3fd", "#a9d5f2", "#5fa9dc", "#9fe0fb"]
        else:
            colors = ["#f3f8fd", "#d5e3f2", "#b3c9e1", "#cfe0f1"]

        fill = vertical_gradient(rect, *zip((0.2, 0.55, 0.57, 1), colors))
        if self.isDown():
            fill = QColor(colors[2]).darker(115)
        elif red and self.underMouse():
            fill = vertical_gradient(
                rect, (0.2, "#ffc9ba"), (0.55, "#f07a5c"),
                (0.57, "#dd3416"), (1, "#ffb070")
            )

        painter.setBrush(fill)
        painter.setPen(QPen(QColor(38, 60, 88, 190), 1))
        painter.drawRoundedRect(rect, 4, 4)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(255, 255, 255, 120), 1))
        painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 3, 3)

        glyph = self._glyph()
        for color, width in (("#3d4a5c", 4.2), ("white", 2.0)):
            painter.setPen(QPen(
                QColor(color), width, Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.SquareCap, Qt.PenJoinStyle.MiterJoin
            ))
            painter.drawPath(glyph)

    def _glyph(self):
        x, y = self.width() / 2, self.height() / 2 - 1
        path = QPainterPath()
        if self.kind == "minimize":
            path.moveTo(x - 4, y + 3)
            path.lineTo(x + 4, y + 3)
        elif self.kind == "maximize":
            path.addRect(QRectF(x - 4.5, y - 3.5, 9, 7))
        else:
            path.moveTo(x - 4, y - 3.5)
            path.lineTo(x + 4, y + 3.5)
            path.moveTo(x + 4, y - 3.5)
            path.lineTo(x - 4, y + 3.5)
        return path


class CaptionBar(QWidget):
    """The glass title bar. Drag to move; double-click to maximize."""

    def __init__(self, window, title, icon, buttons):
        super().__init__(window)
        self.can_maximize = "maximize" in buttons
        self.setFixedHeight(30)
        self.setCursor(Qt.CursorShape.ArrowCursor)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 0, 0, 0)
        layout.setSpacing(0)

        if icon is not None:
            picture = QLabel()
            picture.setPixmap(icon.pixmap(QSize(16, 16)))
            layout.addWidget(picture)
            layout.addSpacing(6)

        label = QLabel(title)
        label.setStyleSheet("color: #0c1624;")
        glow = QGraphicsDropShadowEffect(label)
        glow.setBlurRadius(14)
        glow.setOffset(0, 0)
        glow.setColor(QColor("white"))
        label.setGraphicsEffect(glow)
        layout.addWidget(label)
        layout.addStretch()

        actions = {
            "minimize": window.showMinimized,
            "maximize": self.toggle_maximized,
            "close": window.close,
        }
        for kind in buttons:
            button = CaptionButton(kind)
            button.clicked.connect(actions[kind])
            layout.addWidget(button, 0, Qt.AlignmentFlag.AlignTop)

    def toggle_maximized(self):
        window = self.window()
        if window.isMaximized():
            window.showNormal()
        else:
            window.showMaximized()

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        window = self.window()
        if self.can_maximize and event.position().y() < 4 and \
                not window.isMaximized():
            window.windowHandle().startSystemResize(Qt.Edge.TopEdge)
        else:
            window.windowHandle().startSystemMove()

    def mouseDoubleClickEvent(self, event):
        if self.can_maximize and event.button() == Qt.MouseButton.LeftButton:
            self.toggle_maximized()


class AeroFrame:
    """Mixin that gives a top-level widget a glass frame.

    Put content in `self.body`.
    """

    def setup_frame(self, title, icon=None, buttons=("close",),
                    resizable=False):
        self._resizable = resizable
        self.setWindowTitle(title)
        if icon is not None:
            self.setWindowIcon(icon)
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMouseTracking(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(FRAME_WIDTH, 0, FRAME_WIDTH, FRAME_WIDTH)
        layout.setSpacing(0)
        layout.addWidget(CaptionBar(self, title, icon, buttons))

        self.body = QFrame()
        self.body.setObjectName("aeroBody")
        self.body.setCursor(Qt.CursorShape.ArrowCursor)
        layout.addWidget(self.body, 1)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (event.Type.ActivationChange,
                            event.Type.WindowStateChange):
            for button in self.findChildren(CaptionButton):
                button.update()
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        radius = 0 if self.isMaximized() else CORNER_RADIUS
        shape = QPainterPath()
        shape.addRoundedRect(rect, radius, radius)

        if self.isActiveWindow():
            stops = ((0, "#d3e4f6"), (0.08, "#b4d0ec"), (1, "#a3c3e6"))
        else:
            stops = ((0, "#eaf2fa"), (0.08, "#dbe7f4"), (1, "#d3e1f0"))
        painter.fillPath(shape, vertical_gradient(rect, *stops))

        # Diagonal light streaks across the glass.
        painter.save()
        painter.setClipPath(shape)
        painter.setPen(Qt.PenStyle.NoPen)
        height = rect.height()
        for start, width, alpha in (
            (0.05, 90, 55), (0.22, 40, 40), (0.42, 160, 50), (0.75, 70, 45)
        ):
            x = rect.width() * start + height * 0.3
            painter.setBrush(QColor(255, 255, 255, alpha))
            painter.drawPolygon(QPolygonF([
                QPointF(x, 0), QPointF(x + width, 0),
                QPointF(x + width - height * 0.5, height),
                QPointF(x - height * 0.5, height),
            ]))
        gloss = QRectF(0, 0, rect.width(), 15)
        painter.fillRect(gloss, vertical_gradient(
            gloss, (0, QColor(255, 255, 255, 120)),
            (1, QColor(255, 255, 255, 20))
        ))
        painter.restore()

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(38, 54, 76, 220), 1))
        painter.drawPath(shape)
        painter.setPen(QPen(QColor(255, 255, 255, 170), 1))
        painter.drawRoundedRect(
            rect.adjusted(1, 1, -1, -1), max(radius - 1, 0), max(radius - 1, 0)
        )

    # --- Resizing from the frame edges ---

    def _edges_at(self, position):
        edges = Qt.Edge(0)
        if not self._resizable or self.isMaximized():
            return edges

        x, y = position.x(), position.y()
        corner = FRAME_WIDTH * 2
        near_bottom = y >= self.height() - FRAME_WIDTH
        if x < FRAME_WIDTH or (near_bottom and x < corner):
            edges |= Qt.Edge.LeftEdge
        elif x >= self.width() - FRAME_WIDTH or \
                (near_bottom and x >= self.width() - corner):
            edges |= Qt.Edge.RightEdge
        if near_bottom or (edges and y >= self.height() - corner):
            edges |= Qt.Edge.BottomEdge
        elif edges and y < corner:
            edges |= Qt.Edge.TopEdge
        return edges

    def mouseMoveEvent(self, event):
        edges = self._edges_at(event.position())
        left_or_right = bool(edges & (Qt.Edge.LeftEdge | Qt.Edge.RightEdge))
        top_or_bottom = bool(edges & (Qt.Edge.TopEdge | Qt.Edge.BottomEdge))

        if left_or_right and top_or_bottom:
            falling = bool(edges & Qt.Edge.LeftEdge) == \
                bool(edges & Qt.Edge.TopEdge)
            shape = Qt.CursorShape.SizeFDiagCursor if falling \
                else Qt.CursorShape.SizeBDiagCursor
        elif left_or_right:
            shape = Qt.CursorShape.SizeHorCursor
        elif top_or_bottom:
            shape = Qt.CursorShape.SizeVerCursor
        else:
            shape = Qt.CursorShape.ArrowCursor
        self.setCursor(shape)

    def mousePressEvent(self, event):
        edges = self._edges_at(event.position())
        if edges and event.button() == Qt.MouseButton.LeftButton:
            self.windowHandle().startSystemResize(edges)


class AeroDialog(AeroFrame, QDialog):
    """A dialog with a white content area and a strip of buttons."""

    def __init__(self, parent, title, heading, message=""):
        super().__init__(parent)
        self.setup_frame(title)
        self.setMinimumWidth(440)

        outer = QVBoxLayout(self.body)
        outer.setContentsMargins(1, 1, 1, 1)
        outer.setSpacing(0)

        self.content = QVBoxLayout()
        self.content.setContentsMargins(18, 16, 18, 18)
        self.content.setSpacing(10)
        title_label = main_instruction(heading)
        title_label.setWordWrap(True)
        self.content.addWidget(title_label)
        if message:
            text = QLabel(message)
            text.setTextFormat(Qt.TextFormat.PlainText)
            text.setWordWrap(True)
            self.content.addWidget(text)
        outer.addLayout(self.content, 1)

        strip = QFrame()
        strip.setObjectName("buttonStrip")
        self.buttons = QHBoxLayout(strip)
        self.buttons.setContentsMargins(12, 10, 12, 10)
        self.buttons.addStretch()
        outer.addWidget(strip)

    def add_button(self, text, on_click, default=False):
        button = QPushButton(text)
        button.setAutoDefault(default)
        button.setDefault(default)
        button.clicked.connect(on_click)
        self.buttons.addWidget(button)
        return button


# --- Controls --------------------------------------------------------------

class CommandLink(QPushButton):
    """A large option with a title and description."""

    def __init__(self, icon, title, description):
        super().__init__()
        self.setObjectName("commandLink")
        self.setCheckable(True)
        self.setAccessibleName(title)
        self.setAccessibleDescription(description)
        self.setFixedHeight(56)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 4, 10, 4)
        layout.setSpacing(10)

        picture = QLabel()
        picture.setPixmap(icon.pixmap(QSize(32, 32)))
        layout.addWidget(picture)

        text = QVBoxLayout()
        text.setSpacing(0)
        for content, name in ((title, "commandLinkTitle"),
                              (description, "commandLinkText")):
            label = QLabel(content)
            label.setObjectName(name)
            text.addWidget(label)
        layout.addLayout(text, 1)

        for label in self.findChildren(QLabel):
            label.setAttribute(
                Qt.WidgetAttribute.WA_TransparentForMouseEvents
            )


class AeroProgressBar(QProgressBar):
    """The green Windows 7 progress bar, with its moving highlight."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(17)
        self._shine = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(30)
        self._timer.timeout.connect(self._advance)

    def showEvent(self, event):
        super().showEvent(event)
        self._timer.start()

    def hideEvent(self, event):
        super().hideEvent(event)
        self._timer.stop()

    def _advance(self):
        self._shine = (self._shine + 0.012) % 1.4
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        shape = QPainterPath()
        shape.addRoundedRect(rect, 3, 3)
        painter.fillPath(shape, vertical_gradient(
            rect, (0, "#fdfdfd"), (0.45, "#e4e4e4"), (0.5, "#d2d2d2"),
            (1, "#e6e6e6")
        ))

        painter.save()
        painter.setClipPath(shape)
        span = self.maximum() - self.minimum()
        portion = (self.value() - self.minimum()) / span if span > 0 else 0
        filled = QRectF(rect.x(), rect.y(), rect.width() * portion,
                        rect.height())
        painter.fillRect(filled, vertical_gradient(
            filled, (0, "#b9f2c0"), (0.45, "#5fdc6f"), (0.5, "#0fc12c"),
            (1, "#34d94c")
        ))
        if filled.width() > 0:
            painter.setClipRect(filled, Qt.ClipOperation.IntersectClip)
            center = (self._shine - 0.2) * rect.width()
            shine = QLinearGradient(center - 60, 0, center + 60, 0)
            shine.setColorAt(0, QColor(255, 255, 255, 0))
            shine.setColorAt(0.5, QColor(255, 255, 255, 170))
            shine.setColorAt(1, QColor(255, 255, 255, 0))
            painter.fillRect(filled, shine)
        painter.restore()

        painter.setPen(QPen(QColor("#9a9a9a"), 1))
        painter.drawPath(shape)


def read_image(path, max_size=None):
    """Read an image file, optionally scaled down. Null QImage on failure."""
    reader = QImageReader(str(path))
    reader.setDecideFormatFromContent(True)
    size = reader.size()
    if max_size and size.isValid() and \
            max(size.width(), size.height()) > max_size:
        size.scale(max_size, max_size, Qt.AspectRatioMode.KeepAspectRatio)
        reader.setScaledSize(size)
    return reader.read()


class ImageView(QWidget):
    """Shows an image scaled to fit, or a message when there is none."""

    clicked = Signal()

    def __init__(self, placeholder=""):
        super().__init__()
        self.placeholder = placeholder
        self.path = None
        self._image = QPixmap()
        self._scaled = QPixmap()
        self.setMinimumSize(120, 120)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )

    @property
    def has_image(self):
        return not self._image.isNull()

    def set_image(self, path):
        self.path = path
        self._image = QPixmap()
        if path is not None:
            self._image = QPixmap.fromImage(read_image(path))
        self._scaled = QPixmap()
        self.setCursor(
            Qt.CursorShape.PointingHandCursor if self.has_image
            else Qt.CursorShape.ArrowCursor
        )
        self.setToolTip("Click to open full size" if self.has_image else "")
        self.update()

    def resizeEvent(self, event):
        self._scaled = QPixmap()

    def mouseReleaseEvent(self, event):
        if self.has_image and event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()

    def paintEvent(self, event):
        painter = QPainter(self)
        rect = self.rect().adjusted(0, 0, -1, -1)

        if not self.has_image:
            painter.setPen(QPen(QColor("#d3dce7"), 1))
            painter.setBrush(QColor("#f7fafd"))
            painter.drawRect(rect)
            painter.setPen(QColor("#7b8794"))
            message = self.placeholder if self.path is None \
                else "This image could not be opened"
            painter.drawText(
                rect.adjusted(12, 12, -12, -12),
                Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                message
            )
            return

        if self._scaled.isNull():
            ratio = self.devicePixelRatioF()
            room = QSize(max(rect.width() - 8, 1), max(rect.height() - 8, 1))
            self._scaled = self._image.scaled(
                room * ratio, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self._scaled.setDevicePixelRatio(ratio)

        size = self._scaled.deviceIndependentSize().toSize()
        x = (rect.width() - size.width()) // 2
        y = (rect.height() - size.height()) // 2
        # White photo border, as in the Windows 7 picture viewer.
        painter.setPen(QPen(QColor("#a9b4c2"), 1))
        painter.setBrush(QColor("white"))
        painter.drawRect(x - 4, y - 4, size.width() + 7, size.height() + 7)
        painter.drawPixmap(x, y, self._scaled)
