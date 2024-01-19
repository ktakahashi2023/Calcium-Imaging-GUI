from PyQt6.QtWidgets import (
    QDialog,
    QGridLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QLineEdit
)


class LogManager(QDialog):
    def __init__(self, available_pins: dict):
        super().__init__()

        self.available_pins = available_pins

        self._chosen_log = {'analog': dict(), 'digital': dict()}
        self.chosen_log = {'analog': dict(), 'digital': dict()}

        analog_widget = self.get_log_widget(available_pins['analog'], 'Analog', 'analog')
        digital_widget = self.get_log_widget(available_pins['digital'], 'Digital', 'digital')

        self.confirm_button = QPushButton("Confirm")
        self.confirm_button.clicked.connect(self.confirm_button_clicked)

        layout = QGridLayout()
        layout.addWidget(analog_widget, 0, 0)
        layout.addWidget(digital_widget, 0, 1)
        layout.addWidget(self.confirm_button, 1, 0, 1, 2)
        self.setLayout(layout)

    def get_chosen_log(self):
        widget = QWidget()
        layout = QVBoxLayout()
        analogs = self.chosen_log['analog']
        if len(analogs) > 0:
            layout.addWidget(QLabel("Analog logs:"))

            text_to_write = ""
            for pin, text in analogs.items():
                text_to_write += f"{pin}: {text}\n"
            layout.addWidget(QLabel(text_to_write))
        else:
            layout.addWidget(QLabel("No Analog Pins Selected"))

        digitals = self.chosen_log['digital']
        if len(digitals) > 0:
            layout.addWidget(QLabel("Digital logs:"))

            text_to_write = ""
            for pin, text in digitals.items():
                text_to_write += f"{pin}: {text}\n"
            layout.addWidget(QLabel(text_to_write))
        else:
            layout.addWidget(QLabel("No Digital Pins Selected"))
        widget.setLayout(layout)
        return widget

    def get_log_widget(self, pins, name, category):
        widget = QWidget()
        layout = QGridLayout()
        layout.addWidget(QLabel(name))

        for pin in pins:
            editor = QLineEdit()
            editor.setPlaceholderText(f"{pin}: ")
            layout.addWidget(editor)
            self._chosen_log[category][pin] = editor

        widget.setLayout(layout)
        return widget

    def confirm_button_clicked(self):
        for category, pins in self._chosen_log.items():
            for pin, editor in pins.items():
                if editor.text():
                    self.chosen_log[category][pin] = editor.text()
        self.accept()
