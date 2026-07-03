from collections import defaultdict
from threading import Lock
from PyQt5.QtCore import QTimer, QCoreApplication, QThread


class EventBus:
    """
    Thread-safe publish/subscribe event bus.

    Tüm callback'ler (subscriber'lar) doğrudan publish eden thread'de değil,
    ana GUI thread'inin event loop'una QTimer.singleShot(0) ile gönderilir.
    Bu sayede UI elemanlarına (QWidget, QTextEdit, QLabel vb.) erişim
    sırasında "QObject: Cannot create children for a parent that is in a
    different thread" hatası oluşmaz.
    """

    def __init__(self):
        self._subscribers: dict[str, list] = defaultdict(list)
        self._lock = Lock()

    def subscribe(self, event_name: str, callback) -> None:
        """Verilen olaya abone olur."""
        with self._lock:
            self._subscribers[event_name].append(callback)

    def unsubscribe(self, event_name: str, callback) -> None:
        """Aboneliği iptal eder."""
        with self._lock:
            try:
                self._subscribers[event_name].remove(callback)
            except ValueError:
                pass

    def publish(self, event_name: str, payload=None) -> None:
        """
        Olayı yayınlar.

        - Mevcut thread GUI thread'i ise callback'ler doğrudan çağrılır.
        - Mevcut thread bir worker (arka plan) thread'i ise callback'ler
          QTimer.singleShot(0) ile ana thread'e ertelenir.
        """
        with self._lock:
            # Lock altında callback listesinin bir kopyasını al
            callbacks = list(self._subscribers.get(event_name, []))

        # GUI thread'ini al
        gui_thread = QCoreApplication.instance().thread()
        current_thread = QThread.currentThread()

        for callback in callbacks:
            # callback'i payload ile çağıran wrapper
            def wrapper(cb=callback, p=payload):
                cb(p)

            if current_thread != gui_thread:
                # Arka plan thread'inden geliyor → GUI thread'ine ertelenir
                QTimer.singleShot(0, wrapper)
            else:
                # Zaten GUI thread'inde → doğrudan çalıştır
                wrapper()