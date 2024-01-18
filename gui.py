import os
import sys

from PyQt6.QtWidgets import QApplication

from gui.arc_intrepid_imaging import ArcIntrepidImaging
from qt_material import apply_stylesheet

# TODO debug arduino listener
# TODO add mask projector
# TODO improve toggling between color maps and stack
# TODO add plot over time
# TODO try to move video format to mp4
# todo FIX CONSTANT DIALOG ORGANIZATION

if __name__ == '__main__':
    os.chdir(r"C:\ci_dev\maja_folder")
    app = QApplication(sys.argv)
    apply_stylesheet(app, theme='dark_blue.xml')
    ex = ArcIntrepidImaging()
    ex.show()
    sys.exit(app.exec())
