
import json
from types import SimpleNamespace

import pytest
from PIL import Image

import dataset_store
import dataset_validator
from dataset_store import DatasetStore
from dataset_validator import DatasetValidator
from data_access import EventRepository


def make_record(store, image_id="1_A_x", group="A", event_id=1, **overrides):
    """Return a valid record, creating its image files."""
    store.images_dir.mkdir(exist_ok=True)
    record = {
        "image_id": image_id,
        "event_id": event_id,
        "group": group,
        "filename": f"{image_id}.png",
        "prompt": "a funnel cloud",
        "created_at": "2026-12-08T15:50:49",
        "feedback": None,
        "initial_filename": None,
        "initial_prompt": None,
        "event": {"event_id": event_id, "name": "Tornado"},
    }
    if group == "C":
        record.update(
            feedback="Too bright.",
            initial_filename=f"{image_id}_initial.png",
            initial_prompt="first prompt",
        )
    for key in ("filename", "initial_filename"):
        if record[key]:
            Image.new("RGB", (8, 8), "red").save(
                store.get_image_path(record[key])
            )
    record.update(overrides)
    return record


def write_records(store, *records):
    store.metadata_path.write_text(json.dumps(records))


@pytest.fixture
def setup(tmp_path):
    events = tmp_path / "events.json"
    events.write_text(json.dumps([{"event_id": 1}, {"event_id": 2}]))
    store = DatasetStore(tmp_path / "images", tmp_path / "metadata.json")
    write_records(store)
    return SimpleNamespace(
        store=store,
        events=events,
        validator=DatasetValidator(store, EventRepository(events)),
    )


def kinds(report):
    return [issue.kind for issue in report.issues]


# --- Valid datasets --------------------------------------------------------

def test_empty_dataset_is_valid(setup):
    assert setup.validator.validate().is_valid


def test_complete_dataset_is_valid(setup):
    write_records(
        setup.store,
        make_record(setup.store, "1_A_x", "A"),
        make_record(setup.store, "2_B_x", "B", event_id=2),
        make_record(setup.store, "1_C_x", "C"),
    )

    report = setup.validator.validate()

    assert kinds(report) == []
    assert report.records_checked == 3
    assert report.images_checked == 4


# --- Records and events ----------------------------------------------------

@pytest.mark.parametrize("overrides, expected", [
    ({"prompt": ""}, "missing-field"),
    ({"created_at": None}, "missing-field"),
    ({"event": None}, "missing-field"),
    ({"group": "D"}, "invalid-group"),
    ({"event": {"event_id": 2}}, "wrong-event"),
    ({"event_id": 99, "event": {"event_id": 99}}, "unknown-event"),
])
def test_bad_record(setup, overrides, expected):
    write_records(setup.store, make_record(setup.store, **overrides))

    assert kinds(setup.validator.validate()) == [expected]


@pytest.mark.parametrize("name", ["feedback", "initial_prompt"])
def test_group_c_needs_feedback_details(setup, name):
    write_records(
        setup.store, make_record(setup.store, group="C", **{name: None})
    )

    assert kinds(setup.validator.validate()) == ["missing-field"]


def test_record_that_is_not_an_object(setup):
    write_records(setup.store, "oops")

    assert kinds(setup.validator.validate()) == ["invalid-record"]


def test_duplicate_id_and_image(setup):
    record = make_record(setup.store)
    write_records(setup.store, record, record)

    assert kinds(setup.validator.validate()) == ["duplicate", "duplicate"]


# --- Files -----------------------------------------------------------------

@pytest.mark.parametrize("key", ["filename", "initial_filename"])
def test_missing_image(setup, key):
    record = make_record(setup.store, group="C")
    write_records(setup.store, record)
    setup.store.get_image_path(record[key]).unlink()

    assert kinds(setup.validator.validate()) == ["missing-image"]


def test_unlinked_image(setup):
    make_record(setup.store)

    assert kinds(setup.validator.validate()) == ["unlinked-image"]


def test_system_files_are_ignored(setup):
    setup.store.images_dir.mkdir()
    for name in ("desktop.ini", "Thumbs.db", ".gitkeep"):
        setup.store.get_image_path(name).write_text("")

    assert setup.validator.validate().is_valid


def test_truncated_image(setup):
    record = make_record(setup.store)
    write_records(setup.store, record)
    path = setup.store.get_image_path(record["filename"])
    path.write_bytes(path.read_bytes()[:45])

    assert kinds(setup.validator.validate()) == ["unreadable-image"]


@pytest.mark.parametrize("filename", [
    "../outside.png", "..\\outside.png", "C:outside.png", "..", 5
])
def test_file_outside_images_folder_is_never_touched(setup, filename):
    outside = setup.store.images_dir.parent / "outside.png"
    Image.new("L", (8, 8)).save(outside)
    before = outside.read_bytes()
    record = make_record(setup.store, "ok", filename=filename)
    setup.store.get_image_path("ok.png").unlink()
    write_records(setup.store, record)

    report = setup.validator.validate(fix=True)

    assert kinds(report) == ["invalid-filename"]
    assert outside.read_bytes() == before


# --- Unreadable metadata and events ----------------------------------------

def test_fresh_clone_without_dataset_is_valid(setup):
    setup.store.metadata_path.unlink()

    assert setup.validator.validate().is_valid


def test_missing_metadata_file(setup):
    make_record(setup.store)
    setup.store.metadata_path.unlink()

    assert kinds(setup.validator.validate()) == [
        "missing-metadata", "unlinked-image"
    ]


def test_corrupt_metadata_file(setup):
    setup.store.metadata_path.write_text("[ broken")

    assert kinds(setup.validator.validate()) == ["invalid-metadata"]


def test_unreadable_events_still_checks_images(setup):
    setup.events.write_text("[ broken")
    write_records(setup.store, make_record(setup.store))

    report = setup.validator.validate()

    assert kinds(report) == ["invalid-events"]
    assert report.images_checked == 1


# --- Normalization ---------------------------------------------------------

@pytest.fixture(params=[("JPEG", "RGB"), ("PNG", "RGBA"), ("PNG", "L")])
def odd_image(request, setup):
    """A dataset whose only image is not RGB PNG."""
    image_format, mode = request.param
    record = make_record(setup.store)
    write_records(setup.store, record)
    path = setup.store.get_image_path(record["filename"])
    Image.new(mode, (8, 8)).save(path, format=image_format)
    return path


def test_wrong_format_is_reported_but_not_changed(setup, odd_image):
    before = odd_image.read_bytes()

    report = setup.validator.validate()

    assert kinds(report) == ["wrong-format"]
    assert odd_image.read_bytes() == before


def test_fix_converts_wrong_format(setup, odd_image):
    report = setup.validator.validate(fix=True)

    assert report.is_valid
    assert report.normalized == [odd_image.name]
    with Image.open(odd_image) as image:
        assert (image.format, image.mode) == ("PNG", "RGB")
    assert setup.validator.validate().is_valid


def test_failed_fix_is_reported(setup, odd_image, monkeypatch):
    before = odd_image.read_bytes()

    def locked(source, target):
        raise PermissionError("file is locked")

    monkeypatch.setattr(dataset_store.os, "replace", locked)

    report = setup.validator.validate(fix=True)

    assert "wrong-format" in kinds(report)
    assert report.normalized == []
    assert odd_image.read_bytes() == before


# --- Command line ----------------------------------------------------------

def test_command_line(setup, monkeypatch, capsys):
    root = setup.store.images_dir.parent
    (root / "data").mkdir()
    (root / "data" / "events.json").write_text('[{"event_id": 1}]')
    monkeypatch.setattr(dataset_validator, "PROJECT_ROOT", root)
    monkeypatch.setattr(dataset_validator, "configure_logging", lambda f: None)
    monkeypatch.setattr(
        dataset_validator.DatasetStore, "from_config",
        classmethod(lambda cls, config: setup.store)
    )

    assert dataset_validator.main([]) == 0
    assert "No problems found." in capsys.readouterr().out

    make_record(setup.store)  # an image with no record
    assert dataset_validator.main([]) == 1
    assert "1_A_x.png has no metadata record" in capsys.readouterr().out
