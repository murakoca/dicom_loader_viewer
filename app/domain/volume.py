from dataclasses import dataclass, field
import numpy as np


@dataclass
class Volume:
    """
    3-D hacim verisi domain nesnesi.
    data: shape (X, Y, Z) — float32 (HU veya raw intensity) veya uint8.
    pixel_spacing: (row_mm, col_mm) — ölçüm için.
    slice_thickness: mm cinsinden kesit kalınlığı.
    metadata: DICOM/NIfTI'dan gelen ek bilgiler.
    """
    data: np.ndarray
    pixel_spacing: tuple[float, float] = field(default=(1.0, 1.0))
    slice_thickness: float = 1.0
    metadata: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.data.ndim != 3:
            raise ValueError(f"Volume data must be 3-D, got shape {self.data.shape}")

    @property
    def shape(self) -> tuple:
        return self.data.shape

    # ------------------------------------------------------------------ #
    # Axis slicing                                                         #
    # ------------------------------------------------------------------ #

    def get_slice_x(self, index: int) -> np.ndarray:
        """Sagittal dilim (YZ düzlemi)."""
        self._check("X", index, self.data.shape[0])
        return self.data[index, :, :]

    def get_slice_y(self, index: int) -> np.ndarray:
        """Coronal dilim (XZ düzlemi)."""
        self._check("Y", index, self.data.shape[1])
        return self.data[:, index, :]

    def get_slice_z(self, index: int) -> np.ndarray:
        """Axial dilim (XY düzlemi)."""
        self._check("Z", index, self.data.shape[2])
        return self.data[:, :, index]

    def get_slice(self, axis: str, index: int) -> np.ndarray:
        axis = axis.upper()
        if axis == "X":
            return self.get_slice_x(index)
        if axis == "Y":
            return self.get_slice_y(index)
        if axis == "Z":
            return self.get_slice_z(index)
        raise ValueError(f"Geçersiz eksen: {axis}. 'X', 'Y' veya 'Z' olmalı.")

    def max_index(self, axis: str) -> int:
        axis = axis.upper()
        mapping = {"X": 0, "Y": 1, "Z": 2}
        if axis not in mapping:
            raise ValueError(f"Geçersiz eksen: {axis}")
        return self.data.shape[mapping[axis]] - 1

    # ------------------------------------------------------------------ #

    def _check(self, axis_name: str, index: int, size: int) -> None:
        if not (0 <= index < size):
            raise IndexError(
                f"{axis_name} ekseninde index {index} geçersiz "
                f"(aralık: 0–{size - 1})"
            )
