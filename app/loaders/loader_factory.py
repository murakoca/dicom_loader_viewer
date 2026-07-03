import os
from app.loaders.synthetic_loader import SyntheticLoader


class LoaderFactory:
    """
    Dosya uzantısına / klasör içeriğine göre uygun yükleyiciyi döndürür.
    Yeni loader eklemek için: LoaderFactory.register('.ext', MyLoader)
    """

    _REGISTRY: dict = {}

    @classmethod
    def register(cls, extension: str, loader_class) -> None:
        cls._REGISTRY[extension.lower()] = loader_class

    def create(self, path: str):
        # Klasör → DICOM
        if os.path.isdir(path):
            return self._make_dicom_loader()

        ext = os.path.splitext(path)[-1].lower()

        # .nii.gz özel durum
        if path.lower().endswith(".nii.gz"):
            return self._make_nifti_loader()

        loader_class = self._REGISTRY.get(ext)
        if loader_class:
            return loader_class()

        # Uzantıya göre otomatik seçim
        if ext == ".dcm":
            return self._make_dicom_loader()
        if ext == ".nii":
            return self._make_nifti_loader()

        return SyntheticLoader()

    # ------------------------------------------------------------------ #

    def _make_dicom_loader(self):
        try:
            from app.loaders.dicom_loader import DicomLoader
            return DicomLoader()
        except ImportError as e:
            print(f"[LoaderFactory] DicomLoader kullanılamıyor: {e}. SyntheticLoader kullanılıyor.")
            return SyntheticLoader()

    def _make_nifti_loader(self):
        try:
            from app.loaders.nifti_loader import NiftiLoader
            return NiftiLoader()
        except ImportError as e:
            print(f"[LoaderFactory] NiftiLoader kullanılamıyor: {e}. SyntheticLoader kullanılıyor.")
            return SyntheticLoader()
