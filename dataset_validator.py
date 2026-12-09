"""Dataset validation component (SRS 3.2.6).

Checks that images and metadata exist, are linked to real events, and use the
common image format (RGB PNG).

    python dataset_validator.py         report problems, change nothing
    python dataset_validator.py --fix   also convert images to RGB PNG
"""

import argparse
import sys
from dataclasses import dataclass, field
from pathlib import PureWindowsPath

from PIL import Image

from config import PROJECT_ROOT, ConfigError, load_config
from data_access import EventRepository
from dataset_store import DatasetError, DatasetStore
from logging_setup import configure_logging, get_logger

logger = get_logger("dataset_validator")

GROUPS = ("A", "B", "C")
REQUIRED_FIELDS = (
    "image_id", "event_id", "group", "filename", "prompt", "created_at"
)
GROUP_C_FIELDS = ("feedback", "initial_filename", "initial_prompt")

# Files the operating system adds to folders by itself.
IGNORED_FILES = ("desktop.ini", "thumbs.db")


@dataclass
class ValidationIssue:
    kind: str
    message: str

    def __str__(self):
        return f"[{self.kind}] {self.message}"


@dataclass
class ValidationReport:
    records_checked: int = 0
    images_checked: int = 0
    issues: list = field(default_factory=list)
    normalized: list = field(default_factory=list)

    @property
    def is_valid(self):
        return not self.issues

    def add(self, kind, message):
        self.issues.append(ValidationIssue(kind, message))


class DatasetValidator:

    def __init__(self, store, event_repository):
        self.store = store
        self.event_repository = event_repository

    def validate(self, fix=False):
        """Return a ValidationReport. With fix=True, also normalize images."""
        report = ValidationReport()
        event_ids = self._load_event_ids(report)

        # The dataset isn't in Git, so a fresh clone has neither metadata nor
        # images. That is an empty dataset, not a problem.
        if not self.store.metadata_path.exists() and self._image_files():
            report.add(
                "missing-metadata",
                f"Metadata file not found: {self.store.metadata_path}"
            )

        try:
            records = self.store.get_records()
        except DatasetError as error:
            # Without metadata no image can be matched to a record.
            report.add("invalid-metadata", str(error))
            return report

        owners = {}  # filename -> label of the record that uses it
        image_ids = set()

        for number, record in enumerate(records, start=1):
            report.records_checked += 1

            if not isinstance(record, dict):
                report.add(
                    "invalid-record", f"Record {number} is not an object"
                )
                continue

            label = f"Record {number} ({record.get('image_id') or 'no ID'})"
            self._check_fields(record, label, report)
            self._check_event(record, label, event_ids, report)

            image_id = str(record.get("image_id") or "")
            if image_id and image_id in image_ids:
                report.add("duplicate", f"{label}: image_id is already used")
            image_ids.add(image_id)

            for key in ("filename", "initial_filename"):
                if record.get(key):
                    self._check_image(
                        record[key], key, label, owners, report, fix
                    )

        self._check_unlinked_files(owners, report)
        return report

    # --- Individual checks -------------------------------------------------

    def _load_event_ids(self, report):
        """Return the known event IDs, or None if events can't be read."""
        try:
            return [
                event["event_id"]
                for event in self.event_repository.get_all_events()
            ]
        except (OSError, ValueError, KeyError, TypeError) as error:
            report.add("invalid-events", f"Could not read events: {error}")
            return None

    def _check_fields(self, record, label, report):
        required = REQUIRED_FIELDS
        if record.get("group") == "C":
            required += GROUP_C_FIELDS

        for name in required:
            if record.get(name) in (None, ""):
                report.add("missing-field", f"{label}: '{name}' is missing")

        group = record.get("group")
        if group and group not in GROUPS:
            report.add("invalid-group", f"{label}: unknown group '{group}'")

    def _check_event(self, record, label, event_ids, report):
        event_id = record.get("event_id")
        if event_id in (None, ""):
            return  # already reported as a missing field

        if event_ids is not None and event_id not in event_ids:
            report.add(
                "unknown-event", f"{label}: event {event_id} does not exist"
            )

        snapshot = record.get("event")
        if not isinstance(snapshot, dict):
            report.add("missing-field", f"{label}: 'event' is missing")
        elif snapshot.get("event_id") != event_id:
            report.add(
                "wrong-event",
                f"{label}: linked to event {event_id}, but its stored event "
                f"is {snapshot.get('event_id')}"
            )

    def _check_image(self, filename, key, label, owners, report, fix):
        # Never follow a path out of the images folder, as --fix writes files.
        if not isinstance(filename, str) or filename in (".", "..") or \
                PureWindowsPath(filename).name != filename:
            report.add(
                "invalid-filename",
                f"{label}: '{key}' is not a plain file name: {filename!r}"
            )
            return

        if filename in owners:
            report.add(
                "duplicate",
                f"{label}: {filename} is already used by {owners[filename]}"
            )
            return
        owners[filename] = label

        path = self.store.get_image_path(filename)
        if not path.is_file():
            report.add("missing-image", f"{label}: {filename} not found")
            return

        report.images_checked += 1

        try:
            with Image.open(path) as image:
                image.load()  # decode fully, so truncated files are caught
                found = f"{image.mode} {image.format}"
        except Exception as error:  # Pillow raises many types for bad images
            report.add(
                "unreadable-image",
                f"{label}: {filename} could not be opened: {error}"
            )
            return

        if path.suffix.lower() != ".png":
            report.add(
                "wrong-format", f"{label}: {filename} is not a .png file"
            )
        elif found != "RGB PNG":
            self._handle_wrong_format(filename, found, label, report, fix)

    def _handle_wrong_format(self, filename, found, label, report, fix):
        if not fix:
            report.add(
                "wrong-format",
                f"{label}: {filename} is {found}, expected RGB PNG "
                "(use --fix to convert)"
            )
            return

        try:
            self.store.normalize_stored_image(filename)
            report.normalized.append(filename)
        except DatasetError as error:
            report.add("wrong-format", f"{label}: {error}")

    def _image_files(self):
        """Names of files in the images folder, skipping system files."""
        if not self.store.images_dir.is_dir():
            return []

        return sorted(
            path.name for path in self.store.images_dir.iterdir()
            if path.is_file()
            and not path.name.startswith(".")
            and path.name.lower() not in IGNORED_FILES
        )

    def _check_unlinked_files(self, owners, report):
        for name in self._image_files():
            if name not in owners:
                report.add(
                    "unlinked-image", f"{name} has no metadata record"
                )


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Check the generated image dataset for problems."
    )
    parser.add_argument(
        "--fix", action="store_true",
        help="convert images that are not RGB PNG"
    )
    args = parser.parse_args(argv)

    try:
        config = load_config()
    except ConfigError as error:
        print(f"Configuration error: {error}")
        return 1

    log_file = PROJECT_ROOT / config.get("logging", {}).get(
        "log_file", "logs/errors.log"
    )
    configure_logging(log_file)

    print("Validating dataset...")
    validator = DatasetValidator(
        DatasetStore.from_config(config),
        EventRepository(PROJECT_ROOT / "data/events.json"),
    )
    report = validator.validate(fix=args.fix)

    print(
        f"Checked {report.records_checked} records "
        f"and {report.images_checked} images."
    )

    for filename in report.normalized:
        print(f"Converted to RGB PNG: {filename}")

    if report.is_valid:
        print("No problems found.")
        return 0

    print(f"\n{len(report.issues)} problem(s) found:")
    for issue in report.issues:
        print(f"  {issue}")
        logger.error("%s", issue)
    return 1


if __name__ == "__main__":
    sys.exit(main())
