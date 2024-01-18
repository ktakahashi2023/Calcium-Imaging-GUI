from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class VideoPlayerConstants:
    PLAYBACKRATE: float
    REPRODUCTION_SPEEDS: list[float]
    STACK_WATERSHED_RATIO: int = 2


@dataclass(frozen=True, slots=True)
class WelcomingCentralWidgetConstants:
    BUTTON_LAYOUT_SPACING: int = 5
    BUTTON_MIN_HEIGHT: int = 50
    BUTTON_WIDGET_SIZE: tuple[int, int] = (500, 500)


@dataclass(frozen=True, slots=True)
class GaborMappingWidgetConstants:
    WIDGET_SIZE: tuple[int, int] = (600, 300)


@dataclass(frozen=True, slots=True)
class MaskCuratorConstants:
    PEN_SIZE_MIN: int = 1
    PEN_SIZE_DEFAULT: int = 5
    PEN_SIZE_MAX: int = 50
    WINDOW_SIZE = (800, 600)


@dataclass(frozen=True, slots=True)
class ArduinoConstants:
    PYTHON37: str

video_player_constants = VideoPlayerConstants(
    PLAYBACKRATE=0.3,
    REPRODUCTION_SPEEDS=[0.2, 0.5, 1.0, 2.0]
)

welcoming_central_widget = WelcomingCentralWidgetConstants()
gabor_mapping_widget_constants = GaborMappingWidgetConstants()
mask_curator_constants = MaskCuratorConstants()

arduino_constants = ArduinoConstants(
    PYTHON37=r'C:\Users\calci\AppData\Local\Programs\Python\Python37\python.exe'
)
