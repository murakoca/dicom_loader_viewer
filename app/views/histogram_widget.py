from PyQt5.QtWidgets import QWidget, QVBoxLayout, QSizePolicy
import numpy as np

try:
    from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
    from matplotlib.figure import Figure
    _MPL_AVAILABLE = True
except ImportError:
    _MPL_AVAILABLE = False


class HistogramWidget(QWidget):
    """
    Mevcut slice'ın piksel yoğunluk histogramını gösterir.
    matplotlib yoksa boş widget olarak kalır.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFixedHeight(130)
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)

        if _MPL_AVAILABLE:
            self._fig = Figure(figsize=(4, 1.2), facecolor="#1e1e1e")
            self._ax  = self._fig.add_subplot(111)
            self._canvas = FigureCanvas(self._fig)
            self._layout.addWidget(self._canvas)
            self._style_ax()
        else:
            from PyQt5.QtWidgets import QLabel
            lbl = QLabel("matplotlib kurulu değil — histogram devre dışı")
            lbl.setStyleSheet("color: #888; font-size: 11px;")
            self._layout.addWidget(lbl)

    def update_histogram(self, arr: np.ndarray, window: float = None, level: float = None) -> None:
        if not _MPL_AVAILABLE:
            return
        self._ax.cla()
        self._style_ax()

        flat = arr.flatten().astype(np.float32)
        counts, edges = np.histogram(flat, bins=200)
        centers = (edges[:-1] + edges[1:]) / 2
        self._ax.fill_between(centers, counts, color="#4fc3f7", alpha=0.7, linewidth=0)

        # WL çizgileri
        if window is not None and level is not None:
            lo = level - window / 2
            hi = level + window / 2
            self._ax.axvline(lo, color="#ff5252", linewidth=1)
            self._ax.axvline(hi, color="#ff5252", linewidth=1)
            self._ax.axvspan(lo, hi, alpha=0.15, color="#ff5252")

        self._canvas.draw()

    def _style_ax(self):
        self._ax.set_facecolor("#1e1e1e")
        self._ax.tick_params(colors="#888", labelsize=7)
        for spine in self._ax.spines.values():
            spine.set_edgecolor("#444")
        self._fig.tight_layout(pad=0.3)
