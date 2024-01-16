import os
import sys

from PyQt6.QtWidgets import QApplication

from gui.arc_intrepid_imaging import ArcIntrepidImaging
from qt_material import apply_stylesheet

# TODO add sweep video in retinotopic mapping visualization
# TODO debug arduino listener
# TODO improve toggling between color maps and slack
# TODO retinotopic mapping: add stimulus, add parula with 20-40, add signmap
# TODO retinotopic mapping and gabor mapping: add constants for map min-max, add parula default

if __name__ == '__main__':
    os.chdir(r"C:\data\uva\calcium_imaging")
    app = QApplication(sys.argv)
    apply_stylesheet(app, theme='dark_blue.xml')
    ex = ArcIntrepidImaging()
    ex.show()
    sys.exit(app.exec())
