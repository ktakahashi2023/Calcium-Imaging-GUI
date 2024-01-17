from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QSizePolicy


class PopupMessage(QWidget):
    def __init__(self, message, duration=3000):
        super().__init__()

        self.setWindowTitle("Popup Message")
        self.setGeometry(400, 300, 300, 100)

        layout = QVBoxLayout(self)
        self.label = QLabel(message, alignment=Qt.AlignmentFlag.AlignCenter)
        self.label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(self.label)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.close_popup)
        self.timer.start(duration)

    def close_popup(self):
        self.close()

    #
    # loading_message = PopupMessage(message)
    # loading_message.show()
    #
    # loading_message.close_popup()