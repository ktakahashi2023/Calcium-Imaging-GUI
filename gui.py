import os
import sys

from PyQt6.QtWidgets import QApplication

from gui.arc_intrepid_imaging import ArcIntrepidImaging
from qt_material import apply_stylesheet

# Davide to do:
# TODO add plot over time


if __name__ == '__main__':
    os.chdir(r"C:\Mapping\Animals\Dummy Subject\Default")
    app = QApplication(sys.argv)
    apply_stylesheet(app, theme='dark_blue.xml')
    ex = ArcIntrepidImaging()
    ex.show()
    sys.exit(app.exec())
