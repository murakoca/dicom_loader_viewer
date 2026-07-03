class SlicePresenter:
    def __init__(self, view, converter, event_bus):
        self.view      = view
        self.converter = converter
        self.event_bus = event_bus
        self.event_bus.subscribe("slice_updated", self._on_slice_updated)

    def present(self, slice_data):
        pixmap = self.converter.convert(slice_data)
        self.view.set_slice(pixmap)

    def set_window_level(self, window: float, level: float) -> None:
        self.converter.set_window_level(window, level)
        # Mevcut görüntüyü yeniden render et
        self.view.update()

    def _on_slice_updated(self, payload):
        if isinstance(payload, dict):
            self.view.set_status(f"Axis: {payload['axis']}  Slice: {payload['index']}")
        else:
            self.view.set_status(f"Slice: {payload}")
