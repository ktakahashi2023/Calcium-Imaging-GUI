from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtWidgets import QMenu

from ..icons import get_icon_from_resources


class FilesMenu(QMenu):
    def __init__(self, parent):
        super().__init__("Files", parent)

        self.main_action = QAction(
            QIcon(
                get_icon_from_resources(
                    'optogenetic_mask_curator.icons',
                    'home_icon.png')
            ),
            "Back to Main",
            self
        )

        self.close_program_action = QAction(
            QIcon(
                get_icon_from_resources(
                    'optogenetic_mask_curator.icons',
                    'close_icon.png')
            ),
            "Close Program",
            self
        )

        self.addAction(self.main_action)
        self.addAction(self.close_program_action)
