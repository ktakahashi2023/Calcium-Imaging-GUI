import ast
import os

import numpy as np

import pandas as pd
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import (
    QSplitter,
    QDockWidget,
    QSlider,
    QWidget,
    QLabel,
    QGridLayout,
    QPushButton, QMessageBox
)

from gui.analyses import RetinotopicMapper
from .utils.mask_curator import MaskCurator

from .utils.video_data_manager import VideoDataManager
from .utils.video_data_manager.players import ColorMapPlayer
from .utils.video_data_manager.to_video_manager import ToVideoManager

from ...defaults.defaults_dialog import DefaultsDialog

from ...icons import get_icon_from_resources

from .utils.progress_dialog import AnalysisProgressDialog


class PlaybackControlsWidget(QDockWidget):

    def __init__(self, video_duration:  int):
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

        self.mask_curator_button = QPushButton()
        self.mask_curator_button.setIcon(
            get_icon_from_resources('gui.icons', 'mask_curator_icon.jpg')
        )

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
        layout.addWidget(self.mask_curator_button, 1, 1)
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

        progress_dialog = AnalysisProgressDialog(
            self,
            window_title='Analyzed Retinotopy',
            bar_title='Opening retinotopy session'
        )
        current_step = 0
        total_steps = 7

        to_video, frame_status_file, folder_name = self.video_manager.to_video_manager(
            stack_time_aligned,
            RetinotopicMapper,
            self
        )

        current_step += 1
        progress_dialog.update_progress(current_step=current_step, total_steps=total_steps)

        self.save_directory: str = to_video

        self.video: VideoDataManager = VideoDataManager(
            to_video=to_video,
            frame_status_file=frame_status_file,
            retinotopic_stimulus=os.path.join(to_video, 'retinotopic_stimulus.avi')
        )

        current_step += 1
        progress_dialog.update_progress(current_step=current_step, total_steps=total_steps)

        defaults = DefaultsDialog(parent=self, gabor_or_retinotopy='retinotopy')

        defaults = defaults.defaults.defaults
        # lol I know but it keeps the data
        # structure consistent across the program

        color_map_info = {
                'color_map': 'COLORMAP_PARULA',
                'min_threshold': defaults['COLORMAP_RANGE_MIN'],
                'max_threshold': defaults['COLORMAP_RANGE_MAX']
        }

        current_step += 1
        progress_dialog.update_progress(current_step=current_step, total_steps=total_steps)

        color_map_video = self.video.change_color_map(color_map_info)

        current_step += 1
        progress_dialog.update_progress(current_step=current_step, total_steps=total_steps)

        self.color_map_player = ColorMapPlayer(
            color_map_video,
            self.video.stack,
            player_title=
            f"Colormap Parula, min: {defaults['COLORMAP_RANGE_MIN']}, max: {defaults['COLORMAP_RANGE_MAX']}"
        )

        current_step += 1
        progress_dialog.update_progress(current_step=current_step, total_steps=total_steps)

        self.window: QWidget = self.create_window()

        self.playback_controls: QWidget = PlaybackControlsWidget(video_duration=self.video.stack.dur)

        self.playback_controls.slider.sliderMoved.connect(self.video.set_video_position)
        self.video.stack.positionChanged.connect(self.playback_controls.slider.setValue)
        self.playback_controls.play_button.clicked.connect(self.video.toggle_playback)

        self.playback_controls.slider.sliderMoved.connect(self.color_map_player.set_video_position)
        self.color_map_player.positionChanged.connect(self.playback_controls.slider.setValue)
        self.playback_controls.play_button.clicked.connect(self.color_map_player.toggle_playback)

        self.playback_controls.mask_curator_button.clicked.connect(self.open_mask_curator)

        self.video.timer.timeout.connect(self.update_timer_widgets)
        self.video.timer.start(1)

        current_step += 1
        progress_dialog.update_progress(current_step=current_step, total_steps=total_steps)

        self.playback_controls.dimensions_label.setText(
            f"Width x Height:\n{self.video.stack.width}x{self.video.stack.height}"
        )
        self.playback_controls.folder_name_label.setText(
            f"File:\n{folder_name}"
        )

        current_step += 1
        progress_dialog.update_progress(current_step=current_step, total_steps=total_steps)

        progress_dialog.close()

    def create_window(self) -> QWidget:
        window = QWidget()
        layout = QGridLayout()

        main_splitter = QSplitter(Qt.Orientation.Horizontal)

        left_splitter = QSplitter(Qt.Orientation.Vertical)
        left_splitter.addWidget(self.video.stack.video_widget)
        left_splitter.addWidget(self.color_map_player.video_widget)
        main_splitter.addWidget(left_splitter)

        right_splitter = QSplitter(Qt.Orientation.Vertical)
        right_splitter.addWidget(self.video.retinotopic_stimulus.video_widget)
        # right_splitter.addWidget(self.video.watershed.video_widget)
        main_splitter.addWidget(right_splitter)

        layout.addWidget(main_splitter, 0, 0, 1, 2)

        layout.setColumnStretch(0, 1)
        # layout.setColumnStretch(1, 1)

        window.setLayout(layout)
        return window

    def update_timer_widgets(self):
        time: dict[str, np.float32] = self.video.calculate_current_time()
        self.playback_controls.frame_label.setText(f"Frame: {self.video.calculate_current_frame():04d}")
        self.playback_controls.timer_label.setText(
            f"{time['minutes']:02d}:{time['seconds']:02d}:{time['milliseconds']:03d}"
        )

    def open_mask_curator(self):
        sign_map = QImage(os.path.join(self.save_directory, 'sign_map.jpg'))

        try:
            self.mask_curator_window = MaskCurator(
                video_frame_colormap=sign_map,
                retinotopy_or_gabor='retinotopy',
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

    @staticmethod
    def _prepare_stim_gen(path_exp: str, path_dirs: str) -> tuple[dict, dict]:
        def convert(value):
            try:
                if isinstance(value, str) and (value.startswith('{') or value.startswith('[')):
                    return ast.literal_eval(value)
                else:
                    return value
            except (ValueError, SyntaxError):
                return value
        pars = pd.read_csv(path_exp).transpose()
        pars = pars.to_dict()[0]

        dirs = pd.read_csv(path_dirs)

        for column in dirs.columns:
            dirs[column] = dirs[column].apply(convert)

        dirs = dirs.transpose()
        dirs = dirs.to_dict()[0]
        
        return pars, dirs
