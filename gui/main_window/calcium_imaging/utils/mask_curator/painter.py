import copy
import cv2
from flatbuffers.builder import np
from PyQt6.QtCore import Qt, QRect, QPoint
from PyQt6.QtGui import QImage, QPainter, QPen, QBrush, QPixmap, QColor
from PyQt6.QtWidgets import QWidget, QFileDialog


class MaskPainter(QWidget):
    def __init__(self, video_frame: QImage, video_frame_colormap: QImage | None):
        super().__init__()

        self.setObjectName("mask_painter")

        self.watershed: QImage = self._import_video_frame(video_frame)
        self.watershed_original: QImage = self.watershed.copy()

        self.colormap: QImage = self._import_video_frame(video_frame_colormap)
        self.colormap_original: QImage = self.colormap.copy()

        self.contours: list[tuple] = self._extract_contours(self.watershed)  # contours extracted from the watershed
        self.contours_original: list[tuple] = copy.deepcopy(self.contours)
        self.drawn_pixels_coord: list = []  # (self.contours + drawn)

        self.background: QImage = self.colormap

        self.pen_size = 1
        self.pen_color = Qt.GlobalColor.red
        self.eraser_color = Qt.GlobalColor.transparent

        self._previous_color = None

        self.contour_color = Qt.GlobalColor.red
        self.mask_color = Qt.GlobalColor.red

        self.eraser_mode = False

        self.drawing: bool = False
        self.generate_starting_painter()

    def generate_starting_painter(
            self,
            background: QImage | None = None,
            add_previously_drawn_points: bool = False,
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

        scale_x = self.watershed.width() / self.width()
        scale_y = self.watershed.height() / self.height()

        image_x = int(widget_x * scale_x)
        image_y = int(widget_y * scale_y)

        return image_x, image_y

    def anatomy_projection(self, file_name):

        background_pixmap = self.import_anatomical_image(file_name)

        self.generate_starting_painter(background_pixmap, add_previously_drawn_points=True)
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

    def change_frame_color(self):
        if self.background.isNull():
            return

        white_color = QColor(Qt.GlobalColor.white)
        tolerance = 10

        def is_color_similar(color1, color2, tol):
            return all(abs(c1 - c2) <= tol for c1, c2 in zip(color1.getRgb(), color2.getRgb()))

        for x in range(self.background.width()):
            for y in range(self.background.height()):
                current_color = self.background.pixelColor(x, y)

                if current_color == Qt.GlobalColor.black:
                    self.background.setPixelColor(x, y, self.mask_color)
                elif self._previous_color is not None and current_color == self._previous_color:
                    self.background.setPixelColor(x, y, self.mask_color)
                elif is_color_similar(current_color, white_color, tolerance):
                    self.background.setPixelColor(x, y, Qt.GlobalColor.black)

        self.update()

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
    def import_anatomical_image(file_name: str):

        background_image = cv2.imread(file_name)
        background_image = cv2.cvtColor(background_image, cv2.COLOR_BGR2RGB)
        background_height, background_width, _ = background_image.shape

        background_image = QImage(
            background_image.data,
            background_width,
            background_height,
            background_width * 3,
            QImage.Format.Format_RGB888
        )
        background_pixmap = QPixmap.fromImage(background_image)

        return background_pixmap

    @staticmethod
    def _extract_contours(video_frame) -> list[tuple]:

        video_frame = video_frame.convertToFormat(QImage.Format.Format_RGB32)
        width = video_frame.width()
        height = video_frame.height()
        ptr = video_frame.bits()
        ptr.setsize(height * width * 4)
        arr = np.frombuffer(ptr, np.uint8).reshape((height, width, 4))

        gray_image = cv2.cvtColor(arr, cv2.COLOR_BGRA2GRAY)
        _, binary_image = cv2.threshold(gray_image, 110, 255, cv2.THRESH_BINARY)
        contours, _ = cv2.findContours(binary_image, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        contours_out = []

        for contour in contours[0]:
            contours_out.append((contour[0][0], contour[0][1]))

        return contours_out

    @staticmethod
    def _import_video_frame(video_frame: any):
        if isinstance(video_frame, QPixmap):
            image = video_frame.toImage()
        elif isinstance(video_frame, QImage):
            image = video_frame
        else:
            raise NotImplementedError(f"video_frame type {type(video_frame)} not supported")
        return image
