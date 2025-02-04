import os
from PyQt6.QtWidgets import QWidget, QVBoxLayout
from .bottom_utils import MaskCuratorBottomUtils
from .painter import MaskPainter
from .top_utils import MaskCuratorTopUtils
from gui.constants import mask_curator_constants


class MaskCurator(QWidget):
    """
    Opens mask curator.
    """
    def __init__(
            self,
            video_frame_colormap: any,
            retinotopy_or_gabor: str,
            save_directory: str,
            drawing_history: list
    ):
        super().__init__()

        self.setWindowTitle("Mask Curator")
        self.setMinimumSize(
            mask_curator_constants.WINDOW_SIZE[0],
            mask_curator_constants.WINDOW_SIZE[1]
        )

        if retinotopy_or_gabor == 'gabor':
            mask_save_name = os.path.join(save_directory, 'gabor_mask.png')
            invert_color_mask = False
        else:
            mask_save_name = os.path.join(save_directory, 'retinotopy_mask.png')
            invert_color_mask = True

        self.drawing_history: list | None = drawing_history

        self.painter = MaskPainter(
            parent=self,
            video_frame_colormap=video_frame_colormap,
            mask_save_name=mask_save_name,
            invert_color_mask=invert_color_mask,
            drawing_history=self.drawing_history
        )

        self.bottom_utils = MaskCuratorBottomUtils(parent=self, painter=self.painter)
        self.top_utils = MaskCuratorTopUtils(painter=self.painter, drawing_history=self.drawing_history)

        layout = QVBoxLayout()
        layout.addWidget(self.painter)
        self.setLayout(layout)

    def closeEvent(self, event):
        self.deleteLater()
        event.accept()
