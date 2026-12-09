"""Dataset storage component (SRS 3.2.5).

Images are stored as RGB PNG files in one folder, with one metadata record per
generation in a JSON file. Metadata is written only after the images are safely
on disk, and both are written to a temporary file first, so a failed save never
damages what is already stored (SRS 3.4.1).
"""

import io
import json
import os
import re
import time
from pathlib import Path

from PIL import Image

from config import PROJECT_ROOT
from logging_setup import get_logger

logger = get_logger("dataset_store")

DEFAULT_IMAGES_DIR = "data/images"
DEFAULT_METADATA_FILE = "data/metadata.json"


class DatasetError(Exception):
    """The dataset could not be read or written."""


def normalize_image(image_bytes):
    """Convert image bytes in any supported format to RGB PNG bytes."""
    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            buffer = io.BytesIO()
            image.convert("RGB").save(buffer, format="PNG")
            return buffer.getvalue()
    except Exception as error:  # Pillow raises many types for bad images
        raise DatasetError(
            f"Generated data is not a valid image: {error}"
        ) from error


def _write_atomic(path, data):
    """Write to a temporary file, then swap it into place."""
    temp_path = path.with_name(path.name + ".tmp")
    try:
        temp_path.write_bytes(data)
        _replace(temp_path, path)
    except OSError:
        _delete_quietly(temp_path)
        raise


def _replace(source, target, attempts=5, delay_seconds=0.1):
    """os.replace, retried because Windows refuses while a file is open.

    OneDrive or the GUI may hold a file open for a moment.
    """
    for attempt in range(1, attempts + 1):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            if attempt == attempts:
                raise
            time.sleep(delay_seconds)


def _delete_quietly(path):
    try:
        path.unlink(missing_ok=True)
    except OSError as error:
        logger.warning("Could not delete %s: %s", path, error)


class DatasetStore:

    def __init__(self, images_dir, metadata_path):
        self.images_dir = Path(images_dir)
        self.metadata_path = Path(metadata_path)

    @classmethod
    def from_config(cls, config):
        """Relative paths in config.json are relative to the project root."""
        dataset = config.get("dataset", {})
        return cls(
            PROJECT_ROOT / dataset.get("images_dir", DEFAULT_IMAGES_DIR),
            PROJECT_ROOT / dataset.get("metadata_file", DEFAULT_METADATA_FILE),
        )

    # --- Reading -----------------------------------------------------------

    def get_records(self):
        """Return every metadata record, oldest first."""
        try:
            records = json.loads(
                self.metadata_path.read_text(encoding="utf-8")
            )
        except FileNotFoundError:
            return []
        except (OSError, ValueError) as error:
            raise DatasetError(
                f"Could not read {self.metadata_path}: {error}"
            ) from error

        if not isinstance(records, list):
            raise DatasetError(f"{self.metadata_path} must contain a list")

        return records

    def filter_records(self, event_id=None, group=None, text=None):
        """Return records matching every filter given.

        `text` is a case-insensitive search of the prompt and the event's
        name, description and location.
        """
        matches = []

        for record in self.get_records():
            if not isinstance(record, dict):
                continue  # reported by the dataset validator
            if event_id is not None and record.get("event_id") != event_id:
                continue
            if group is not None and record.get("group") != group:
                continue
            if text:
                event = record.get("event") or {}
                searchable = [record.get("prompt")] + [
                    event.get(key)
                    for key in ("name", "description", "location")
                ]
                haystack = " ".join(str(s) for s in searchable if s).lower()
                if text.lower() not in haystack:
                    continue
            matches.append(record)

        return matches

    def get_image_path(self, filename):
        return self.images_dir / filename

    # --- Writing -----------------------------------------------------------

    def save(self, result, event):
        """Store a GenerationResult for its event; return the new record.

        Either everything is saved or nothing is.
        """
        try:
            return self._save(result, event)
        except (DatasetError, OSError) as error:
            logger.error(
                "Saving Group %s image for event %s failed: %s",
                result.group, result.event_id, error
            )
            if isinstance(error, DatasetError):
                raise
            raise DatasetError(f"Could not save image: {error}") from error

    def _save(self, result, event):
        if event["event_id"] != result.event_id:
            raise DatasetError(
                f"Image belongs to event {result.event_id}, "
                f"not event {event['event_id']}"
            )

        # Do everything that can fail before touching the disk.
        records = self.get_records()
        image = normalize_image(result.image)
        initial_image = None
        if result.initial_image is not None:
            initial_image = normalize_image(result.initial_image)

        image_id = self._unique_id(result, records)
        filename = f"{image_id}.png"
        initial_filename = None
        files = {filename: image}
        if initial_image is not None:
            initial_filename = f"{image_id}_initial.png"
            files[initial_filename] = initial_image

        record = {
            "image_id": image_id,
            "event_id": result.event_id,
            "group": result.group,
            "filename": filename,
            "prompt": result.prompt,
            "created_at": result.created_at,
            "feedback": result.feedback,
            "initial_filename": initial_filename,
            "initial_prompt": result.initial_prompt,
            # Snapshot, so the record still makes sense if events.json changes.
            "event": event,
        }
        metadata = json.dumps(records + [record], indent=4, ensure_ascii=False)

        written = []
        try:
            self.images_dir.mkdir(parents=True, exist_ok=True)
            self.metadata_path.parent.mkdir(parents=True, exist_ok=True)
            for name, data in files.items():
                path = self.get_image_path(name)
                _write_atomic(path, data)
                written.append(path)
            _write_atomic(self.metadata_path, metadata.encode("utf-8"))
        except OSError:
            for path in written:
                _delete_quietly(path)
            raise

        return record

    def normalize_stored_image(self, filename):
        """Rewrite an image already in the dataset as RGB PNG."""
        path = self.get_image_path(filename)
        try:
            _write_atomic(path, normalize_image(path.read_bytes()))
        except OSError as error:
            raise DatasetError(
                f"Could not convert {filename}: {error}"
            ) from error

    def _unique_id(self, result, records):
        """{event_id}_{group}_{timestamp}, numbered if already taken."""
        timestamp = re.sub(r"[^0-9T]", "", result.created_at)
        safe_event_id = re.sub(r"[^A-Za-z0-9-]", "-", str(result.event_id))
        base = f"{safe_event_id}_{result.group}_{timestamp}"

        used = {record.get("image_id") for record in records}
        candidate = base
        number = 2
        while candidate in used or \
                self.get_image_path(f"{candidate}.png").exists():
            candidate = f"{base}_{number}"
            number += 1

        return candidate
