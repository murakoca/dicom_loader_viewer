from PyQt5.QtGui import QPixmap, QImage
import numpy as np
from app.domain.window_level import apply_window_level


class SliceToPixmapConverter:
    """
    NumPy 2-D diziyi (float32 veya uint8) Window/Level uygulanmış
    QPixmap'e çevirir.

    window / level None ise:
    - uint8 → doğrudan kullanılır
    - float32 → verinin min/max'ına göre otomatik normalize edilir
    """

    def __init__(self, window: float | None = None, level: float | None = None):
        self.window = window
        self.level = level

    def set_window_level(self, window: float, level: float) -> None:
        self.window = window
        self.level = level

    def convert(self, slice_data: np.ndarray) -> QPixmap:
        arr = np.ascontiguousarray(slice_data)

        # Window/Level uygula
        if self.window is not None and self.level is not None:
            arr8 = apply_window_level(arr, self.window, self.level)
        elif arr.dtype != np.uint8:
            # Otomatik normalize
            mn, mx = float(arr.min()), float(arr.max())
            span = mx - mn if mx != mn else 1.0
            arr8 = ((arr - mn) / span * 255).astype(np.uint8)
        else:
            arr8 = arr

        arr8 = np.ascontiguousarray(arr8)

        if arr8.ndim != 2:
            raise ValueError(f"Slice must be 2-D, got shape {arr8.shape}")

        h, w = arr8.shape
        img = QImage(arr8.data, w, h, w, QImage.Format_Grayscale8)
        return QPixmap.fromImage(img.copy())
