"""Error logging (SRS 3.4.1).

Every log line records a timestamp, the component that logged it (the logger
name), and a description.
"""

import logging
from pathlib import Path

LOG_FORMAT = "%(asctime)s | %(name)s | %(levelname)s | %(message)s"

_ROOT_LOGGER_NAME = "imagegen"


def configure_logging(log_file="logs/errors.log", level=logging.INFO):
    """Send all component logs to a file. Safe to call more than once."""
    root = logging.getLogger(_ROOT_LOGGER_NAME)
    root.setLevel(level)

    log_path = Path(log_file).resolve()
    for handler in root.handlers:
        if isinstance(handler, logging.FileHandler) and \
                Path(handler.baseFilename) == log_path:
            return root

    log_path.parent.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    root.addHandler(handler)

    return root


def get_logger(component):
    """Logger for one component, e.g. get_logger('ai_client')."""
    return logging.getLogger(f"{_ROOT_LOGGER_NAME}.{component}")
