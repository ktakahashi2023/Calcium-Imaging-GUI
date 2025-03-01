import cv2
from PyQt6.QtGui import QPixmap, QImage


class AnatomyProjectionHandler:
    """
    These functions have been moved here because later during development they became shared across
    different classes
    """
    @staticmethod
    def import_anatomical_image(file_name: str, return_all=False):

        cv2_image = cv2.imread(file_name)
        cv2_image = cv2.cvtColor(cv2_image, cv2.COLOR_BGR2RGB)
        background_height, background_width, _ = cv2_image.shape

        qt_image = QImage(
            cv2_image.data,
            background_width,
            background_height,
            background_width * 3,
            QImage.Format.Format_RGB888
        )
        background_pixmap = QPixmap.fromImage(qt_image)

        if return_all:
            return background_pixmap, qt_image, cv2_image
        else:
            return background_pixmap