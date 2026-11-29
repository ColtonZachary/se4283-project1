
import json
import pytest
from data_access import EventRepository
from event_manager import EventManager


def create_test_manager(tmp_path):
    events = [
        {
            "event_id": 1,
            "name": "Tornado",
            "description": "A tornado event",
            "location": "Oklahoma",
            "weather": "Stormy",
            "time": "Afternoon"
        }
    ]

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


def test_validate_event_missing_description(tmp_path):
    manager = create_test_manager(tmp_path)

    invalid_event = {
        "event_id": 2,
        "name": "Flood",
        "location": "Texas",
        "weather": "Rainy",
        "time": "Morning"
    }

    assert manager.validate_event(invalid_event) is False
