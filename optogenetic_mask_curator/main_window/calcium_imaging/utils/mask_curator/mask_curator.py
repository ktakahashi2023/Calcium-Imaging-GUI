from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QMainWindow


from .bottom_utils import BottomUtils
from .painter import MaskPainter
from .top_utils import TopUtils
from optogenetic_mask_curator.constants import mask_curator_constants


class MaskCurator(QMainWindow):
    def __init__(self, video_frame: any, video_frame_colormap: any):
        super().__init__()
        self.setWindowTitle("Mask Curator")
        self.setMinimumSize(
            mask_curator_constants.WINDOW_SIZE[0],
            mask_curator_constants.WINDOW_SIZE[1]
        )

        self.painter = MaskPainter(
            video_frame=video_frame,
            video_frame_colormap=video_frame_colormap
        )

        top_toolbar = TopUtils(painter=self.painter)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, top_toolbar)

        bottom_toolbar = BottomUtils(painter=self.painter)
        self.addToolBar(Qt.ToolBarArea.BottomToolBarArea, bottom_toolbar)

        self.setCentralWidget(self.painter)
