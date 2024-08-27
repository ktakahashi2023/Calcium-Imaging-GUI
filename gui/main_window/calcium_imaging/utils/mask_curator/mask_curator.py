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

        self.painter = MaskPainter(
            video_frame_colormap=video_frame_colormap,
            save_directory=save_directory
        )

        if retinotopy_or_gabor == 'retinotopy':
            breakpoint()
        elif retinotopy_or_gabor == 'gabor':
            top_toolbar = TopUtils(painter=self.painter)
            self.addToolBar(Qt.ToolBarArea.TopToolBarArea, top_toolbar)

            bottom_toolbar = BottomUtils(painter=self.painter)
            self.addToolBar(Qt.ToolBarArea.BottomToolBarArea, bottom_toolbar)
        else:
            raise ValueError("retinotopy_or_gabor must be either 'retinotopy' or 'gabor'")

        self.setCentralWidget(self.painter)
