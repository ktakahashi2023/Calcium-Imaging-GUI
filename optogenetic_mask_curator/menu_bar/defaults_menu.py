from PyQt6.QtGui import QIcon, QAction


from PyQt6.QtWidgets import QMenu, QDialog

from ..defaults.defaults_dialog import DefaultsDialog
from ..icons.icon_utils import get_icon_from_resources


class DefaultsMenu(QMenu):
    def __init__(self, parent=None):
        super().__init__("Defaults", parent)

        self.gabor_action = QAction(
            QIcon(
                get_icon_from_resources(
                    'optogenetic_mask_curator.icons',
                    'gabor_patch_icon.png')
            ),
            "Gabor Analyses",
            self
        )
        self.gabor_action.triggered.connect(self.open_gabor_defaults_manager)

        self.retinotopy_action = QAction(
            QIcon(
                get_icon_from_resources(
                    'optogenetic_mask_curator.icons',
                    'retinotopy_icon.png')
            ),
            "Retinotopic Mapping",
            self
        )
        self.retinotopy_action.triggered.connect(self.open_retinotopy_defaults_manager)

        self.arduino_action = QAction(
            QIcon(
                get_icon_from_resources(
                    'optogenetic_mask_curator.icons',
                    'arduino_logo_icon.png')
            ),
            "Arduino Listener",
            self
        )
#        self.arduino_action.triggered.connect(open_arduino_constant_manager)

        self.addAction(self.gabor_action)
        self.addAction(self.retinotopy_action)
        self.addAction(self.arduino_action)

    def open_gabor_defaults_manager(self):
        dialog = DefaultsDialog.for_menu_bar(self, retinotopy_or_gabor='gabor')
        if dialog.exec() == QDialog.DialogCode.Accepted:
            pass

    def open_retinotopy_defaults_manager(self):
        dialog = DefaultsDialog.for_menu_bar(self, retinotopy_or_gabor='retinotopy')
        if dialog.exec() == QDialog.DialogCode.Accepted:
            pass
