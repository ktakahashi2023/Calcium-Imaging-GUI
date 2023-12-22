from PyQt6.QtWidgets import QMenuBar

from .defaults_menu import DefaultsMenu
from .files_menu import FilesMenu


class MainWindowMenuBar(QMenuBar):
    def __init__(self):
        super().__init__()

        self.files_menu = FilesMenu(self)

        self.addMenu(self.files_menu)
        self.constants = self.addMenu(DefaultsMenu(self))
