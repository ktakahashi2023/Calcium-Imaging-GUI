import cv2
import numpy as np
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QFont, QImage
from PyQt6.QtMultimedia import QMediaPlayer
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtWidgets import QGridLayout, QLabel, QWidget
from pandas._typing import npt

from gui.constants import video_player_constants
from .utils import PlayersMixin


class StackTimeAlignedPlayer(QMediaPlayer, PlayersMixin):
    """
    A media player class for playing stack time-aligned videos.

    Attributes
    ----------
    filename : str
        Path to the video file.
    video_widget : QWidget
        The widget containing the video player and label.
    frame_rate : np.uint32
        Frame rate of the video.
    width : np.uint32
        Width of the video in pixels.
    height : np.uint32
        Height of the video in pixels.

    Methods
    -------
    __init__(filename: str)
        Initializes the media player with the given video file.
    _get_video_metadata() -> tuple[np.uint32, np.uint32, np.uint32]
        Retrieves metadata (frame rate, width, height) of the video.
    """

    def __init__(self, filename: str):
        """
        Initializes the StackTimeAlignedPlayer instance.

        Parameters
        ----------
        filename : str
            The path to the video file to be played.
        """
        super().__init__()

        self.filename: str = filename

        self.setSource(QUrl.fromLocalFile(filename))

        video_output_widget: QVideoWidget = QVideoWidget()

        self.setVideoOutput(video_output_widget)

        self.video_widget: QWidget = QWidget()

        self.video_widget.setLayout(
            self.create_video_layout(video_output_widget, 'Averaged Stack', 20)
        )

        self.setPlaybackRate(video_player_constants.PLAYBACKRATE)

        self.frame_rate, self.duration, self.width, self.height = self._get_video_metadata(filename)


class SweepMapPlayer(QMediaPlayer, PlayersMixin):

    def __init__(self, filename: str):

        super().__init__()

        self.filename: str = filename

        self.setSource(QUrl.fromLocalFile(filename))

        video_output_widget = QVideoWidget()

        self.setVideoOutput(video_output_widget)

        self.video_widget = QWidget()

        self.video_widget.setLayout(
            self.create_video_layout(video_output_widget, 'Stimulus', 15)
        )

        self.setPlaybackRate(video_player_constants.PLAYBACKRATE)


class WatershedPlayer(QMediaPlayer, PlayersMixin):
    """
    A media player class specialized for playing videos with a single watershed component.
    """

    def __init__(self, filename: str, player_title: str):
        """
        Initializes the WatershedPlayer instance.

        Parameters
        ----------
        filename : str
            The path to the video file to be played.
        player_title : str
            The name of the watershed component to be associated with the player.
        """
        super().__init__()

        self.filename: str = filename

        self.setSource(QUrl.fromLocalFile(filename))

        video_output_widget = QVideoWidget()
        self.setVideoOutput(video_output_widget)

        self.video_widget = QWidget()
        self.video_widget.setLayout(
            self.create_video_layout(video_output_widget, player_title, 15)
        )

        self.setPlaybackRate(video_player_constants.PLAYBACKRATE)


class ColorMapPlayer(QMediaPlayer, PlayersMixin):
    def __init__(self, filename: str, stack_player, player_title: str):
        """
        Initializes the ColorMapPlayer instance.

        Parameters:
        ----------
        filename : str
            The path to the video file to be played.
        stack_player : QMediaPlayer
            The reference to the main video player (stack player).
        player_title : str
            The title to be used for the player.
        """
        super().__init__()

        self.filename = filename
        self.stack_player = stack_player

        self.setSource(QUrl.fromLocalFile(filename))

        video_output_widget = QVideoWidget()
        self.setVideoOutput(video_output_widget)

        self.video_widget = QWidget()
        self.video_widget.setLayout(
            self.create_video_layout(video_output_widget, player_title, 15)
        )
        self.video_widget.setMinimumSize(300, 300)

        self.setPlaybackRate(video_player_constants.PLAYBACKRATE)

        self.frame_rate, self.duration, self.width, self.height = self._get_video_metadata(filename)

    def set_video_position(self, position):
        self.setPosition(position)

    def toggle_playback(self):
        if self.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.pause()
        else:
            self.play()

        self.synchronize_with(self.stack_player.position())

    def synchronize_with(self, position):
        """
        Synchronize the position of this player with the stack player.

        Parameters:
        position (int): The position (in milliseconds) to synchronize to.
        """
        self.setPosition(position)

    def capture_current_frame(self, current_frame) -> QImage:

        image = self.process_current_frame(
            self.filename,
            current_frame,
            self.width,
            self.height
        )

        return image
