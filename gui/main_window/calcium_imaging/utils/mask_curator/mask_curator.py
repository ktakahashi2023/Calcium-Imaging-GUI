import os
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QMainWindow

from .bottom_utils import BottomUtils
from .painter import MaskPainter
from .top_utils import TopUtils
from gui.constants import mask_curator_constants


class MaskCurator(QMainWindow):
    def __init__(self, video_frame_colormap: any, retinotopy_or_gabor: str, save_directory: str):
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

        self.painter = MaskPainter(
            video_frame_colormap=video_frame_colormap,
            mask_save_name=mask_save_name,
            invert_color_mask=invert_color_mask
        )

        bottom_toolbar = BottomUtils(painter=self.painter)
        self.addToolBar(Qt.ToolBarArea.BottomToolBarArea, bottom_toolbar)
        top_toolbar = TopUtils(painter=self.painter)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, top_toolbar)

        self.setCentralWidget(self.painter)
