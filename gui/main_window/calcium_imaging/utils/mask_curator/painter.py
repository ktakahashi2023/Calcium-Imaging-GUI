import copy
import json
from datetime import datetime
from itertools import chain
from pathlib import PurePath

import plotly.graph_objects as go
import numpy as np
import cv2
import numpy.typing as npt
from flatbuffers.builder import np
import os
from PyQt6.QtCore import Qt, QRect, QPoint, pyqtSignal
from PyQt6.QtGui import QImage, QPainter, QPen, QBrush, QPixmap, QPolygon, QColor
from PyQt6.QtWidgets import QWidget, QFileDialog, QMessageBox

from ..progress_dialog import AnalysisProgressDialog
from .anatomy_image_handler import AnatomyProjectionHandler


class MaskPainter(QWidget, AnatomyProjectionHandler):
    drawing_history_signal = pyqtSignal(list)

    def __init__(
            self,
            parent,
            video_frame_colormap: QImage | None,
            save_directory: str,
            process_type:  bool,
            drawing_history: None | list
    ):
        super().__init__(parent)

        self.setObjectName("mask_painter")

        self.save_directory: str = save_directory

        self.colormap: QImage = self._import_video_frame(video_frame_colormap)
        self.colormap_original: QImage = self.colormap.copy()

        self.contours: list[tuple] | list = []  # it is a list only when empty
        self.contours_original: list[tuple] = copy.deepcopy(self.contours)

        self.drawn_pixels_coord: list = []  # (self.contours +- drawn)

        self.drawing_history: None | list = drawing_history

        self.background: QImage = self.colormap

        self.pen_size = 1
        self.pen_color = Qt.GlobalColor.red
        self.eraser_color = Qt.GlobalColor.transparent

        self._previous_color = None

        self.contour_color = Qt.GlobalColor.red
        self.mask_color = Qt.GlobalColor.red

        self.eraser_mode = False

        self.drawing: bool = False

        if process_type == 'intensity':
            self.process_type = 'gabor'  # the logic is the same as gabor type. data handling changes
            self.intensity = True
        else:
            if process_type == 'gabor':
                self.process_type = 'gabor'
                self.mask_save_name = os.path.join(save_directory, 'gabor_mask.png')
            elif process_type == 'retinotopy':
                self.process_type = 'retinotopy'
                self.mask_save_name = os.path.join(save_directory, 'retinotopy_mask.png')

        self.generate_starting_painter()

    def generate_starting_painter(
            self,
            background: QImage | None = None,
            add_previously_drawn_points: bool = False,
            draw_history: bool = False
    ):

        if background is None:
            background = self.background
        else:
            pass

        painter = QPainter(background)
        pen = QPen(self.contour_color, 2)
        painter.setPen(pen)

        self._draw_mask_outline(self.contours, painter)

        if add_previously_drawn_points:
            if draw_history:
                coords = self._prepare_coordinates_to_drawing(list(chain.from_iterable(self.drawing_history)))
            else:
                coords = self._prepare_coordinates_to_drawing(self.drawn_pixels_coord)
            for coord in coords:
                self._draw_mask_outline(
                    coord,
                    painter
                )

        self.painter = painter

        self.painter.setPen(QPen(self.pen_color, self.pen_size))
        self.painter.setBrush(QBrush(self.pen_color))

        self.update()
        return self.painter

    def draw_history(self):

        drawing_history: list = list(chain.from_iterable(copy.deepcopy(self.drawing_history)))

        for count, (x, y) in enumerate(drawing_history):

            print(count)

            self.background.setPixelColor(x, y, self.mask_color)

        self.update()

    def draw_at_position(self, position):

        x, y = self.convert_to_image_coordinates(position)

        draw_rect = QRect(x, y, self.pen_size, self.pen_size)
        if self.eraser_mode:
                for row_coord in range(x, x+self.pen_size):
                    for col_coord in range(y, y+self.pen_size):
                       color = self.colormap_original.pixelColor(row_coord, col_coord)
                       self.painter.setPen(QPen(color))
                       self.painter.drawPoint(row_coord, col_coord)
        else:
            self.painter.setPen(QPen(self.pen_color, self.pen_size, Qt.PenStyle.SolidLine))
            self.painter.setBrush(QBrush(self.pen_color))
            self.painter.drawRect(draw_rect)
            self.drawn_pixels_coord.append((x, y))

    def convert_to_image_coordinates(self, position):
        widget_x, widget_y = position.x(), position.y()

        scale_x = self.colormap.width() / self.width()
        scale_y = self.colormap.height() / self.height()

        image_x = int(widget_x * scale_x)
        image_y = int(widget_y * scale_y)

        return image_x, image_y

    def anatomy_projection(self, file_name):

        background_pixmap = self.import_anatomical_image(file_name)

        msg_box = QMessageBox()
        msg_box.setWindowTitle("Choose what to superimpose")
        msg_box.setText("Select:")
        msg_box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        msg_box.button(QMessageBox.StandardButton.No).setText("Last drawn")
        msg_box.button(QMessageBox.StandardButton.Yes).setText("All (history)")

        response = msg_box.exec()

        if response == QMessageBox.StandardButton.Yes:
            draw_history = True
        else:
            draw_history = False

        self.generate_starting_painter(background_pixmap, add_previously_drawn_points=True, draw_history=draw_history)
        self.background = background_pixmap.toImage()

        self.update()

    def toggle_pen_eraser(self):
        self.eraser_mode = not self.eraser_mode

    def reset_original_image(self):
        if self.painter:
            self.painter.end()
        self.background = self.colormap_original.copy()
        self.contours = self.contours_original
        self.drawn_pixels_coord: list[tuple[int]] = []
        self.generate_starting_painter(background=self.background)

    def save_image(self, file_format):
        file_name = QFileDialog.getSaveFileName(
            self, "Save Image", "", f"{file_format} files (*.{file_format})")[0]

        self.background.save(file_name, file_format)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawImage(self.rect(), self.background)

    def mousePressEvent(self, event):
        self.start_drawing(event.position())

    def mouseMoveEvent(self, event):
        self.continue_drawing(event.position())

    def start_drawing(self, position):
        self.painter.begin(self.background)
        self.draw_at_position(position)

    def continue_drawing(self, position):
        self.draw_at_position(position)
        self.update()

    def change_pen_size(self, value):
        self.painter.set_pen_size(value)

    def set_pen_size(self, size):
        self.pen_size = size

    def set_contour_color(self, color):
        self.contour_color = color

    def set_mask_color(self, color):
        self._previous_color = self.mask_color
        self.mask_color = color

    def generate_mask(self):

        if self.background.isNull():
            return None

        if not self.drawn_pixels_coord:
            return None

        outline_save_name = PurePath(self.mask_save_name).parent.joinpath('outline_gabor_mask.png')

        if os.path.exists(outline_save_name):
            current_time = datetime.now().strftime("%Y%m%d_%H%M%S")
            outline_save_name = os.path.join(PurePath(outline_save_name).parent, f"{PurePath(outline_save_name).stem}_{current_time}.png")
        else:
            pass

        self.background.save(str(outline_save_name), 'png')

        if isinstance(self.drawing_history, list):  # processing unfragmented files, self.drawing_history is not
            # retained for multiple gabor area drawing
            history = copy.deepcopy(self.drawn_pixels_coord)
            self.drawing_history_signal.emit(history)
        else:
            pass

        polygon = QPolygon([QPoint(x, y) for x, y in self.drawn_pixels_coord])

        progress_dialog = AnalysisProgressDialog(self, "Creating Mask and saving outline")

        width_range: list = list(range(self.background.width()))
        height_range: list = list(range(self.background.height()))

        total_files: int = len(width_range) * len(height_range)
        count: int = 1
        for x in width_range:
            for y in height_range:
                point = QPoint(x, y)

                progress_dialog.update_progress(count, total_files)

                count += 1

                if polygon.containsPoint(point, Qt.FillRule.WindingFill):
                    if self.process_type == 'retinotopy':
                        self.background.setPixelColor(x, y, self.mask_color)
                    else:  # gabor
                        self.background.setPixelColor(x, y, Qt.GlobalColor.black)
                else:
                    if self.process_type == 'retinotopy':
                        self.background.setPixelColor(x, y, Qt.GlobalColor.black)
                    else: # gabor
                        self.background.setPixelColor(x, y, self.mask_color)

        self.update()

    def accept_mask(self):

        progress_dialog = AnalysisProgressDialog(self, "Accepting mask")

        total_steps = 4

        mask_save_name = self.mask_save_name

        progress_dialog.update_progress(1, total_steps)

        if os.path.exists(mask_save_name):
            current_time = datetime.now().strftime("%Y%m%d_%H%M%S")
            mask_save_name = os.path.join(PurePath(mask_save_name).parent, f"{PurePath(mask_save_name).stem}_{current_time}.png")
        else:
            pass

        progress_dialog.update_progress(2, total_steps)

        self.background.save(mask_save_name, 'png')

        progress_dialog.update_progress(3, total_steps)

        binarized_savename = f"{mask_save_name.replace(r'.png', '')}_binarized.png"

        binarized = self._binarized_mask_generator(self.background.copy(), retinotopy_or_gabor=self.process_type)
        binarized.save(binarized_savename, 'png')

        progress_dialog.update_progress(4, total_steps)

    def accept_intensity_area(self):

        video = np.load(os.path.join(self.save_directory, 'stack_time_aligned.npy')) * 10 ** 4

        file_name, _ = QFileDialog.getOpenFileName(self, "Select Image", self.save_directory, "*.json")

        if file_name:
            with open(file_name, 'rb') as f:
                info = json.load(f)

            min_threshold = info['min_threshold']
            max_threshold = info['max_threshold']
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

            pixel_coords = np.array(self.drawn_pixels_coord)
            diff = np.diff(pixel_coords, axis=0)
            pos = np.where(np.abs(diff[:, 0])>10)[0]

            pixels_to_plot = np.empty([pos.size, 2], dtype=np.int32)
            for count, idx in enumerate(pos):
                if count == 0:
                    pixel_coord = pixel_coords[0: idx, :]
                else:
                    pixel_coord = pixel_coords[pos[count-1]: idx, :]

                x: list = np.int32(np.mean(pixel_coord[:, 0]))
                y: list = np.int32(np.mean(pixel_coord[:, 1]))
                pixels_to_plot[count, :] = x, y

            stimon_info: npt.NDArray = np.load(os.path.join(self.save_directory, 'stimon_info.npy'))
            stimon_info = np.where(stimon_info == 1)[0]

            to_plot = norm[:, x, y]

            fig = go.Figure()

            fig.add_trace(
                go.Scatter(
                    y=to_plot,
                    mode='lines',
                    name='Signal',
                    line=dict(color='black'),
                )
            )

            fig.add_vrect(x0=stimon_info[0], x1=stimon_info[-1], row="all", col=1,
                          annotation_text='ON', annotation_position="top left",
                          fillcolor="red", opacity=0.15, line_width=0
                          )

            fig.update_layout(
                # title="Pixel Time Series",
                xaxis=dict(title=dict(text="Time (s)", font=dict(size=18))),
                yaxis=dict(title=dict(text="z-score (ΔF/F)", font=dict(size=18))),
                template="simple_white"
            )
            fig.write_html('test.html')

            fig.show()

            save_name = os.path.join(self.save_directory, f'intensity_over_time-X_{x}_Y_{y}.png')

    def _draw_mask_outline(self, contours, painter):
        for i in range(len(contours) - 1):
            start_point = QPoint(contours[i][0], contours[i][1])
            end_point = QPoint(contours[i + 1][0], contours[i + 1][1])
            painter.drawLine(start_point, end_point)

    @staticmethod
    def _prepare_coordinates_to_drawing(coord):
        coord = np.array(coord)
        diff = np.diff(coord, axis=0)
        breaks = np.unique(np.where(np.abs(diff) > 2)[0])

        breaks = np.insert(breaks, 0, 0)
        breaks = np.insert(breaks, len(breaks), len(coord))
        sliced = [coord[start:end] for start, end in zip(breaks[:-1], breaks[1:])]

        to_ret = []
        for i in sliced:
            if i.size == 0:
                pass
            else:
                to_ret.append(i[1:])

        return to_ret

    @staticmethod
    def _import_video_frame(video_frame: any):
        if isinstance(video_frame, QPixmap):
            image = video_frame.toImage()
        elif isinstance(video_frame, QImage):
            image = video_frame
        else:
            raise NotImplementedError(f"video_frame type {type(video_frame)} not supported")
        return image

    @staticmethod
    def _binarized_mask_generator(image: QImage, retinotopy_or_gabor):

        if retinotopy_or_gabor == 'gabor':
            background_color = Qt.GlobalColor.white
            foreground_color = Qt.GlobalColor.black
        else:
            background_color = Qt.GlobalColor.black
            foreground_color = Qt.GlobalColor.white

        for x in range(image.width()):
            for y in range(image.height()):
                if QColor(image.pixel(x, y)) == QColor(Qt.GlobalColor.black):
                    image.setPixelColor(x, y, QColor(background_color))
                else:
                    image.setPixelColor(x, y, QColor(foreground_color))

        return image
