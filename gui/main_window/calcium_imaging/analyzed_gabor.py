import os

import numpy as np
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QMouseEvent, QImage
from PyQt6.QtWidgets import (
    QWidget,
    QGridLayout,
    QSplitter,
    QPushButton,
    QDockWidget,
    QMenu,
    QSlider,
    QLabel,
    QDialog,
    QSpinBox,
    QMessageBox
)

from .utils.top_dock_widget import TopDockWidget
from .utils.video_data_manager.players import ColorMapPlayer
from .utils.mask_curator import MaskCurator
# from .intensity_analyzer import IntensityAnalyzer
from .utils.video_data_manager import VideoDataManager

from gui.analyses import CalciumImaging
from .utils.video_data_manager.to_video_manager import ToVideoManager
from ...defaults.defaults_dialog import DefaultsDialog
from ...icons import get_icon_from_resources
from ...constants import video_player_constants


class ColorMapDialog(QDialog):
    def __init__(self, color_map: str):
        super().__init__()
        self.color_map = color_map

        self.color_map_label = QLabel(f"Color Map: {self.color_map}")
        defaults = DefaultsDialog(parent=self, gabor_or_retinotopy='gabor')

        self.min_threshold_input = QSpinBox()
        self.min_threshold_input.setPrefix("Min: ")
        self.min_threshold_input.setValue(defaults.defaults.defaults['COLORMAP_RANGE_MIN'])

        self.max_threshold_input = QSpinBox()
        self.max_threshold_input.setPrefix("Max: ")
        self.max_threshold_input.setValue(defaults.defaults.defaults['COLORMAP_RANGE_MAX'])

        self.accept_button = QPushButton("Accept")
        self.accept_button.clicked.connect(self._accept)

        layout = QGridLayout()
        layout.addWidget(self.color_map_label, 0, 0, 1, 2)
        layout.addWidget(self.min_threshold_input, 1, 0)
        layout.addWidget(self.max_threshold_input, 1, 1)
        layout.addWidget(self.accept_button, 2, 0, 1, 2)
        self.setLayout(layout)

    def _accept(self):
        self.color_map_info = {
            'color_map': self.color_map,
            "min_threshold": self.min_threshold_input.value(),
            "max_threshold": self.max_threshold_input.value(),
        }
        self.accept()


class AnalyzedGaborWidget(QWidget):
    video: VideoDataManager
    window: QWidget
    playback_controls: QDockWidget
    mask_curator_window: MaskCurator

    def __init__(self):
        super().__init__()
        self.setObjectName('Mask Curator')
        self.video_manager = ToVideoManager()

    def init_visualization(self, stack_time_aligned: any):  # nb: kept different from constructor
        # for qt requirements

        to_video, frame_status_file, folder_name = self.video_manager.to_video_manager(
            stack_time_aligned,
            CalciumImaging,
            self
        )

        self.save_directory = to_video
        # they are identical, kept separate for better understanding of the flow

        self.video = VideoDataManager(
            to_video=to_video,
            frame_status_file=frame_status_file
        )

        self.window = self.create_window()

        self.playback_controls = PlaybackControlsWidget(
            video_duration=self.video.stack.duration,
            speed_menu_button=self.video.speed_menu,
        )

        self.top_dock_widget = TopDockWidget()

        self.playback_controls.slider.sliderMoved.connect(self.video.set_video_position)
        self.video.stack.positionChanged.connect(self.playback_controls.slider.setValue)
        self.playback_controls.play_button.clicked.connect(self.video.toggle_playback)
        self.video.frame_status_changed.connect(self.playback_controls.update_status_bar)
        self.top_dock_widget.on_color_map_change.connect(self.change_color_map)

        self.playback_controls.select_frame_button.clicked.connect(self.open_mask_curator)
        self.playback_controls.intensity_analysis_button.clicked.connect(self.open_intensity_analyzer)

        self.video.timer.timeout.connect(self.update_timer_widgets)
        self.video.timer.start(1)

        self.playback_controls.dimensions_label.setText(
            f"Width x Height:\n{self.video.stack.width}x{self.video.stack.height}"
        )

        self.playback_controls.folder_name_label.setText(
            f"File:\n{folder_name}"
        )

    def create_window(self, video_to_splitter=None) -> QWidget:

        if video_to_splitter is None:
            video_to_splitter = self.video.stack.video_widget
        else:
            pass

        window = QWidget()
        layout = QGridLayout()

        main_splitter = QSplitter(Qt.Orientation.Horizontal)

        main_splitter.addWidget(video_to_splitter)

        watershed_splitter = QSplitter(Qt.Orientation.Vertical)
        watershed_splitter.addWidget(self.video.watershed.video_widget)

        main_splitter.addWidget(watershed_splitter)

        layout.addWidget(main_splitter, 0, 0, 1, 2)

        layout.setColumnStretch(0, video_player_constants.STACK_WATERSHED_RATIO)
        layout.setColumnStretch(1, 1)

        window.setLayout(layout)
        return window

    def open_mask_curator(self):

        video_frame_colormap = self._prepare_frame_colormap()

        try:
            self.mask_curator_window = MaskCurator(
                video_frame_colormap=video_frame_colormap,
                retinotopy_or_gabor='gabor',
                save_directory=self.save_directory
            )
            self.mask_curator_window.show()
        except IndexError:  # tuple index out of range, generally risen when the chosen frame has no activation
            # regions that were detected automatically
            QMessageBox.critical(
                        self,
                        "Error",
                        "The chosen frame has not any activations detected. Please choose another one."
                    )

    def open_intensity_analyzer(self):
        pass
        # video_frame: QImage
        # video_frame_colormap: QImage
        # video_frame, video_frame_colormap = self._prepare_frame_colormap(
        #     return_both=True,
        #     capture_watershed=False
        # )
        #
        # self.intensity_analyzer_window: object = IntensityAnalyzer(
        #     stack_time_aligned=np.load(os.path.join(self.save_directory, 'stack_time_aligned.npy')),
        #     video_frame=video_frame,
        #     video_frame_colormap=video_frame_colormap
        # )
        #
        # self.intensity_analyzer_window.show()

    def update_timer_widgets(self):
        time: dict[str, np.float32] = self.video.calculate_current_time()
        self.playback_controls.frame_label.setText(f"Frame: {self.video.calculate_current_frame():04d}")
        self.playback_controls.timer_label.setText(
            f"{time['minutes']:02d}:{time['seconds']:02d}:{time['milliseconds']:03d}"
        )

    def change_color_map(self, color_map: str):
        self.video.pause()
        dialog = ColorMapDialog(color_map)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._change_color_map(dialog.color_map_info)
            self.color_map_player.video_widget.show()

    def _change_color_map(self, color_map_info: dict):
        color_map_video = self.video.change_color_map(color_map_info)

        self.color_map_player = ColorMapPlayer(
            color_map_video,
            self.video.stack,
            player_title=color_map_info["color_map"],
        )
        self.color_map_player.video_widget.setWindowFlags(
            self.color_map_player.video_widget.windowFlags() | Qt.WindowType.WindowStaysOnTopHint
        )
        self.playback_controls.slider.sliderMoved.connect(self.color_map_player.set_video_position)
        self.color_map_player.positionChanged.connect(self.playback_controls.slider.setValue)
        self.playback_controls.play_button.clicked.connect(self.color_map_player.toggle_playback)

    def _prepare_frame_colormap(
            self,
            return_both: bool = False,
            capture_watershed: bool = True
    ):

        """
        Used in the class to capture the current frame and get compute the colormap.
        Used for accessing to mask curation and intensity analysis.
        """

        video_frame, current_frame = self.video.capture_current_frame(capture_watershed=capture_watershed)
        if hasattr(self, 'color_map_player'):
            pass
        else:
            defaults = DefaultsDialog(parent=self, gabor_or_retinotopy='gabor')
            default_colormap: dict = {
                'color_map': 'COLORMAP_PARULA',
                'min_threshold': defaults.defaults.defaults['COLORMAP_RANGE_MIN'],
                'max_threshold': defaults.defaults.defaults['COLORMAP_RANGE_MAX']
            }
            self._change_color_map(default_colormap)
        video_frame_colormap = self.color_map_player.capture_current_frame(current_frame)
        if return_both:
            return video_frame, video_frame_colormap
        else:
            return video_frame_colormap


class MenuButton(QPushButton):
    def __init__(self, parent, menu):
        super().__init__(parent)
        self.setIcon(
            get_icon_from_resources('gui.icons', 'reproduction_speed_icon.png')
        )
        self.setText("Play Speed")

        self.setMenu(menu)

    def mousePressEvent(self, event: QMouseEvent):
        if self.menu():
            self.menu().exec(self.mapToGlobal(event.pos()))
        super().mousePressEvent(event)


class PlaybackControlsWidget(QDockWidget):
    def __init__(
            self,
            video_duration:  int,
            speed_menu_button: QMenu
    ):
        super().__init__("Playback Controls")

        self.setAllowedAreas(Qt.DockWidgetArea.BottomDockWidgetArea)

        self.setFloating(False)

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMaximum(video_duration)
        self.slider.setObjectName('Time Slider')
        self.slider.setTickPosition(QSlider.TickPosition.TicksBelow)

        self.play_button = QPushButton()
        self.play_button.setIcon(
            get_icon_from_resources('gui.icons', 'play_pause_icon.png')
        )

        self.select_frame_button = QPushButton()
        self.select_frame_button.setIcon(
            get_icon_from_resources('gui.icons', 'select_frame_icon.png')
        )
        self.select_frame_button.setText("Select Frame")

        self.intensity_analysis_button = QPushButton()
        self.intensity_analysis_button.setIcon(
            get_icon_from_resources('gui.icons', 'intensity_icon.png')
        )
        self.intensity_analysis_button.setText("Intensity Analysis")

        # self.select_speed_button = MenuButton(self, menu=speed_menu_button)
        # not working and generally unused, removed

        self.timer_label = QLabel("00:00:000")

        self.frame_label = QLabel("Frame: 0")

        self.dimensions_label = QLabel("Dimensions: 0x0")
        self.dimensions_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.folder_name_label = QLabel("File: N.A.")
        self.folder_name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.status_bar = QLabel("Baseline")
        self.status_bar.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._set_layout()

    def _set_layout(self):
        window = QWidget()

        layout = QGridLayout()

        layout.addWidget(self.frame_label, 0, 0, 1, 1)
        layout.addWidget(self.dimensions_label, 0, 1, 1, 1)
        layout.addWidget(self.folder_name_label, 0, 2, 1, 1)
        layout.addWidget(self.status_bar, 0, 3, 1, 3)

        layout.addWidget(self.play_button, 1, 0)
        layout.addWidget(self.select_frame_button, 1, 1)
        layout.addWidget(self.intensity_analysis_button, 1, 2)
        layout.addWidget(self.timer_label, 1, 3)
        layout.addWidget(self.slider, 1, 4)

        window.setLayout(layout)

        self.setWidget(window)

    def update_status_bar(self, status):
        if status == 0:
            self.status_bar.setText("Baseline")
            self.status_bar.setStyleSheet("QLabel { background-color : green; color : white; }")
        elif status == 1:
            self.status_bar.setText("Stimulus On")
            self.status_bar.setStyleSheet("QLabel { background-color : red; color : white; }")
