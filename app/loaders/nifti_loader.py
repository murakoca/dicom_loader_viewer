import numpy as np

try:
    import nibabel as nib
    _NIBABEL_AVAILABLE = True
except ImportError:
    _NIBABEL_AVAILABLE = False


class NiftiLoader:
    """
    .nii ve .nii.gz dosyalarını okur.
    nibabel get_fdata() float64 döndürür; float32'ye dönüştürülür.
    Eksen sırası (X, Y, Z) olarak korunur.
    """

    def __init__(self):
        if not _NIBABEL_AVAILABLE:
            raise ImportError("nibabel kurulu değil. 'pip install nibabel' çalıştırın.")
        self.affine: np.ndarray | None = None
        self.header = None

    def load(self, path: str) -> np.ndarray:
        img = nib.load(path)
        self.affine = img.affine
        self.header = img.header
        data = img.get_fdata(dtype=np.float32)
        if data.ndim == 4:
            # fMRI/4D: yalnızca ilk zaman adımı
            data = data[..., 0]
        if data.ndim != 3:
            raise ValueError(f"NIfTI verisi 3-D olmalı, gelen: {data.shape}")
        return data
