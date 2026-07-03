from collections import defaultdict
from threading import Lock
from PyQt5.QtCore import QObject, QMetaObject, Qt, QThread, QCoreApplication, pyqtSlot


class EventBus(QObject):
    """
    Thread-safe publish/subscribe event bus.
    Tüm callback'ler GUI thread'inde çalıştırılır.
    Timer kullanılmaz, sadece QMetaObject.invokeMethod ile yönlendirme yapılır.
    """

    def __init__(self):
        super().__init__()
        self._subscribers: dict[str, list] = defaultdict(list)
        self._lock = Lock()
        self._pending: list[tuple] = []   # (callback, payload)

    def subscribe(self, event_name: str, callback) -> None:
        with self._lock:
            self._subscribers[event_name].append(callback)

    def unsubscribe(self, event_name: str, callback) -> None:
        with self._lock:
            try:
                self._subscribers[event_name].remove(callback)
            except ValueError:
                pass

    def publish(self, event_name: str, payload=None) -> None:
        with self._lock:
            callbacks = list(self._subscribers.get(event_name, []))

        for cb in callbacks:
            with self._lock:
                self._pending.append((cb, payload))

        # GUI thread'inde işleme
        if QThread.currentThread() != QCoreApplication.instance().thread():
            QMetaObject.invokeMethod(self, "_process_pending", Qt.QueuedConnection)
        else:
            self._process_pending()

    @pyqtSlot()
    def _process_pending(self):
        """GUI thread'inde çalıştırılır, tüm bekleyen callback'leri işler."""
        with self._lock:
            if not self._pending:
                return
            items = self._pending.copy()
            self._pending.clear()

        for cb, payload in items:
            cb(payload)