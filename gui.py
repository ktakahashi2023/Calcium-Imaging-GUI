import os
import sys

from PyQt6.QtWidgets import QApplication

from gui.arc_intrepid_imaging import ArcIntrepidImaging
from qt_material import apply_stylesheet

# TODO add sweep video in retinotopic mapping visualization
# TODO debug arduino listener

if __name__ == '__main__':
    os.chdir(r"C:\data\uva\calcium_imaging")
    app = QApplication(sys.argv)
    apply_stylesheet(app, theme='dark_blue.xml')
    ex = ArcIntrepidImaging()
    ex.show()
    sys.exit(app.exec())

