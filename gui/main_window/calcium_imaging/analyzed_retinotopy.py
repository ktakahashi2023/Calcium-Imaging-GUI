import os

import numpy as np

import pandas as pd
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QMouseEvent, QPixmap
from PyQt6.QtWidgets import (
    QSplitter,
    QDockWidget,
    QMenu,
    QSlider,
    QWidget,
    QLabel,
    QGridLayout,
    QPushButton
)

from gui.analyses import RetinotopicMapper

from .utils.video_data_manager import to_video_manager
from .utils.video_data_manager import VideoDataManager
from .utils.video_data_manager.players import ColorMapPlayer
from .utils.video_data_manager.to_video_manager import ToVideoManager

from ...defaults.defaults_dialog import DefaultsDialog

from ...icons import get_icon_from_resources
from ...constants import video_player_constants


class PngHandler(QLabel):
    def __init__(self, image_path: str):
        super().__init__()
        pixmap = QPixmap(image_path)

        self.setPixmap(pixmap)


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

        self.select_speed_button = MenuButton(self, menu=speed_menu_button)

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

        layout.addWidget(self.play_button, 1, 0)
        layout.addWidget(self.select_speed_button, 1, 1)
        layout.addWidget(self.timer_label, 1, 2)
        layout.addWidget(self.slider, 1, 3)
        layout.addWidget(self.slider, 1, 4)

        layout.addWidget(self.frame_label, 0, 0, 1, 1)
        layout.addWidget(self.dimensions_label, 0, 1, 1, 1)

        window.setLayout(layout)

        self.setWidget(window)


class AnalyzedRetinotopyWidget(QWidget):
    video: VideoDataManager
    window: QWidget
    playback_controls: QDockWidget
    retinotopic_info: pd.DataFrame
    color_map_player: ColorMapPlayer

    def __init__(self):
        super().__init__()
        self.video_manager = ToVideoManager()

    def init_visualization(self, stack_time_aligned: any):

        to_video, frame_status_file, folder_name = self.video_manager.to_video_manager(
            stack_time_aligned,
            RetinotopicMapper,
            self
        )

        self.video: VideoDataManager = VideoDataManager(
            to_video=to_video,
            frame_status_file=frame_status_file,
            retinotopic_stimulus=os.path.join(to_video, 'retinotopic_stimulus.avi')
        )

        defaults = DefaultsDialog(parent=self, gabor_or_retinotopy='retinotopy')

        defaults = defaults.defaults.defaults
        # lol I know but it keeps the data
        # structure consistent across the program

        color_map_info = {
                'color_map': 'COLORMAP_PARULA',
                'min_threshold': defaults['COLORMAP_RANGE_MIN'],
                'max_threshold': defaults['COLORMAP_RANGE_MAX']
        }

        color_map_video = self.video.change_color_map(color_map_info)

        self.color_map_player = ColorMapPlayer(
            color_map_video,
            self.video.stack,
            player_title=
            f"Colormap Parula, min: {defaults['COLORMAP_RANGE_MIN']}, max: {defaults['COLORMAP_RANGE_MAX']}"
        )

        # self.sign_map = PngHandler(sign_map)

        self.window: QWidget = self.create_window()

        self.playback_controls: QWidget = PlaybackControlsWidget(
            video_duration=self.video.stack.duration,
            speed_menu_button=self.video.speed_menu,
        )

        self.playback_controls.slider.sliderMoved.connect(self.video.set_video_position)
        self.video.stack.positionChanged.connect(self.playback_controls.slider.setValue)
        self.playback_controls.play_button.clicked.connect(self.video.toggle_playback)

        self.playback_controls.slider.sliderMoved.connect(self.color_map_player.set_video_position)
        self.color_map_player.positionChanged.connect(self.playback_controls.slider.setValue)
        self.playback_controls.play_button.clicked.connect(self.color_map_player.toggle_playback)

        self.video.timer.timeout.connect(self.update_timer_widgets)
        self.video.timer.start(1)

        self.playback_controls.dimensions_label.setText(
            f"Width x Height:\n{self.video.stack.width}x{self.video.stack.height}"
        )
        self.playback_controls.folder_name_label.setText(
            f"File:\n{folder_name}"
        )

    def create_window(self) -> QWidget:
        window = QWidget()
        layout = QGridLayout()

        main_splitter = QSplitter(Qt.Orientation.Horizontal)

        main_splitter.addWidget(self.video.stack.video_widget)

        second_splitter = QSplitter(Qt.Orientation.Vertical)
        second_splitter.addWidget(self.video.retinotopic_stimulus.video_widget)
        second_splitter.addWidget(self.color_map_player.video_widget)
        second_splitter.addWidget(self.video.watershed.video_widget)

        main_splitter.addWidget(second_splitter)

        layout.addWidget(main_splitter, 0, 0, 1, 2)

        layout.setColumnStretch(0, video_player_constants.STACK_WATERSHED_RATIO)
        layout.setColumnStretch(1, 1)

        window.setLayout(layout)
        return window

    def update_timer_widgets(self):
        time: dict[str, np.float32] = self.video.calculate_current_time()
        self.playback_controls.frame_label.setText(f"Frame: {self.video.calculate_current_frame():04d}")
        self.playback_controls.timer_label.setText(
            f"{time['minutes']:02d}:{time['seconds']:02d}:{time['milliseconds']:03d}"
        )


# retino_img = QImage(os.path.join(retinotopic_mask_path, 'save_directory', 'retinotopic_map.jpg'))
#
# if retino_img.format() != QImage.Format.Format_RGB32:
#     retino_img = retino_img.convertToFormat(QImage.Format.Format_RGB32)
#
# self.mask = MaskCurator(
#     video_frame_colormap=retino_img,
#     retinotopy_or_gabor='retinotopy',
#     save_directory=os.path.join(retinotopic_mask_path, 'save_directory')
# )
#
# self.mask.show()