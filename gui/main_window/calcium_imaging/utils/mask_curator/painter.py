import cv2
from flatbuffers.builder import np
from PyQt6.QtCore import Qt, QRect, QPoint
from PyQt6.QtGui import QImage, QPainter, QPen, QBrush, QPixmap, QColor
from PyQt6.QtWidgets import QWidget, QFileDialog, QMessageBox


class MaskPainter(QWidget):
    def __init__(self, video_frame: QImage, video_frame_colormap: QImage | None):
        super().__init__()

        self.setObjectName("mask_painter")

        self.video_frame: QImage = self._import_video_frame(video_frame)

        self.video_frame_original: QImage = self.video_frame.copy()

        if video_frame_colormap is None:
            self.video_frame_colormap: QImage = None
        else:
            self.video_frame_colormap: QImage = self._import_video_frame(video_frame_colormap)

        self.drawing: bool = False
        self.pen_size = 5
        self.pen_color = Qt.GlobalColor.white

        self._previous_color = None

        self.contour_color = Qt.GlobalColor.red  # default color for contour

        self.mask_color = Qt.GlobalColor.red  # this is the default, since
        # Kengo will most-likely use a red mask_projector

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawImage(self.rect(), self.video_frame)

    def mousePressEvent(self, event):
        self.start_drawing(event.position())

    def mouseMoveEvent(self, event):
        if self.drawing:
            self.continue_drawing(event.position())

    def start_drawing(self, position):
        self.drawing = True
        self.draw_at_position(position)

    def continue_drawing(self, position):
        self.draw_at_position(position)
        self.update()

    def draw_at_position(self, position):
        x, y = self.convert_to_image_coordinates(position)

        draw_rect = QRect(x, y, self.pen_size, self.pen_size)
        painter = QPainter(self.video_frame)
        painter.setPen(QPen(self.pen_color, self.pen_size))
        painter.setBrush(QBrush(self.pen_color))
        painter.drawRect(draw_rect)
        painter.end()

    def convert_to_image_coordinates(self, position):
        widget_x, widget_y = position.x(), position.y()

        scale_x = self.video_frame.width() / self.width()
        scale_y = self.video_frame.height() / self.height()

        image_x = int(widget_x * scale_x)
        image_y = int(widget_y * scale_y)

        return image_x, image_y

    def change_pen_size(self, value):
        self.painter.set_pen_size(value)

    def set_pen_size(self, size):
        self.pen_size = size

    def set_pen_color(self, color):
        self.pen_color = color

    def set_contour_color(self, color):
        self.contour_color = color

    def set_mask_color(self, color):
        self._previous_color = self.mask_color
        self.mask_color = color

    def change_frame_color(self):
        if self.video_frame.isNull():
            return

        white_color = QColor(Qt.GlobalColor.white)
        tolerance = 10

        def is_color_similar(color1, color2, tol):
            return all(abs(c1 - c2) <= tol for c1, c2 in zip(color1.getRgb(), color2.getRgb()))

        for x in range(self.video_frame.width()):
            for y in range(self.video_frame.height()):
                current_color = self.video_frame.pixelColor(x, y)

                if current_color == Qt.GlobalColor.black:
                    self.video_frame.setPixelColor(x, y, self.mask_color)
                elif self._previous_color is not None and current_color == self._previous_color:
                    self.video_frame.setPixelColor(x, y, self.mask_color)
                elif is_color_similar(current_color, white_color, tolerance):
                    self.video_frame.setPixelColor(x, y, Qt.GlobalColor.black)

        self.update()

    def _import_video_frame(self, video_frame: any):
        if isinstance(video_frame, QPixmap):
            image = video_frame.toImage()
        elif isinstance(video_frame, QImage):
            image = video_frame
        else:
            raise NotImplementedError(f"video_frame type {type(video_frame)} not supported")
        return image

    def anatomy_projection(self, file_name):

        contours = self._extract_contours(self.video_frame)

        background_pixmap = self.import_anatomical_image(file_name)

        painter = QPainter(background_pixmap)
        pen = QPen(self.contour_color, 2)
        painter.setPen(pen)

        for contour in contours:
            if len(contour) > 1:
                for i in range(len(contour) - 1):
                    start_point = QPoint(contour[i][0][0], contour[i][0][1])
                    end_point = QPoint(contour[i + 1][0][0], contour[i + 1][0][1])
                    painter.drawLine(start_point, end_point)

        painter.end()

        self.video_frame = background_pixmap.toImage()
        self.update()

    def stack_projection(self, file_name):

        contours = self._extract_contours(self.video_frame)

        background_pixmap = self.import_anatomical_image(file_name)

        painter = QPainter(background_pixmap)
        pen = QPen(self.contour_color, 2)
        painter.setPen(pen)

        for contour in contours:
            if len(contour) > 1:
                for i in range(len(contour) - 1):
                    start_point = QPoint(contour[i][0][0], contour[i][0][1])
                    end_point = QPoint(contour[i + 1][0][0], contour[i + 1][0][1])
                    painter.drawLine(start_point, end_point)

        painter.end()

        self.video_frame = background_pixmap.toImage()
        self.update()

    def colormap_projection(self):

        if self.video_frame_colormap is not None:
            contours = self._extract_contours(self.video_frame)

            background_pixmap: QImage = self.video_frame_colormap.copy()

            painter = QPainter(background_pixmap)
            pen = QPen(self.contour_color, 2)
            painter.setPen(pen)

            for contour in contours:
                if len(contour) > 1:
                    for i in range(len(contour) - 1):
                        start_point = QPoint(contour[i][0][0], contour[i][0][1])
                        end_point = QPoint(contour[i + 1][0][0], contour[i + 1][0][1])
                        painter.drawLine(start_point, end_point)

            painter.end()

            self.video_frame = background_pixmap
            self.update()
        else:
            QMessageBox.critical(
                self,
                "Error",
                "You did not select a colormap, select one and try again"
            )

    def reset_original_image(self):
        self.video_frame = self.video_frame_original.copy()
        self.update()

    def save_image(self, file_format):
        file_name = QFileDialog.getSaveFileName(
            self, "Save Image", "", f"{file_format} files (*.{file_format})")[0]
        self.video_frame.save(file_name, file_format)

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
    def _extract_contours(video_frame):

        video_frame = video_frame.convertToFormat(QImage.Format.Format_RGB32)
        width = video_frame.width()
        height = video_frame.height()
        ptr = video_frame.bits()
        ptr.setsize(height * width * 4)
        arr = np.frombuffer(ptr, np.uint8).reshape((height, width, 4))

        gray_image = cv2.cvtColor(arr, cv2.COLOR_BGRA2GRAY)
        _, binary_image = cv2.threshold(gray_image, 110, 255, cv2.THRESH_BINARY)
        contours, _ = cv2.findContours(binary_image, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        return contours
