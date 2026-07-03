from app.controllers.slicer_controller import SlicerController
from app.presenters.slice_presenter import SlicePresenter
from app.views.main_window import MainWindow
from app.views.graphics_slice_view import GraphicsSliceView
from app.converters.slice_to_pixmap_converter import SliceToPixmapConverter
from app.domain.event_bus import EventBus
from app.repositories.volume_repository import VolumeRepositoryImpl
from app.use_cases.load_volume_use_case import LoadVolumeUseCase
from app.use_cases.get_slice_use_case import GetSliceUseCase
from app.loaders.loader_factory import LoaderFactory
from app.domain.window_level import PRESETS


def build_app():
    event_bus        = EventBus()
    loader_factory   = LoaderFactory()
    repository       = VolumeRepositoryImpl(loader_factory)
    load_uc          = LoadVolumeUseCase(repository)
    get_slice_uc     = GetSliceUseCase(repository)

    # Varsayılan WL: Soft Tissue
    default_w, default_l = PRESETS["Default"]
    converter        = SliceToPixmapConverter(window=default_w, level=default_l)

    view             = GraphicsSliceView()
    presenter        = SlicePresenter(view, converter, event_bus)
    controller       = SlicerController(load_uc, get_slice_uc, presenter, event_bus)

    return MainWindow(controller, view, event_bus)
