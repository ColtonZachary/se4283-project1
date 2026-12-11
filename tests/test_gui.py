
import io
import json
import os
import threading
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PIL import Image
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

import dataset_store
from ai_client import AIClient, AIServiceError
from config import ConfigError
from dataset_store import DatasetError, DatasetStore
from frontend.aero import apply_theme, details_html
from frontend.app import MainWindow
from frontend.controller import (
    GENERATION_STEPS, AppController, EventLoadError, describe_error,
)


def make_event(event_id=1, name="Tornado", **overrides):
    event = {
        "event_id": event_id,
        "name": name,
        "description": f"A {name.lower()} near a town.",
        "location": "Oklahoma",
        "date": "2026-05-14",
        "time": "Afternoon",
        "context": {"weather": "Stormy"},
    }
    event.update(overrides)
    return event


def png():
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), "red").save(buffer, "PNG")
    return buffer.getvalue()


class FakeAIClient(AIClient):

    def __init__(self):
        self.error = None
        self.gate = None  # an Event that holds up image generation
        self.calls = 0

    def generate_image(self, prompt):
        self.calls += 1
        if self.gate:
            self.gate.wait(10)
        if self.error:
            raise self.error
        return png()

    def generate_text(self, prompt):
        self.calls += 1
        return "a written prompt"

    def analyze_image(self, image_bytes, instructions):
        self.calls += 1
        return "Too bright."


def no_report(message, done, total):
    pass


@pytest.fixture
def ai():
    return FakeAIClient()


@pytest.fixture
def events_file(tmp_path):
    no_context = make_event(2, "Flood")
    del no_context["context"]
    path = tmp_path / "events.json"
    path.write_text(json.dumps([
        make_event(), no_context, make_event(3, "Wildfire", date="soon")
    ]))
    return path


@pytest.fixture
def controller(tmp_path, ai, events_file):
    store = DatasetStore(tmp_path / "images", tmp_path / "metadata.json")
    return AppController(
        {}, events_file=events_file, store=store, ai_factory=lambda _: ai
    )


# --- Controller ------------------------------------------------------------

def test_load_events_reports_problems(controller):
    tornado, flood, wildfire = controller.load_events()

    assert tornado.errors == [] and tornado.has_context
    assert flood.errors == [] and not flood.has_context
    assert "YYYY-MM-DD" in wildfire.errors[0]


def test_duplicate_ids_and_non_events_are_flagged(controller, tmp_path):
    path = tmp_path / "other.json"
    path.write_text(json.dumps([make_event(), make_event(), "oops"]))

    rows = controller.load_events(path)

    assert [bool(row.errors) for row in rows] == [False, True, True]


@pytest.mark.parametrize("content", ["[ broken", '{"a": 1}', None])
def test_duplicate_zero_ids_are_flagged(controller, tmp_path):
    path = tmp_path / "zero.json"
    path.write_text(json.dumps([make_event(0), make_event(0)]))

    rows = controller.load_events(path)

    assert [bool(row.errors) for row in rows] == [False, True]
    assert "Another event already uses ID 0" in rows[1].errors


def test_bad_events_file_keeps_previous_one(controller, tmp_path, content,
                                            events_file):
    path = tmp_path / "bad.json"
    if content is not None:
        path.write_text(content)

    with pytest.raises(EventLoadError):
        controller.load_events(path)

    assert controller.events_file == events_file


def test_generation_problem(controller):
    tornado, flood, wildfire = controller.load_events()

    assert controller.generation_problem(tornado, "C") is None
    assert controller.generation_problem(flood, "A") is None
    assert "contextual" in controller.generation_problem(flood, "B")
    assert "YYYY-MM-DD" in controller.generation_problem(wildfire, "A")
    assert controller.generation_problem(None, "A")


@pytest.mark.parametrize("group", "ABC")
def test_generate_reports_every_step(controller, ai, group):
    messages = []

    record = controller.generate(
        make_event(), group, lambda *args: messages.append(args)
    )

    steps = GENERATION_STEPS[group]
    assert ai.calls == len(steps)
    assert [m for m, _, _ in messages[1:-1]] == [f"{s}..." for s in steps]
    assert [done for _, done, _ in messages[1:]] == \
        list(range(len(steps) + 1))
    assert controller.store.get_records() == [record]


def test_unreadable_dataset_stops_before_ai_calls(controller, ai):
    controller.store.metadata_path.write_text("[ broken")

    with pytest.raises(DatasetError):
        controller.generate(make_event(), "A", no_report)

    assert ai.calls == 0


def test_validation_knows_both_events_files(controller, tmp_path):
    other = tmp_path / "other.json"
    other.write_text(json.dumps([make_event(50)]))
    controller.generate(make_event(1), "A", no_report)
    controller.load_events(other)
    controller.generate(make_event(50), "A", no_report)

    assert controller.validate().is_valid


def test_describe_error():
    assert "internet connection" in describe_error(AIServiceError("timeout"))
    assert describe_error(ConfigError("no token")) == "no token"
    assert "errors.log" in describe_error(KeyError("x"))


def test_details_are_escaped():
    text = details_html([("Prompt", "<b>hi</b>"), ("Empty", None)])

    assert "&lt;b&gt;hi" in text
    assert "Empty" not in text


# --- Saving while a file is briefly locked ---------------------------------

def test_save_retries_when_file_is_locked(controller, monkeypatch):
    real_replace = os.replace
    failures = [1, 1]

    def replace(source, target):
        if failures:
            failures.pop()
            raise PermissionError("file is locked")
        real_replace(source, target)

    monkeypatch.setattr(dataset_store.os, "replace", replace)
    controller.generate(make_event(), "A", no_report)

    assert len(controller.store.get_records()) == 1


# --- Window ----------------------------------------------------------------

@pytest.fixture(scope="session")
def app():
    app = QApplication.instance() or QApplication([])
    apply_theme(app)
    return app


@pytest.fixture
def window(app, controller):
    window = MainWindow(controller)
    window.show()
    yield window
    wait_until(lambda: not window.generation.is_running)
    window.close()
    window.deleteLater()


def wait_until(condition, seconds=10):
    end = time.monotonic() + seconds
    while not condition():
        assert time.monotonic() < end, "timed out"
        QTest.qWait(10)


def generate(window, event=0, group="A"):
    window.events.list.setCurrentRow(event)
    window.panel.cards[group].click()
    window.panel.button.click()
    wait_until(lambda: not window.generation.is_running)


def test_window_lists_events(window):
    assert window.events.list.count() == 3
    assert window.events.selected.name == "Tornado"
    assert "Stormy" in window.events.details.toPlainText()
    assert "1 can't be used" in window.status.text()


def test_button_only_enabled_for_usable_events(window):
    panel = window.panel
    assert panel.button.isEnabled()

    window.events.list.setCurrentRow(1)  # no context
    assert panel.button.isEnabled()
    panel.cards["B"].click()
    assert not panel.button.isEnabled()
    assert "contextual" in panel.message.text()

    window.events.list.setCurrentRow(2)  # invalid date
    panel.cards["A"].click()
    assert not panel.button.isEnabled()
    assert window.events.problem.isVisible()


def test_generate_shows_and_saves_image(window):
    generate(window)

    assert window.panel.final_view.has_image
    assert not window.panel.initial_column.isVisible()
    assert window.count.text() == "1 image in the dataset"
    assert len(window.viewer.model.records) == 1
    assert all(c.isEnabled() for c in window.panel.cards.values())


def test_group_c_shows_both_images_and_feedback(window):
    generate(window, group="C")

    assert window.panel.final_view.has_image
    assert window.panel.initial_view.has_image
    assert "Too bright." in window.panel.details.toPlainText()


def test_window_stays_usable_while_generating(window, ai):
    ai.gate = threading.Event()
    window.panel.button.click()
    wait_until(lambda: ai.calls == 1)

    assert not window.panel.button.isEnabled()
    assert not window.validate_button.isEnabled()
    assert window.panel.progress.isVisible()
    window.nav.setCurrentRow(1)
    window.events.list.setCurrentRow(1)
    assert not window.panel.button.isEnabled()

    ai.gate.set()
    wait_until(lambda: not window.generation.is_running)
    assert window.panel.button.isEnabled()
    assert window.validate_button.isEnabled()


def test_generation_error_is_shown_and_can_be_retried(window, ai):
    ai.error = AIServiceError("service timed out")
    generate(window)

    assert "service timed out" in window.panel.message.text()
    assert "internet connection" in window.panel.message.text()
    assert window.controller.store.get_records() == []

    ai.error = None
    generate(window)
    assert len(window.controller.store.get_records()) == 1


def test_unexpected_error_does_not_crash(window, ai):
    ai.error = RuntimeError("boom")
    generate(window)

    assert "boom" in window.panel.message.text()


def test_filters(window):
    generate(window, 0, "A")
    generate(window, 0, "B")
    generate(window, 1, "A")
    viewer = window.viewer
    assert len(viewer.model.records) == 3

    viewer.event_filter.setCurrentIndex(viewer.event_filter.findData(2))
    assert [r["event_id"] for r in viewer.model.records] == [2]

    viewer.group_filter.setCurrentIndex(viewer.group_filter.findData("B"))
    assert viewer.model.records == []
    assert "No images match" in viewer.message.text()

    viewer.clear_button.click()
    assert len(viewer.model.records) == 3

    viewer.search.setText("flood")
    assert [r["event_id"] for r in viewer.model.records] == [2]


def test_selecting_image_shows_metadata_and_versions(window):
    generate(window, group="C")
    window.nav.setCurrentRow(1)
    viewer = window.viewer
    viewer.view.setCurrentIndex(viewer.model.index(0))
    record = viewer.model.records[0]

    assert viewer.image.path.name == record["filename"]
    assert "Too bright." in viewer.details.toPlainText()
    assert viewer.versions.isVisible()

    viewer.initial_button.click()
    assert viewer.image.path.name == record["initial_filename"]


def test_thumbnails_load_in_background(window):
    generate(window)
    model = window.viewer.model

    assert model.thumbnail(0) is None
    wait_until(lambda: model.thumbnail(0) is not None)
    assert not model.thumbnail(0).isNull()


def test_missing_image_and_odd_records_do_not_crash(window, controller):
    controller.store.metadata_path.write_text(json.dumps(
        ["oops", {"filename": "gone.png", "event_id": 1, "event": "bad"}, {}]
    ))
    window.nav.setCurrentRow(1)
    window.viewer.refresh()
    model = window.viewer.model
    assert len(model.records) == 2

    for row in range(2):
        window.viewer.view.setCurrentIndex(model.index(row))
        wait_until(lambda: model.thumbnail(row) is not None)
    window.grab()


def test_unreadable_dataset_is_reported(window, controller):
    controller.store.metadata_path.write_text("[ broken")
    window.viewer.refresh()

    assert "could not be read" in window.viewer.message.text()


def test_validation_reports_and_converts(window, controller):
    generate(window)
    record = controller.store.get_records()[0]
    path = controller.store.get_image_path(record["filename"])
    Image.new("L", (8, 8)).save(path)
    controller.load_events = lambda path=None: []

    window.validate_button.click()
    wait_until(lambda: not window.validation.is_running)
    assert "found 1 problem" in window.status.text()

    window.report_dialog.accept()
    window.validate(fix=True)
    wait_until(lambda: not window.validation.is_running)
    assert "no problems" in window.status.text()
    with Image.open(path) as image:
        assert image.mode == "RGB"
    window.report_dialog.accept()


def test_closing_while_generating_asks_first(window, ai, monkeypatch):
    ai.gate = threading.Event()
    window.panel.button.click()
    wait_until(lambda: ai.calls == 1)

    monkeypatch.setattr(window, "_confirm_close", lambda: False)
    window.close()
    assert window.isVisible()

    ai.gate.set()
