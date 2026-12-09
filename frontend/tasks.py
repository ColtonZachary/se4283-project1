"""Runs slow work in the background so the window stays responsive."""

import threading

from PySide6.QtCore import QObject, Signal, Slot

from frontend.controller import describe_error


class BackgroundTask(QObject):
    """Runs one function at a time on a background thread.

    Signals always arrive on the GUI thread.
    """

    progress = Signal(str, int, int)
    succeeded = Signal(object)
    failed = Signal(str)

    _finished = Signal(object, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.is_running = False
        self._finished.connect(self._on_finished)

    def start(self, work):
        """Run work(report). Returns False if something is already running."""
        if self.is_running:
            return False

        self.is_running = True
        threading.Thread(target=self._run, args=(work,), daemon=True).start()
        return True

    def _run(self, work):
        result, message = None, None
        try:
            result = work(self._report)
        except Exception as error:  # shown to the user, never crashes the app
            message = describe_error(error)

        try:
            self._finished.emit(result, message)
        except RuntimeError:
            pass  # the window was closed while the work was running

    def _report(self, message, done, total):
        try:
            self.progress.emit(message, done, total)
        except RuntimeError:
            pass

    @Slot(object, object)
    def _on_finished(self, result, message):
        self.is_running = False
        if message is not None:
            self.failed.emit(message)
        else:
            self.succeeded.emit(result)
