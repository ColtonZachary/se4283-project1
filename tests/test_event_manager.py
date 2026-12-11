
import json
import pytest
from data_access import EventRepository
from event_manager import EventManager


def make_event(**overrides):
    event = {
        "event_id": 1,
        "name": "Tornado",
        "description": "A tornado event",
        "location": "Oklahoma",
        "date": "2026-05-14",
        "time": "Afternoon",
        "context": {"weather": "Stormy"}
    }
    event.update(overrides)
    return event


def create_test_manager(tmp_path):
    events = [make_event()]

    file_path = tmp_path / "events.json"
    file_path.write_text(json.dumps(events))

    repository = EventRepository(file_path)
    return EventManager(repository)


def test_get_events(tmp_path):
    manager = create_test_manager(tmp_path)

    events = manager.get_events()

    assert len(events) == 1
    assert events[0]["name"] == "Tornado"


def test_get_event_by_id(tmp_path):
    manager = create_test_manager(tmp_path)

    event = manager.get_event(1)

    assert event["name"] == "Tornado"


def test_get_nonexistent_event(tmp_path):
    manager = create_test_manager(tmp_path)

    with pytest.raises(ValueError):
        manager.get_event(99)


def test_validate_valid_event(tmp_path):
    manager = create_test_manager(tmp_path)

    event = manager.get_event(1)

    assert manager.validate_event(event) is True
    assert manager.get_validation_errors(event) == []


def test_validate_event_missing_description(tmp_path):
    manager = create_test_manager(tmp_path)

    invalid_event = make_event()
    del invalid_event["description"]

    assert manager.validate_event(invalid_event) is False
    assert "Missing required field: description" in \
        manager.get_validation_errors(invalid_event)


def test_validate_event_with_zero_id(tmp_path):
    manager = create_test_manager(tmp_path)

    event = make_event(event_id=0)

    assert manager.validate_event(event) is True
    assert manager.get_validation_errors(event) == []


def test_validate_event_missing_id(tmp_path):
    manager = create_test_manager(tmp_path)

    for missing in (None, ""):
        invalid_event = make_event(event_id=missing)

        assert manager.validate_event(invalid_event) is False
        assert "Missing required field: event_id" in \
            manager.get_validation_errors(invalid_event)


def test_validate_event_missing_date(tmp_path):
    manager = create_test_manager(tmp_path)

    invalid_event = make_event()
    del invalid_event["date"]

    assert manager.validate_event(invalid_event) is False


def test_validate_event_bad_date_format(tmp_path):
    manager = create_test_manager(tmp_path)

    invalid_event = make_event(date="05/14/2026")

    errors = manager.get_validation_errors(invalid_event)

    assert len(errors) == 1
    assert "YYYY-MM-DD" in errors[0]


def test_event_without_context_is_still_valid(tmp_path):
    manager = create_test_manager(tmp_path)

    event = make_event()
    del event["context"]

    # Context is optional for the event itself (Group A doesn't need it).
    assert manager.validate_event(event) is True
    assert manager.has_context(event) is False


def test_has_context(tmp_path):
    manager = create_test_manager(tmp_path)

    assert manager.has_context(make_event()) is True
    assert manager.has_context(make_event(context={})) is False
