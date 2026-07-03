from app.domain.volume import Volume


class VolumeRepositoryImpl:
    """
    Hacim verisini belleğe yükler; dilim ve metadata erişimi sağlar.
    Loader'dan gelen pixel_spacing / metadata Volume'a aktarılır.
    """

    def __init__(self, loader_factory):
        self.loader_factory = loader_factory
        self._volume: Volume | None = None

    def load(self, path: str) -> Volume:
        loader = self.loader_factory.create(path)
        data = loader.load(path)

        # Loader'a özgü metadata (DICOM için mevcut, diğerleri için varsayılan)
        pixel_spacing   = getattr(loader, "pixel_spacing",   (1.0, 1.0))
        slice_thickness = getattr(loader, "slice_thickness",  1.0)
        metadata        = getattr(loader, "metadata",         {})

        self._volume = Volume(
            data=data,
            pixel_spacing=pixel_spacing,
            slice_thickness=slice_thickness,
            metadata=metadata,
        )
        return self._volume

    def get_slice(self, axis: str, index: int):
        if self._volume is None:
            raise RuntimeError("Volume not loaded. Call load() first.")
        return self._volume.get_slice(axis, index)

    def get_metadata(self) -> dict:
        return self._volume.metadata if self._volume else {}

    @property
    def volume(self) -> Volume | None:
        return self._volume

    @property
    def is_loaded(self) -> bool:
        return self._volume is not None
