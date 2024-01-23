import cv2
import numpy as np
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QImage
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtWidgets import QGridLayout, QLabel
from pandas._typing import npt


class PlayersMixin:
    @staticmethod
    def _get_video_metadata(filename) -> tuple[np.uint32, np.float32, np.uint32, np.uint32]:
        """
        Retrieves and returns the frame rate, width, and height of the video.

        Returns
        -------
        tuple[np.uint32, np.uint32, np.uint32]
            A tuple containing the frame rate, width, and height of the video.
        """
        video = cv2.VideoCapture(filename)
        fps = np.uint32(video.get(cv2.CAP_PROP_FPS))
        frame_count = np.uint32(video.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = np.uint32(frame_count / fps) * 1000

        width = np.uint32(video.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = np.uint32(video.get(cv2.CAP_PROP_FRAME_HEIGHT))

        video.release()
        return fps, duration, width, height

    @staticmethod
    def create_video_layout(
            video_output_widget: QVideoWidget,
            label_text: str,
            label_pixel_size: int
    ) -> QGridLayout:
        """
        Creates a grid layout with a label and a video output widget.

        Parameters
        ----------
        video_output_widget : QVideoWidget
            A widget for video output.
        label_text : str
            Text to be displayed in the label.
        label_pixel_size : int
            Pixel size for the label's font.

        Returns
        -------
        QGridLayout
            A layout with the label and video widget arranged in a grid.
        """
        layout = QGridLayout()

        label = QLabel(label_text)
        font = QFont()
        font.setBold(True)
        font.setPixelSize(label_pixel_size)
        label.setFont(font)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(label)
        layout.addWidget(video_output_widget)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setRowStretch(0, 1)
        layout.setRowStretch(1, 40)
        return layout

    @staticmethod
    def process_current_frame(filename, current_frame, width, height):
        cap: cv2.VideoCapture = cv2.VideoCapture(filename)
        cap.set(cv2.CAP_PROP_POS_FRAMES, current_frame)

        frame: npt.NDArray
        _, frame = cap.read()
        cap.release()

        frame: npt.NDArray = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        bytes_per_line = 3 * width
        image = QImage(
            frame.data,
            width,
            height,
            bytes_per_line,
            QImage.Format.Format_RGB888
        )
        return image
