import sys
import traceback

from PyQt6.QtWidgets import QApplication, QMessageBox

from gui.arc_intrepid_imaging import ArcIntrepidImaging
from qt_material import apply_stylesheet


def show_unhandled_exception(exc_type, exc_value, exc_traceback):
    traceback.print_exception(exc_type, exc_value, exc_traceback)
    if getattr(show_unhandled_exception, 'dialog_open', False):
        return
    show_unhandled_exception.dialog_open = True
    try:
        QMessageBox.critical(None, "Error", f"An unexpected error occurred:\n{exc_type.__name__}: {exc_value}")
    finally:
        show_unhandled_exception.dialog_open = False


if __name__ == '__main__':
    app = QApplication(sys.argv)
    sys.excepthook = show_unhandled_exception
    apply_stylesheet(app, theme='dark_blue.xml')
    ex = ArcIntrepidImaging()
    ex.show()
    sys.exit(app.exec())
