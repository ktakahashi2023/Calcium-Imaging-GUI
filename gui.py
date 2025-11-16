import os
import sys

from PyQt6.QtWidgets import QApplication

from gui.arc_intrepid_imaging import ArcIntrepidImaging
from qt_material import apply_stylesheet

if __name__ == '__main__':
    # os.chdir(r'A:\amsterdam\ci_data\20241221\21-Dec-2024_1')
    # os.chdir(r"A:\amsterdam\ci_data\29-Apr-2025_4\29-Apr-2025_4")
    os.chdir(r"A:\amsterdam\ci_data\11-Nov-2025_2")
    app = QApplication(sys.argv)
    apply_stylesheet(app, theme='dark_blue.xml')
    ex = ArcIntrepidImaging()
    ex.show()
    sys.exit(app.exec())
