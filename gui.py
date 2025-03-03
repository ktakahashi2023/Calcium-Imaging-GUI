import os
import sys

from PyQt6.QtWidgets import QApplication

from gui.arc_intrepid_imaging import ArcIntrepidImaging
from qt_material import apply_stylesheet

if __name__ == '__main__':
    os.chdir(r"C:\Users\bened\OneDrive - UCSF\21-Dec-2024")
    app = QApplication(sys.argv)
    apply_stylesheet(app, theme='dark_blue.xml')
    ex = ArcIntrepidImaging()
    ex.show()
    sys.exit(app.exec())
