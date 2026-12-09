
import io
import json
import os
from pathlib import Path

import pytest
from PIL import Image

import dataset_store
from dataset_store import DatasetError, DatasetStore, normalize_image
from image_generator import GenerationResult


def image_bytes(color="red", image_format="PNG", mode="RGB"):
    buffer = io.BytesIO()
    Image.new(mode, (8, 8), color).save(buffer, format=image_format)
    return buffer.getvalue()


def make_event(event_id=1, **overrides):
    event = {
        "event_id": event_id,
        "name": "Tornado",
        "description": "A tornado approaching a rural town.",
        "location": "Oklahoma",
        "date": "2026-05-14",
        "time": "Afternoon",
    }
    event.update(overrides)
    return event


def make_result(event_id=1, group="A", **overrides):
    values = {
        "event_id": event_id,
        "group": group,
        "prompt": "a funnel cloud",
        "image": image_bytes(),
        "created_at": "2026-12-08T15:50:49",
    }
    values.update(overrides)
    return GenerationResult(**values)


def make_group_c_result():
    return make_result(
        group="C",
        image=image_bytes("blue"),
        feedback="Sky should be darker.",
        initial_prompt="first prompt",
        initial_image=image_bytes("red"),
    )


@pytest.fixture
def store(tmp_path):
    return DatasetStore(tmp_path / "images", tmp_path / "metadata.json")


def stored_files(store):
    if not store.images_dir.exists():
        return []
    return sorted(path.name for path in store.images_dir.iterdir())


def fail_replace_for(monkeypatch, name_part):
    """Make the final write step fail for files whose name matches."""
    real_replace = os.replace

    def replace(source, target):
        if name_part in Path(target).name:
            raise PermissionError("file is locked")
        real_replace(source, target)

    monkeypatch.setattr(dataset_store.os, "replace", replace)


# --- Normalization ---------------------------------------------------------

@pytest.mark.parametrize("image_format, mode, color", [
    ("PNG", "RGBA", (255, 0, 0, 128)),
    ("JPEG", "RGB", "red"),
    ("PNG", "L", 100),
])
def test_normalize_image_produces_rgb_png(image_format, mode, color):
    data = normalize_image(image_bytes(color, image_format, mode))

    with Image.open(io.BytesIO(data)) as image:
        assert image.format == "PNG"
        assert image.mode == "RGB"
        assert image.size == (8, 8)


def test_normalize_rejects_invalid_image():
    with pytest.raises(DatasetError):
        normalize_image(b"not an image")


# --- Saving ----------------------------------------------------------------

def test_save_writes_image_and_record(store):
    record = store.save(make_result(), make_event())

    assert record["filename"] == "1_A_20261208T155049.png"
    assert stored_files(store) == [record["filename"]]
    assert store.get_records() == [record]
    assert record["event_id"] == 1
    assert record["group"] == "A"
    assert record["prompt"] == "a funnel cloud"
    assert record["created_at"] == "2026-12-08T15:50:49"
    assert record["event"] == make_event()
    assert record["initial_filename"] is None


def test_save_group_c_keeps_both_images_and_feedback(store):
    record = store.save(make_group_c_result(), make_event())

    assert stored_files(store) == [
        "1_C_20261208T155049.png",
        "1_C_20261208T155049_initial.png",
    ]
    assert record["feedback"] == "Sky should be darker."
    assert record["initial_prompt"] == "first prompt"

    with Image.open(store.get_image_path(record["filename"])) as image:
        assert image.getpixel((0, 0)) == (0, 0, 255)
    with Image.open(store.get_image_path(record["initial_filename"])) as image:
        assert image.getpixel((0, 0)) == (255, 0, 0)


def test_same_second_saves_do_not_overwrite(store):
    first = store.save(make_result(), make_event())
    second = store.save(make_result(), make_event())

    assert first["filename"] != second["filename"]
    assert len(stored_files(store)) == 2
    assert len(store.get_records()) == 2


def test_non_ascii_text_round_trips(store):
    store.save(make_result(prompt="Tormenta en España"), make_event())

    assert store.get_records()[0]["prompt"] == "Tormenta en España"


# --- Failed saves leave existing data alone --------------------------------

@pytest.mark.parametrize("failing_file", ["metadata.json", "_initial.png"])
def test_failed_write_leaves_dataset_unchanged(store, monkeypatch,
                                               failing_file):
    existing = store.save(make_result(), make_event())
    fail_replace_for(monkeypatch, failing_file)

    with pytest.raises(DatasetError):
        store.save(make_group_c_result(), make_event())

    assert stored_files(store) == [existing["filename"]]
    assert store.get_records() == [existing]
    assert not list(store.metadata_path.parent.glob("*.tmp"))


def test_invalid_image_saves_nothing(store):
    with pytest.raises(DatasetError):
        store.save(make_result(image=b"not an image"), make_event())

    assert stored_files(store) == []
    assert store.get_records() == []


def test_event_mismatch_is_rejected(store):
    with pytest.raises(DatasetError):
        store.save(make_result(event_id=1), make_event(event_id=2))

    assert stored_files(store) == []


def test_corrupt_metadata_is_not_overwritten(store):
    store.metadata_path.write_text("[ broken")

    with pytest.raises(DatasetError):
        store.save(make_result(), make_event())

    assert store.metadata_path.read_text() == "[ broken"
    assert stored_files(store) == []


def test_metadata_that_is_not_a_list_is_rejected(store):
    store.metadata_path.write_text(json.dumps({"a": 1}))

    with pytest.raises(DatasetError):
        store.get_records()


# --- Browsing --------------------------------------------------------------

def test_no_metadata_file_means_empty_dataset(store):
    assert store.get_records() == []


@pytest.mark.parametrize("filters, expected", [
    ({}, 3),
    ({"event_id": 1}, 2),
    ({"group": "B"}, 1),
    ({"event_id": 1, "group": "A"}, 1),
    ({"event_id": 99}, 0),
    ({"text": "OKLAHOMA"}, 2),
    ({"text": "river"}, 1),
])
def test_filter_records(store, filters, expected):
    flood = make_event(2, name="Flood", location="Texas")
    store.save(make_result(1, "A"), make_event(1))
    store.save(make_result(1, "B"), make_event(1))
    store.save(make_result(2, "A", prompt="a river overflowing"), flood)

    assert len(store.filter_records(**filters)) == expected


def test_from_config_uses_project_relative_paths():
    store = DatasetStore.from_config(
        {"dataset": {"images_dir": "x/imgs", "metadata_file": "x/meta.json"}}
    )

    assert store.images_dir == dataset_store.PROJECT_ROOT / "x/imgs"
    assert store.metadata_path == dataset_store.PROJECT_ROOT / "x/meta.json"
