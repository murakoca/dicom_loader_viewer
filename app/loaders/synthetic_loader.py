import numpy as np


class SyntheticLoader:
    """
    Gerçek dosya okumak yerine rastgele 3-D uint8 veri üretir.
    Geliştirme/test amaçlıdır; gerçek yükleyici yokken fallback olarak kullanılır.
    """

    DEFAULT_SHAPE = (64, 64, 64)

    def load(self, path: str) -> np.ndarray:
        """path parametresi görmezden gelinir; her zaman sentetik veri döner."""
        return np.random.randint(0, 256, size=self.DEFAULT_SHAPE, dtype=np.uint8)
