from PyQt5.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsPixmapItem
from PyQt5.QtGui import QPixmap, QPainter, QPen, QColor, QCursor
from PyQt5.QtCore import Qt, QPointF, QRectF, pyqtSignal
import math


class GraphicsSliceView(QGraphicsView):
    """
    Slice görüntüsü widget'ı.
    - Zoom: mouse wheel
    - Pan: sağ tık + sürükle
    - Ölçüm: 'M' tuşu → iki nokta arası piksel / mm mesafesi
    - ROI: 'R' tuşu → dikdörtgen çiz, istatistik döndür
    Sinyaller dış dünyaya (MainWindow) iletilir.
    """

    measurement_ready = pyqtSignal(float, float)   # px_dist, mm_dist
    roi_ready         = pyqtSignal(dict)            # {mean, min, max, std}

    def __init__(self, pixel_spacing: tuple[float, float] = (1.0, 1.0)):
        super().__init__()
        self.pixel_spacing = pixel_spacing         # (row_mm, col_mm)

        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self._pixmap_item = QGraphicsPixmapItem()
        self._scene.addItem(self._pixmap_item)

        self._status_text = "No slice loaded"
        self._slice_array = None                   # raw numpy array (ROI/measure için)

        # Zoom / pan
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorUnderMouse)
        self.setDragMode(QGraphicsView.NoDrag)
        self.setRenderHint(QPainter.SmoothPixmapTransform)

        # Ölçüm modu
        self._mode     = "view"    # "view" | "measure" | "roi"
        self._pt1: QPointF | None = None
        self._pt2: QPointF | None = None
        self._roi_rect: QRectF | None = None
        self._drag_start: QPointF | None = None

        # Çizim öğeleri (sahneye eklenir, her set_slice'ta temizlenir)
        self._overlay_items = []

    # ------------------------------------------------------------------ #
    # Public API                                                           #
    # ------------------------------------------------------------------ #

    def set_slice(self, pixmap: QPixmap) -> None:
        self._clear_overlays()
        self._pixmap_item.setPixmap(pixmap)
        self._scene.setSceneRect(QRectF(pixmap.rect()))
        self.fitInView(self._pixmap_item, Qt.KeepAspectRatio)
        self._status_text = ""

    def set_slice_array(self, arr) -> None:
        """ROI ve ölçüm için ham numpy dizisi saklanır."""
        self._slice_array = arr

    def set_status(self, text: str) -> None:
        self._status_text = text

    def set_mode(self, mode: str) -> None:
        """'view' | 'measure' | 'roi'"""
        self._mode = mode
        self._pt1 = self._pt2 = None
        self._roi_rect = None
        self._clear_overlays()
        cursors = {
            "view":    Qt.ArrowCursor,
            "measure": Qt.CrossCursor,
            "roi":     Qt.CrossCursor,
        }
        self.setCursor(QCursor(cursors.get(mode, Qt.ArrowCursor)))

    def set_pixel_spacing(self, spacing: tuple[float, float]) -> None:
        self.pixel_spacing = spacing

    # ------------------------------------------------------------------ #
    # Mouse events                                                         #
    # ------------------------------------------------------------------ #

    def wheelEvent(self, event):
        factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        self.scale(factor, factor)

    def mousePressEvent(self, event):
        scene_pos = self.mapToScene(event.pos())

        if event.button() == Qt.RightButton:
            self._drag_start = event.pos()
            self.setDragMode(QGraphicsView.ScrollHandDrag)
        elif event.button() == Qt.LeftButton:
            if self._mode == "measure":
                if self._pt1 is None:
                    self._pt1 = scene_pos
                else:
                    self._pt2 = scene_pos
                    self._draw_measurement()
                    self._emit_measurement()
                    self._pt1 = None
            elif self._mode == "roi":
                self._pt1 = scene_pos
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._mode == "roi" and self._pt1 and event.buttons() & Qt.LeftButton:
            self._pt2 = self.mapToScene(event.pos())
            self._draw_roi_preview()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.RightButton:
            self.setDragMode(QGraphicsView.NoDrag)
            self._drag_start = None
        elif event.button() == Qt.LeftButton and self._mode == "roi":
            if self._pt1 and self._pt2:
                self._emit_roi()
                self._pt1 = None
        super().mouseReleaseEvent(event)

    # ------------------------------------------------------------------ #
    # Drawing helpers                                                      #
    # ------------------------------------------------------------------ #

    def _clear_overlays(self):
        for item in self._overlay_items:
            self._scene.removeItem(item)
        self._overlay_items.clear()

    def _draw_measurement(self):
        self._clear_overlays()
        if not (self._pt1 and self._pt2):
            return
        pen = QPen(QColor(255, 255, 0), 1.5)
        line = self._scene.addLine(
            self._pt1.x(), self._pt1.y(),
            self._pt2.x(), self._pt2.y(), pen
        )
        self._overlay_items.append(line)

        # Mesafe etiketi
        dx = self._pt2.x() - self._pt1.x()
        dy = self._pt2.y() - self._pt1.y()
        px_dist = math.sqrt(dx * dx + dy * dy)
        mm_dist = px_dist * self.pixel_spacing[0]
        mid_x = (self._pt1.x() + self._pt2.x()) / 2
        mid_y = (self._pt1.y() + self._pt2.y()) / 2
        txt = self._scene.addText(f"{mm_dist:.1f} mm")
        txt.setDefaultTextColor(QColor(255, 255, 0))
        txt.setPos(mid_x, mid_y - 14)
        self._overlay_items.append(txt)

    def _draw_roi_preview(self):
        self._clear_overlays()
        if not (self._pt1 and self._pt2):
            return
        x1, y1 = self._pt1.x(), self._pt1.y()
        x2, y2 = self._pt2.x(), self._pt2.y()
        pen = QPen(QColor(0, 255, 0), 1.5, Qt.DashLine)
        rect = self._scene.addRect(
            min(x1, x2), min(y1, y2),
            abs(x2 - x1), abs(y2 - y1), pen
        )
        self._overlay_items.append(rect)

    def _emit_measurement(self):
        if not (self._pt1 and self._pt2):
            return
        dx = self._pt2.x() - self._pt1.x()
        dy = self._pt2.y() - self._pt1.y()
        px_dist = math.sqrt(dx * dx + dy * dy)
        mm_dist = px_dist * self.pixel_spacing[0]
        self.measurement_ready.emit(px_dist, mm_dist)

    def _emit_roi(self):
        import numpy as np
        if self._slice_array is None or not (self._pt1 and self._pt2):
            return
        x1 = int(min(self._pt1.x(), self._pt2.x()))
        x2 = int(max(self._pt1.x(), self._pt2.x()))
        y1 = int(min(self._pt1.y(), self._pt2.y()))
        y2 = int(max(self._pt1.y(), self._pt2.y()))
        # Sınırları kırp
        h, w = self._slice_array.shape[:2]
        x1, x2 = max(0, x1), min(w, x2)
        y1, y2 = max(0, y1), min(h, y2)
        roi = self._slice_array[y1:y2, x1:x2]
        if roi.size == 0:
            return
        stats = {
            "mean": float(np.mean(roi)),
            "min":  float(np.min(roi)),
            "max":  float(np.max(roi)),
            "std":  float(np.std(roi)),
            "pixels": roi.size,
        }
        self.roi_ready.emit(stats)
