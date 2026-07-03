class SlicerController:
    def __init__(self, load_volume_use_case, get_slice_use_case, presenter, event_bus):
        self.load_volume_use_case = load_volume_use_case
        self.get_slice_use_case   = get_slice_use_case
        self.presenter            = presenter
        self.event_bus            = event_bus
        self._current_axis        = "Z"

    def load(self, path: str):
        volume = self.load_volume_use_case.execute(path)
        self.event_bus.publish("volume_loaded", volume)
        self.update_slice(0, self._current_axis)
        return volume

    def update_slice(self, index: int, axis: str | None = None):
        if axis:
            self._current_axis = axis.upper()
        slice_data = self.get_slice_use_case.execute(index, self._current_axis)
        self.presenter.present(slice_data)
        self.event_bus.publish("slice_updated", {"index": index, "axis": self._current_axis})
        return slice_data

    def set_window_level(self, window: float, level: float):
        self.presenter.set_window_level(window, level)
        self.event_bus.publish("wl_changed", {"window": window, "level": level})
