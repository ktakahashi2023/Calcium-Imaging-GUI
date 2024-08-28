import os

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QWidget, QGridLayout, QSplitter, QLabel, QHBoxLayout
from PyQt6.QtGui import QImage, QPixmap, QColor
from .utils.mask_curator.mask_curator import MaskCurator


class PrepareMask(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("PrepareMask")

    def prepare_mask(self, gabor_mask_path, retinotopic_mask_path):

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

        self.retino_img = QImage(os.path.join(retinotopic_mask_path, 'save_directory', 'retinotopy_mask.png'))
        self.gabor_img = QImage(gabor_mask_path)
        self.overlay_img = self._overlay_images(
            retinotopic_image=self.retino_img.copy(),
            gabor_image=self.gabor_img.copy(),
            save_directory=retinotopic_mask_path
        )

        retino_pixmap = QPixmap.fromImage(self.retino_img)
        gabor_pixmap = QPixmap.fromImage(self.gabor_img)
        overlay_pixmap = QPixmap.fromImage(self.overlay_img)

        layout = QGridLayout()

        self.retino_label = QLabel(self)
        self.gabor_label = QLabel(self)
        self.overlay_label = QLabel(self)

        self.retino_label.setPixmap(retino_pixmap)
        self.gabor_label.setPixmap(gabor_pixmap)
        self.overlay_label.setPixmap(overlay_pixmap)

        ret_txt_label = QLabel('Mask obtained from Retinotopic map')
        ret_txt_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        gabor_txt_label = QLabel('Mask produced from the gabor-active region')
        gabor_txt_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        overlay_txt_label = QLabel('Mask resulting from the gabor-on-retinotopy overlaying')
        overlay_txt_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(ret_txt_label, 0, 0)
        layout.addWidget(gabor_txt_label, 0, 1)
        layout.addWidget(overlay_txt_label, 0, 2)

        layout.addWidget(self.retino_label, 1, 0)
        layout.addWidget(self.gabor_label, 1, 1)
        layout.addWidget(self.overlay_label, 1, 2)

        self.setLayout(layout)

    @staticmethod
    def _overlay_images(retinotopic_image: QImage, gabor_image: QImage, save_directory):
        for x in range(gabor_image.width()):
            for y in range(gabor_image.height()):
                if QColor(gabor_image.pixel(x, y)) == QColor(Qt.GlobalColor.black):
                    retinotopic_image.setPixelColor(x, y, QColor(Qt.GlobalColor.black))
        retinotopic_image.save(os.path.join(save_directory, r'overlay_mask.png'))
        return retinotopic_image
