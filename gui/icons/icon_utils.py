from importlib import resources

from PyQt6.QtCore import QByteArray
from PyQt6.QtGui import QIcon, QPixmap


def get_icon_from_resources(package: str, resource: str) -> QIcon:
    with resources.open_binary(package, resource) as binary_file:
        data = QByteArray(binary_file.read())
        pixmap = QPixmap()
        pixmap.loadFromData(data)
        return QIcon(pixmap)