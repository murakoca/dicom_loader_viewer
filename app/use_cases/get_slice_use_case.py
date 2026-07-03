class GetSliceUseCase:
    """
    Yüklü hacimdeki belirli bir dilimi döndürür.
    axis: 'X' | 'Y' | 'Z'
    """

    def __init__(self, repository):
        self.repository = repository

    def execute(self, index: int, axis: str = "Z"):
        if index < 0:
            raise ValueError(f"Slice index must be >= 0, got {index}")
        return self.repository.get_slice(axis, index)
