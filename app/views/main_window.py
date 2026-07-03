from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QPushButton, QFileDialog, QSlider, QLabel, QStatusBar,
    QComboBox, QGroupBox, QGridLayout, QSpinBox, QDoubleSpinBox,
    QTextEdit, QSizePolicy, QToolButton
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QObject
from PyQt5.QtGui import QColor
from app.domain.window_level import PRESETS
from app.views.histogram_widget import HistogramWidget
import numpy as np


# ------------------------------------------------------------------ #
# Worker: yüklemeyi UI thread'inden çıkarır                           #
# ------------------------------------------------------------------ #

class _LoadWorker(QObject):
    finished = pyqtSignal(object)   # volume
    error    = pyqtSignal(str)

    def __init__(self, controller, path):
        super().__init__()
        self.controller = controller
        self.path = path

    def run(self):
        try:
            vol = self.controller.load(self.path)
            self.finished.emit(vol)
        except Exception as e:
            self.error.emit(str(e))


# ------------------------------------------------------------------ #
# MainWindow                                                           #
# ------------------------------------------------------------------ #

class MainWindow(QMainWindow):
    def __init__(self, controller, slice_view, event_bus):
        super().__init__()
        self.controller  = controller
        self.slice_view  = slice_view
        self.event_bus   = event_bus
        self._volume     = None
        self._current_axis = "Z"
        self._wl_window  = 400.0
        self._wl_level   = 40.0
        self._slice_arr  = None   # histogram + ROI için ham dizi

        self._setup_ui()
        self._connect_events()

    # ================================================================ #
    # UI kurulum                                                        #
    # ================================================================ #

    def _setup_ui(self):
        self.setWindowTitle("Volumetric Slicer")
        self.resize(1100, 750)
        self._apply_dark_style()

        central = QWidget()
        root = QHBoxLayout(central)
        root.setContentsMargins(6, 6, 6, 6)
        root.setSpacing(6)

        # ---------- Sol panel ----------
        left_panel = QWidget()
        left_panel.setFixedWidth(230)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(6)

        # Dosya aç
        self.open_btn = QPushButton("📂  Open Volume / Folder")
        self.open_btn.clicked.connect(self._open_file)
        left_layout.addWidget(self.open_btn)

        # Eksen seçimi
        axis_box = QGroupBox("Axis")
        axis_layout = QHBoxLayout(axis_box)
        self._axis_buttons = {}
        for ax in ("X", "Y", "Z"):
            btn = QToolButton()
            btn.setText(ax)
            btn.setCheckable(True)
            btn.setChecked(ax == "Z")
            btn.clicked.connect(lambda checked, a=ax: self._on_axis_changed(a))
            axis_layout.addWidget(btn)
            self._axis_buttons[ax] = btn
        left_layout.addWidget(axis_box)

        # Window / Level
        wl_box = QGroupBox("Window / Level")
        wl_grid = QGridLayout(wl_box)

        wl_grid.addWidget(QLabel("Preset:"), 0, 0)
        self.wl_preset_combo = QComboBox()
        for name in PRESETS:
            self.wl_preset_combo.addItem(name)
        self.wl_preset_combo.currentTextChanged.connect(self._on_preset_changed)
        wl_grid.addWidget(self.wl_preset_combo, 0, 1)

        wl_grid.addWidget(QLabel("Window:"), 1, 0)
        self.wl_window_spin = QDoubleSpinBox()
        self.wl_window_spin.setRange(1, 10000)
        self.wl_window_spin.setValue(self._wl_window)
        self.wl_window_spin.valueChanged.connect(self._on_wl_changed)
        wl_grid.addWidget(self.wl_window_spin, 1, 1)

        wl_grid.addWidget(QLabel("Level:"), 2, 0)
        self.wl_level_spin = QDoubleSpinBox()
        self.wl_level_spin.setRange(-5000, 5000)
        self.wl_level_spin.setValue(self._wl_level)
        self.wl_level_spin.valueChanged.connect(self._on_wl_changed)
        wl_grid.addWidget(self.wl_level_spin, 2, 1)

        left_layout.addWidget(wl_box)

        # Araçlar
        tools_box = QGroupBox("Tools")
        tools_layout = QVBoxLayout(tools_box)
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["🖱  View", "📏  Measure", "⬜  ROI"])
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        tools_layout.addWidget(self.mode_combo)

        self.measure_label = QLabel("—")
        self.measure_label.setWordWrap(True)
        self.measure_label.setStyleSheet("color: #ffeb3b; font-size: 11px;")
        tools_layout.addWidget(self.measure_label)

        self.roi_label = QLabel("—")
        self.roi_label.setWordWrap(True)
        self.roi_label.setStyleSheet("color: #69f0ae; font-size: 11px;")
        tools_layout.addWidget(self.roi_label)

        left_layout.addWidget(tools_box)

        # Metadata
        meta_box = QGroupBox("DICOM Metadata")
        meta_layout = QVBoxLayout(meta_box)
        self.meta_text = QTextEdit()
        self.meta_text.setReadOnly(True)
        self.meta_text.setFixedHeight(160)
        self.meta_text.setStyleSheet("font-size: 10px; background: #1a1a1a; color: #aaa;")
        meta_layout.addWidget(self.meta_text)
        left_layout.addWidget(meta_box)

        left_layout.addStretch()

        # ---------- Orta alan ----------
        center = QWidget()
        center_layout = QVBoxLayout(center)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.setSpacing(4)

        # Volume bilgisi
        self.info_label = QLabel("No volume loaded")
        self.info_label.setAlignment(Qt.AlignCenter)
        self.info_label.setStyleSheet("color: #888; font-size: 11px;")
        center_layout.addWidget(self.info_label)

        # Görüntü
        center_layout.addWidget(self.slice_view, stretch=1)

        # Slice slider
        slider_row = QHBoxLayout()
        slider_row.addWidget(QLabel("Slice:"))
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setMinimum(0)
        self.slider.setMaximum(63)
        self.slider.setValue(0)
        self.slider.setEnabled(False)
        self.slider.valueChanged.connect(self._on_slider_changed)
        slider_row.addWidget(self.slider, stretch=1)
        self.slice_idx_label = QLabel("0 / 63")
        self.slice_idx_label.setFixedWidth(60)
        self.slice_idx_label.setAlignment(Qt.AlignCenter)
        slider_row.addWidget(self.slice_idx_label)
        center_layout.addLayout(slider_row)

        # Histogram
        self.histogram = HistogramWidget()
        center_layout.addWidget(self.histogram)

        # ---------- Splitter ----------
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_panel)
        splitter.addWidget(center)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        root.addWidget(splitter)
        self.setCentralWidget(central)

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready  —  Open a DICOM folder, .dcm or .nii file")

    # ================================================================ #
    # Event bağlantıları                                                #
    # ================================================================ #

    def _connect_events(self):
        self.event_bus.subscribe("volume_loaded", self._on_volume_loaded)
        self.event_bus.subscribe("slice_updated", self._on_slice_updated)
        self.slice_view.measurement_ready.connect(self._on_measurement)
        self.slice_view.roi_ready.connect(self._on_roi)

    # ================================================================ #
    # Slot'lar                                                          #
    # ================================================================ #

    def _open_file(self):
        # Önce klasör, sonra dosya sor
        choice = QFileDialog.getExistingDirectory(self, "DICOM Klasörü Aç")
        if not choice:
            choice, _ = QFileDialog.getOpenFileName(
                self, "Dosya Aç", "",
                "Medical Images (*.dcm *.nii *.nii.gz);;All Files (*)"
            )
        if not choice:
            return
        self.status_bar.showMessage(f"Yükleniyor: {choice}")
        self.open_btn.setEnabled(False)
        self._start_load_thread(choice)

    def _start_load_thread(self, path: str):
        self._thread = QThread()
        self._worker = _LoadWorker(self.controller, path)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._thread.quit)
        self._worker.error.connect(self._on_load_error)
        self._worker.error.connect(self._thread.quit)
        self._thread.finished.connect(lambda: self.open_btn.setEnabled(True))
        self._thread.start()

    def _on_load_error(self, msg: str):
        self.status_bar.showMessage(f"Hata: {msg}")
        self.open_btn.setEnabled(True)

    def _on_volume_loaded(self, volume):
        self._volume = volume
        axis_max = volume.max_index(self._current_axis)
        self.slider.setMaximum(axis_max)
        self.slider.setValue(0)
        self.slider.setEnabled(True)
        shape = volume.shape
        self.info_label.setText(
            f"Shape: {shape[0]} × {shape[1]} × {shape[2]}  |  "
            f"dtype: {volume.data.dtype}"
        )
        # Pixel spacing'i view'a ilet
        self.slice_view.set_pixel_spacing(volume.pixel_spacing)
        # Metadata paneli
        self._show_metadata(volume.metadata)
        self.status_bar.showMessage("Yükleme tamamlandı.")

    def _on_slice_updated(self, payload):
        if isinstance(payload, dict):
            idx  = payload["index"]
            axis = payload["axis"]
        else:
            idx, axis = payload, self._current_axis
        mx = self.slider.maximum()
        self.slice_idx_label.setText(f"{idx} / {mx}")
        self.status_bar.showMessage(f"Axis: {axis}   Slice: {idx} / {mx}")

        # Ham diziyi al → histogram + ROI
        if self._volume:
            arr = self._volume.get_slice(axis, idx)
            self._slice_arr = arr
            self.slice_view.set_slice_array(arr)
            self.histogram.update_histogram(arr, self._wl_window, self._wl_level)

    def _on_slider_changed(self, value: int):
        self.slice_idx_label.setText(f"{value} / {self.slider.maximum()}")
        if self._volume:
            self.controller.update_slice(value, self._current_axis)

    def _on_axis_changed(self, axis: str):
        self._current_axis = axis
        for ax, btn in self._axis_buttons.items():
            btn.setChecked(ax == axis)
        if self._volume:
            mx = self._volume.max_index(axis)
            self.slider.setMaximum(mx)
            self.slider.setValue(0)
            self.controller.update_slice(0, axis)

    def _on_preset_changed(self, name: str):
        window, level = PRESETS.get(name, (400, 40))
        self.wl_window_spin.blockSignals(True)
        self.wl_level_spin.blockSignals(True)
        self.wl_window_spin.setValue(window)
        self.wl_level_spin.setValue(level)
        self.wl_window_spin.blockSignals(False)
        self.wl_level_spin.blockSignals(False)
        self._apply_wl(window, level)

    def _on_wl_changed(self):
        w = self.wl_window_spin.value()
        l = self.wl_level_spin.value()
        self._apply_wl(w, l)

    def _apply_wl(self, window: float, level: float):
        self._wl_window = window
        self._wl_level  = level
        self.controller.set_window_level(window, level)
        # Mevcut slice'ı yeniden render et
        if self._volume:
            self.controller.update_slice(self.slider.value(), self._current_axis)

    def _on_mode_changed(self, index: int):
        modes = ["view", "measure", "roi"]
        self.slice_view.set_mode(modes[index])

    def _on_measurement(self, px_dist: float, mm_dist: float):
        self.measure_label.setText(
            f"📏 {px_dist:.1f} px\n   {mm_dist:.2f} mm"
        )

    def _on_roi(self, stats: dict):
        self.roi_label.setText(
            f"Mean: {stats['mean']:.1f}\n"
            f"Min:  {stats['min']:.1f}   Max: {stats['max']:.1f}\n"
            f"Std:  {stats['std']:.1f}   ({stats['pixels']} px)"
        )

    def _show_metadata(self, metadata: dict):
        if not metadata:
            self.meta_text.setPlainText("(metadata yok)")
            return
        lines = [f"{k}: {v}" for k, v in metadata.items() if v]
        self.meta_text.setPlainText("\n".join(lines))

    # ================================================================ #
    # Dark theme                                                        #
    # ================================================================ #

    def _apply_dark_style(self):
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #1e1e1e;
                color: #e0e0e0;
                font-size: 12px;
            }
            QGroupBox {
                border: 1px solid #3a3a3a;
                border-radius: 4px;
                margin-top: 6px;
                padding-top: 6px;
                font-weight: bold;
                color: #aaa;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px;
            }
            QPushButton, QToolButton {
                background-color: #2d2d2d;
                border: 1px solid #444;
                border-radius: 4px;
                padding: 5px 10px;
                color: #e0e0e0;
            }
            QPushButton:hover, QToolButton:hover { background-color: #3a3a3a; }
            QPushButton:pressed, QToolButton:checked { background-color: #0078d4; border-color: #0078d4; }
            QSlider::groove:horizontal {
                height: 4px; background: #3a3a3a; border-radius: 2px;
            }
            QSlider::handle:horizontal {
                width: 14px; height: 14px;
                background: #0078d4; border-radius: 7px;
                margin: -5px 0;
            }
            QComboBox, QDoubleSpinBox, QSpinBox {
                background: #2d2d2d; border: 1px solid #444;
                border-radius: 3px; padding: 3px;
            }
            QSplitter::handle { background: #333; width: 2px; }
            QLabel { color: #ccc; }
            QStatusBar { color: #888; font-size: 11px; }
            QTextEdit { border: none; }
        """)
