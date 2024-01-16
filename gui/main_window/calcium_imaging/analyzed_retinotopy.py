import os

import yaml
import numpy as np
import numpy.typing as npt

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
from retinotopic_mapping_acquisition.src.stim.bar_mapping.WarpedVisualStim.MonitorSetup import Indicator
from retinotopic_mapping_acquisition.src.stim.bar_mapping.WarpedVisualStim.StimulusRoutines import KSstim

from .utils.video_data_manager import to_video_manager
from .utils.video_data_manager import VideoDataManager
from .utils.warped_visual_stim.MonitorSetup import Monitor as WarpedMonitor

from ...icons import get_icon_from_resources
from ...constants import video_player_constants


class PngHandler(QLabel):
    def __init__(self, image_path: str):
        super().__init__()
        pixmap = QPixmap(image_path)

        self.setPixmap(pixmap)


class AnalyzedRetinotopyWidget(QWidget):
    video: VideoDataManager
    window: QWidget
    playback_controls: QDockWidget
    retinotopic_info: pd.DataFrame

    def __init__(self):
        super().__init__()

    def init_visualization(self, stack_time_aligned: any):

        to_video, frame_status_file, folder_name = to_video_manager(stack_time_aligned, RetinotopicMapper, self)

        self.video: VideoDataManager = VideoDataManager(
            to_video=to_video,
            frame_status_file=frame_status_file,
            sweep_map=None  # temporary
        )

        with open(os.path.join(to_video, "retinotopic_info.yaml"), 'r') as file:
            self.retinotopic_info: dict = yaml.safe_load(file)

        self.generate_retinotopic_map()

        # self.sign_map = PngHandler(sign_map)

        self.window: QWidget = self.create_window()

        self.playback_controls: QWidget = PlaybackControlsWidget(
            video_duration=self.video.stack.duration(),
            speed_menu_button=self.video.speed_menu,
        )

        self.playback_controls.slider.sliderMoved.connect(self.video.set_video_position)
        self.video.stack.positionChanged.connect(self.playback_controls.slider.setValue)
        self.playback_controls.play_button.clicked.connect(self.video.toggle_playback)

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
        # second_splitter.addWidget(self.video.sweep_map)
        second_splitter.addWidget(self.video.watershed.video_widget)
        #second_splitter.addWidget(self.sign_map)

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

    def generate_retinotopic_map(self):
        flicker_frame: float =\
            self.retinotopic_info['STIMULUS_TARGET_FRAME_RATE'] / self.retinotopic_info['STIMULUS_FLICKER_FREQUENCY']
        flicker_frame: int = int(np.rint(flicker_frame))

        step_width = self.retinotopic_info['STIMULUS_SPEED'] / self.retinotopic_info['STIMULUS_TARGET_FRAME_RATE']

        monitor = WarpedMonitor(
            dis=self.retinotopic_info['STIMULUS_DISTANCE_FROM_MONITOR'],
            resolution=[self.retinotopic_info['STIMULUS_MONITOR_RESOLUTION_Y'], self.retinotopic_info['STIMULUS_MONITOR_RESOLUTION_X']],
            mon_width_cm=self.retinotopic_info['STIMULUS_MONITOR_WIDTH'],
            mon_height_cm=self.retinotopic_info['STIMULUS_MONITOR_HEIGHT'],
            center_coordinates=(0, 0),
            refresh_rate=self.retinotopic_info['STIMULUS_TARGET_FRAME_RATE'],
            downsample_rate=self.retinotopic_info['STIMULUS_DOWNSAMPLE_RATE'],
        )

        indicator = Indicator(
            monitor=monitor,
            width_cm=1,
            height_cm=1,
            position="northeast",
            is_sync=True,
            freq=1,
        )

        stimuli: list = []
        for direction in self.retinotopic_info['directions']:
            stimulus = KSstim(
                coordinate="degree",
                direction=direction,
                monitor=monitor,
                indicator=indicator,
                pregap_dur=0,
                postgap_dur=0,
                square_size=self.retinotopic_info['STIMULUS_BAR_SQUARE_SIZE'],
                sweep_width=self.retinotopic_info['STIMULUS_BAR_SHORT_EDGE'],
                flicker_frame=flicker_frame,
                step_width=step_width,
            ).generate_movie()
            stimuli.append(stimulus)

        stimuli: npt.NDarray = np.concatenate(list(map(lambda x: x[0], stimuli)), axis=0)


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
