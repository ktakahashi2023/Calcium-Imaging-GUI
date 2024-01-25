import os
import sys

from PyQt6.QtWidgets import QApplication

from gui.arc_intrepid_imaging import ArcIntrepidImaging
from qt_material import apply_stylesheet

# Davide to do:
# TODO improve toggling between color maps and stack
# TODO add plot over time
# TODO improve constants
# TODO create easy entrypoints for analyses developers
# todo fix constant dialog organization
# todo fix crashing when not-choosing the file
# todo add colormap as background of the mask


if __name__ == '__main__':
    os.chdir(r"C:\ci_dev\maja_folder")
    app = QApplication(sys.argv)
    apply_stylesheet(app, theme='dark_blue.xml')
    ex = ArcIntrepidImaging()
    ex.show()
    sys.exit(app.exec())
