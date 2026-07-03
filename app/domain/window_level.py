import numpy as np


# Önceden tanımlı CT pencereleri
PRESETS: dict[str, tuple[float, float]] = {
    "Default":     (400,   40),
    "Bone":        (2000, 500),
    "Lung":        (1500, -600),
    "Soft Tissue": (400,   40),
    "Brain":       (80,    40),
    "Liver":       (150,   30),
    "Abdomen":     (350,   40),
}


def apply_window_level(
    data: np.ndarray,
    window: float,
    level: float,
) -> np.ndarray:
    """
    float32 dilimi (HU veya raw) → uint8 [0,255] dönüştürür.

    Formül:
        lower = level - window/2
        upper = level + window/2
        clip → normalize → scale to 255
    """
    lower = level - window / 2.0
    upper = level + window / 2.0
    clipped = np.clip(data.astype(np.float32), lower, upper)
    normalized = (clipped - lower) / (upper - lower)  # [0, 1]
    return (normalized * 255).astype(np.uint8)
