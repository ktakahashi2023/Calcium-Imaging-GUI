import cv2
from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QDockWidget, QComboBox

from ....icons import get_icon_from_resources


class TopDockWidget(QDockWidget):
    on_color_map_change = pyqtSignal(str)

    def __init__(self):
        super().__init__("Visualization Utils")
        self.setAllowedAreas(Qt.DockWidgetArea.TopDockWidgetArea)
        self.setFloating(False)

        self.combo_box = QComboBox(self)
        self.setWidget(self.combo_box)

        self.combo_box.setIconSize(QSize(50, 50))

        self.color_maps = []
        for color_map in dir(cv2):
            if color_map.startswith('COLORMAP'):
                self.color_maps.append(color_map)
                icon = QIcon(get_icon_from_resources('optogenetic_mask_curator.icons.colormaps', f'{color_map}.jpg'))
                self.combo_box.addItem(icon, color_map)

        self.combo_box.currentIndexChanged.connect(self.color_changer)

    def color_changer(self, index):
        color_map_name = self.color_maps[index]
        self.on_color_map_change.emit(color_map_name)
