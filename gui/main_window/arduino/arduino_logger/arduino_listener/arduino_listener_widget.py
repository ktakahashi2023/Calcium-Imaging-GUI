import os
import csv
import time
from datetime import datetime

from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QTextEdit, QLabel

from gui.main_window.arduino.utils.arduino_dock import ArduinoDock

from pyfirmata.util import Iterator

from gui.main_window.arduino.utils.pyfirmata import Arduino


class ArduinoListenerWorker(QThread):
    pin_changed = pyqtSignal(int, int, int)
    listener_ready = pyqtSignal()

    def __init__(self, board, pin_analogs):
        super().__init__()
        self.board = board
        self.pin_analogs = pin_analogs

    def run(self):
        builtin_led = self.board.digital[13]
        led_status = False

        def on_pin_change(pin_type, pin, value):
            nonlocal led_status
            if not led_status:
                led_status = True
                builtin_led.write(1)
            else:
                led_status = False
                builtin_led.write(0)
            self.pin_changed.emit(pin_type, pin, value)

        potentiometers = []
        for analog_pin in self.pin_analogs:
            self.board.analog[analog_pin].enable_reporting()
            self.board.add_cmd_handler(analog_pin | 0x10, lambda pin=analog_pin: on_pin_change(0x10, pin, self.board.analog[pin].read()))
            potentiometers.append(analog_pin)

        self.board.add_cmd_handler(0x01, on_pin_change)

        self.listener_ready.emit()

        while not self.isInterruptionRequested():
            pass


class ArduinoListenerWidget(QWidget):

    def __init__(self):
        super().__init__()

        self.layout = QVBoxLayout()
        self.arduino_dock = ArduinoDock()

        self.latest_input_display = QTextEdit()
        self.latest_input_display.setReadOnly(True)

        self.stimuli_history_display = QTextEdit()
        self.stimuli_history_display.setReadOnly(True)

        self.status_bar = QLabel("Waiting")
        self.status_bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.set_status_waiting()

        layout = QVBoxLayout()
        layout.addWidget(self.status_bar)
        layout.addWidget(self.latest_input_display)
        layout.addWidget(self.stimuli_history_display)
        layout.setStretch(0, 1)
        layout.setStretch(1, 10)
        layout.setStretch(2, 10)
        self.setLayout(layout)

        self.arduino_dock.play_button.clicked.connect(self.start_logging)
        self.arduino_dock.stop_button.clicked.connect(self.stop_logging)

        self.update_timer = QTimer(self)
        self.update_timer.timeout.connect(self.periodic_update)
        self.update_timer.start(200)

        self.log_entries = []

        self.worker = ArduinoListenerWorker(None, None)
        self.worker.pin_changed.connect(self.buffer_log_entry)
        self.worker.listener_ready.connect(self.set_status_listening)

    def start_logging(self):
        self.worker.board = self.arduino_dock.board
        self.worker.pin_analogs = self.arduino_dock.pins['analog']
        self.worker.start()

    def stop_logging(self):
        self.worker.requestInterruption()

    def buffer_log_entry(self, log_entry):
        self.log_entries.append(log_entry)

    def periodic_update(self):
        if self.log_entries:
            latest_entry = self.log_entries[-1]
            self.latest_input_display.setPlainText(latest_entry)
            current_history = self.stimuli_history_display.toPlainText()
            updated_history = "\n".join(self.log_entries)
            self.stimuli_history_display.setPlainText(updated_history)
            self.log_entries.clear()

    def set_status_listening(self):
        self.status_bar.setText("Listening")
        self.status_bar.setStyleSheet("background-color: green; color: white;")

    def set_status_waiting(self):
        self.status_bar.setText("Waiting")
        self.status_bar.setStyleSheet("background-color: yellow; color: black;")
