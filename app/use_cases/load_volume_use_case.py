class LoadVolumeUseCase:
    """
    Verilen yoldan hacim verisini yükler ve domain Volume nesnesi döndürür.
    Büyük dosyalar için bu use case bir worker thread'den çağrılmalıdır.
    """

    def __init__(self, repository):
        self.repository = repository

    def execute(self, path: str):
        if not path:
            raise ValueError("Path cannot be empty")
        return self.repository.load(path)
