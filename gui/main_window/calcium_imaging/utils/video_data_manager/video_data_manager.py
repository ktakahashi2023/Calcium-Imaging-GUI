import os
import json
from pathlib import Path

import cv2
import numpy as np

from PyQt6.QtCore import QTimer, pyqtSignal, QObject
from PyQt6.QtGui import QAction, QImage
from PyQt6.QtWidgets import QMenu

from PyQt6.QtMultimedia import QMediaPlayer, QVideoSink

from gui.analyses.mixins.exporting import ExportMixin
from gui.analyses.mixins.watershed import WatershedMixin

from .utils import PlayersMixin
from gui.constants import video_player_constants
from gui.analyses import CalciumImaging
from gui.analyses import RetinotopicMapper
from .players import StackTimeAlignedPlayer, SweepMapPlayer, WatershedPlayer


class VideoDataManager(QObject, ExportMixin, WatershedMixin, PlayersMixin):
    frame_status_changed = pyqtSignal(int)
    color_map_changed = pyqtSignal(str)
    stack_color_map = None

    def __init__(
            self,
            to_video: any,
            frame_status_file: str,
            retinotopic_stimulus: str = None,
    ):
        super().__init__()

        if isinstance(to_video, CalciumImaging) or isinstance(to_video, RetinotopicMapper):
            root, save_path = to_video.export_avi_movie(suppress_open_window=True)
            self.stack_time_aligned = to_video.stack_time_aligned
            self.stack = StackTimeAlignedPlayer(save_path)
            watershed = os.path.join(root, "watershed_active_region.avi")
            self.directory = to_video.directories['save_directory']

        elif isinstance(to_video, str):
            if 'colormap' in to_video:
                self.stack_time_aligned = np.load(os.path.join(Path(to_video).parents[0], "stack_time_aligned.npy"))
                self.stack = StackTimeAlignedPlayer(os.path.join(to_video, "stack_time_aligned_colormap.avi"))
            else:
                self.stack_time_aligned = np.load(os.path.join(to_video, "stack_time_aligned.npy"))
                self.stack = StackTimeAlignedPlayer(os.path.join(to_video, "stack_time_aligned.avi"))
            watershed = os.path.join(to_video, "watershed_active_region.avi")
            self.directory = to_video

        else:
            raise NotImplementedError(f"to_video type {type(to_video)} not supported")

        frame_status = np.load(frame_status_file)
        last_stimon = np.where(frame_status == 1)[0][-1]
        frame_status[last_stimon:] = 2

        self.frame_status = frame_status

        # identification of post-stimulus frames was added here for
        # retrocompatibility with previosuly processed datasets

        self.retinotopic_stimulus = None

        self.watershed = WatershedPlayer(watershed, f"Temptative Mask")

        if retinotopic_stimulus is not None:
            self.retinotopic_stimulus = SweepMapPlayer(retinotopic_stimulus)
        else:
            pass

        self.timer = QTimer()
        self.timer.timeout.connect(self.sync_videos)

        self.speed_menu = self.create_speed_menu()

        self.video_sink = QVideoSink()

    def capture_current_frame(self, capture_watershed: bool = True) -> QImage:
        self.pause()
        current_frame = self.calculate_current_frame()

        if capture_watershed:
            image = self.process_current_frame(
                self.watershed.filename,
                current_frame,
                self.stack.width,
                self.stack.height
            )

        else:
            image = self.process_current_frame(
                self.stack.filename,
                current_frame,
                self.stack.width,
                self.stack.height
            )

        return image, current_frame

    def create_speed_menu(self):
        menu = QMenu('Speed')
        speeds = video_player_constants.REPRODUCTION_SPEEDS

        for speed in speeds:
            action = QAction()
            action.setText(f"{speed}x")
            action.triggered.connect(
                lambda _, s=speed:
                self.set_playback_speed(s)
            )
            menu.addAction(action)

        return menu

    def set_playback_speed(self, speed: float):
        self.stack.setPlaybackRate(speed)
        self.watershed.setPlaybackRate(speed)

        if self.retinotopic_stimulus is not None:
            self.retinotopic_stimulus.setPlaybackRate(speed)

    def play(self):

        if self.retinotopic_stimulus is not None:
            self.retinotopic_stimulus.play()
            self.stack.play()
            self.watershed.play()
        else:
            self.stack.play()
            self.watershed.play()
        # redundant to avoid minimal but yet significant delay
        # associated with the evaluation of the if-statement which
        # caused a visible offset at visualization

        current_frame = self.calculate_current_frame()
        if current_frame < len(self.frame_status):
            self.frame_status_changed.emit(self.frame_status[current_frame])

    def pause(self):
        self.stack.pause()
        self.watershed.pause()

        if self.retinotopic_stimulus is not None:
            self.retinotopic_stimulus.pause()

        current_frame = self.calculate_current_frame()
        if current_frame < len(self.frame_status):
            self.frame_status_changed.emit(self.frame_status[current_frame])

    def sync_videos(self):
        current_position = self.stack.position()

        self.watershed.setPosition(current_position)

        if self.retinotopic_stimulus is not None:
            self.retinotopic_stimulus.setPosition(current_position)

        current_frame = self.calculate_current_frame()
        if current_frame < len(self.frame_status):
            self.frame_status_changed.emit(self.frame_status[current_frame])

    def set_video_position(self, slider_position):
        self.stack.setPosition(slider_position)

        self.watershed.setPosition(slider_position)

        if self.retinotopic_stimulus is not None:
            self.retinotopic_stimulus.setPosition(slider_position)

        current_frame = self.calculate_current_frame()
        if current_frame < len(self.frame_status):
            self.frame_status_changed.emit(self.frame_status[current_frame])

    def calculate_current_frame(self) -> np.int32:
        frame_number: float = (self.stack.position() / 1000) * self.stack.frame_rate
        return np.int32(np.round(frame_number, 0))

    def calculate_current_time(self) -> dict[str, np.float32]:

        position = self.stack.position()
        milliseconds: np.float32 = np.int32(position % 1000)
        seconds: np.float32 = np.int32((position // 1000) % 60)
        minutes: np.float32 = np.int32((position // (1000 * 60)) % 60)

        return dict(milliseconds=milliseconds, seconds=seconds, minutes=minutes)

    def toggle_playback(self):
        if self.stack.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.pause()
            self.sync_videos()

        else:
            self.sync_videos()
            self.play()

    def change_color_map(self, color_map_info: dict):
        color_map = color_map_info['color_map']
        min_threshold = color_map_info['min_threshold']
        max_threshold = color_map_info['max_threshold']

        video = self.stack_time_aligned.copy() * 10 ** 4

        video[video < min_threshold] = min_threshold
        video[video > max_threshold] = max_threshold

        norm = cv2.normalize(
            video,
            None,
            alpha=0,
            beta=255,
            norm_type=cv2.NORM_MINMAX,
            dtype=cv2.CV_8UC1
        )

        bar = np.linspace(255, 0, norm.shape[1], dtype=np.uint8).reshape(-1, 1)
        bar = cv2.applyColorMap(bar, eval(f"cv2.{color_map}"))

        width = np.int32(np.ceil(norm.shape[1] * 0.07))
        height = np.int32(np.ceil(norm.shape[2] * 0.15))
        bar = cv2.resize(bar, (width, height))
        bar[:1, :, :] = 0
        bar[-1:, :, :] = 0
        bar[:, :1, :] = 0
        bar[:, -1:, :] = 0

        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.25
        thickness = 1
        color = (0, 0, 0)

        cv2.putText(bar, "1", (width // 4, 10), font, font_scale, color, thickness, cv2.LINE_AA)
        cv2.putText(bar, "0", (width // 4, height - 5), font, font_scale, color, thickness, cv2.LINE_AA)

        file_name = os.path.join(self.directory, f'stack_time_aligned_{color_map.lower()}.avi')

        fourcc = cv2.VideoWriter_fourcc(*'XVID')
        out = cv2.VideoWriter(
            file_name,
            fourcc,
            self.stack.frame_rate,
            (video.shape[2], video.shape[1])
        )

        frames_to_exp = np.empty([norm.shape[0], norm.shape[1], norm.shape[2], 3])
        for idx, frame in enumerate(norm):

            color_frame = cv2.applyColorMap(
                frame,
                eval(f"cv2.{color_map}")
            )
            color_frame[5:height+5, 5:width+5] = bar

            frames_to_exp[idx, :, :, :] = color_frame

            out.write(color_frame)

        out.release()

        to_json = dict(
            colormap=color_map,
            min_threshold=min_threshold,
            max_threshold=max_threshold,
        )

        json_filename = os.path.join(self.directory, f'{color_map.lower()}_{min_threshold}_{max_threshold}.json')

        with open(json_filename, 'w') as f:
            f.write(json.dumps(to_json))

        self.stack_color_map = video

        return file_name
