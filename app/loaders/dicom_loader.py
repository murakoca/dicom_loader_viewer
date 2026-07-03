# app/loaders/dicom_loader.py

import os
import numpy as np

try:
    import pydicom
    _PYDICOM_AVAILABLE = True
except ImportError:
    _PYDICOM_AVAILABLE = False


class DicomLoader:
    """
    DICOM klasörü veya tek .dcm dosyası okur.
    - path bir klasörse: içindeki tüm .dcm dosyaları okunur,
      SliceLocation veya InstanceNumber'a göre sıralanır, 3D volume üretilir.
    - path tek bir .dcm ise: o dosyanın bulunduğu klasör taranır.
    Metadata dict olarak .metadata özelliğinden erişilebilir.
    """

    def __init__(self):
        if not _PYDICOM_AVAILABLE:
            raise ImportError("pydicom kurulu değil. 'pip install pydicom' çalıştırın.")
        self.metadata: dict = {}
        self.pixel_spacing: tuple[float, float] = (1.0, 1.0)
        self.slice_thickness: float = 1.0

    # ------------------------------------------------------------------ #

    def load(self, path: str) -> np.ndarray:
        folder = path if os.path.isdir(path) else os.path.dirname(path)
        dcm_files = sorted(
            [os.path.join(folder, f) for f in os.listdir(folder)
             if f.lower().endswith(".dcm")]
        )
        if not dcm_files:
            raise FileNotFoundError(f"Klasörde .dcm dosyası bulunamadı: {folder}")

        datasets = [pydicom.dcmread(f) for f in dcm_files]
        datasets = self._sort_slices(datasets)

        # İlk dosyadan referans boyut ve metadata al
        ref_ds = datasets[0]
        ref_shape = ref_ds.pixel_array.shape
        self._extract_metadata(ref_ds)

        images = []
        skipped = 0

        for ds in datasets:
            arr = ds.pixel_array.astype(np.float32)

            # Boyut kontrolü: referans ile aynı değilse atla
            if arr.shape != ref_shape:
                skipped += 1
                # Dosya adını göstermeye çalış
                fname = getattr(ds, 'filename', 'bilinmeyen dosya')
                print(f"[DicomLoader] Uyarı: {fname} boyutu {arr.shape} "
                      f"referans {ref_shape} ile uyuşmuyor, atlanıyor.")
                continue

            # Rescale Slope / Intercept → Hounsfield Unit
            slope = float(getattr(ds, "RescaleSlope", 1))
            intercept = float(getattr(ds, "RescaleIntercept", 0))
            arr = arr * slope + intercept
            images.append(arr)

        if not images:
            raise ValueError(
                "Hiçbir DICOM dosyası referans boyutla uyuşmadı. "
                "Lütfen tutarlı boyutlu bir seri seçin."
            )

        if skipped > 0:
            print(f"[DicomLoader] Toplam {skipped} dosya atlandı. "
                  f"{len(images)} dosya ile hacim oluşturuldu.")

        volume = np.stack(images, axis=-1)   # (H, W, Z)
        return volume

    # ------------------------------------------------------------------ #

    def _sort_slices(self, datasets):
        def sort_key(ds):
            if hasattr(ds, "SliceLocation"):
                return float(ds.SliceLocation)
            if hasattr(ds, "InstanceNumber"):
                return int(ds.InstanceNumber)
            return 0
        return sorted(datasets, key=sort_key)

    def _extract_metadata(self, ds) -> None:
        def safe(tag, default=""):
            val = getattr(ds, tag, default)
            return str(val) if val != "" else default

        self.metadata = {
            "Patient Name":        safe("PatientName"),
            "Patient ID":          safe("PatientID"),
            "Age":                 safe("PatientAge"),
            "Sex":                 safe("PatientSex"),
            "Study Date":          safe("StudyDate"),
            "Modality":            safe("Modality"),
            "Series Description":  safe("SeriesDescription"),
            "Institution":         safe("InstitutionName"),
            "Slice Thickness":     safe("SliceThickness"),
            "Pixel Spacing":       safe("PixelSpacing"),
        }

        ps = getattr(ds, "PixelSpacing", [1.0, 1.0])
        self.pixel_spacing = (float(ps[0]), float(ps[1]))
        self.slice_thickness = float(getattr(ds, "SliceThickness", 1.0))