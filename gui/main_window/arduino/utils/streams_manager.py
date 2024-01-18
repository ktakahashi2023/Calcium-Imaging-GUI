from PyQt6.QtWidgets import (
    QDialog,
    QGridLayout,
    QLabel,
    QPushButton,
    QCheckBox, QMessageBox, QVBoxLayout, QWidget
)


class ArduinoStreamsManager(QDialog):
    def __init__(self, available_pins: dict):
        super().__init__()

        self.available_pins = available_pins

        self.checked_pins = {'analog': set(), 'digital': set()}

        analog_widget = self.get_checkbox_widget(available_pins['analog'], 'Analog', 'analog')
        digital_widget = self.get_checkbox_widget(available_pins['digital'], 'Digital', 'digital')

        self.confirm_button = QPushButton("Confirm")
        self.confirm_button.clicked.connect(self.confirm_button_clicked)

        layout = QGridLayout()
        layout.addWidget(analog_widget, 0, 0)
        layout.addWidget(digital_widget, 0, 1)
        layout.addWidget(self.confirm_button, 1, 0, 1, 2)
        self.setLayout(layout)

    def get_checked_pins(self):
        widget = QWidget()
        layout = QVBoxLayout()
        analogs = list(self.checked_pins['analog'])
        if len(analogs) > 0:
            layout.addWidget(QLabel(f"Analog Pins: {analogs}"))
        else:
            layout.addWidget(QLabel("No Analog Pins Selected"))

        dialogs = list(self.checked_pins['digital'])
        if len(dialogs) > 0:
            layout.addWidget(QLabel(f"Dialog Pins: {dialogs}"))
        else:
            layout.addWidget(QLabel("No Digital Pins Selected"))
        widget.setLayout(layout)
        return widget

    def get_checkbox_widget(self, pins, name, category):
        widget = QWidget()
        layout = QGridLayout()
        layout.addWidget(QLabel(name))
        for pin in pins:
            checkbox = QCheckBox()
            checkbox.setText(str(pin))
            checkbox.stateChanged.connect(lambda state, cat=category, p=pin: self.checkbox_state_changed(cat, p, state))
            layout.addWidget(checkbox)
        widget.setLayout(layout)
        return widget

    def checkbox_state_changed(self, category, pin, state):
        if state == 2:
            self.checked_pins[category].add(pin)
        else:
            self.checked_pins[category].discard(pin)

    def confirm_button_clicked(self):
        if (len(self.checked_pins['analog']) == 0) and (len(self.checked_pins['digital']) == 0):
            QMessageBox.critical(self, "Error", "Please choose at least one pin from Analog or Digital.")
        else:
            self.accept()
