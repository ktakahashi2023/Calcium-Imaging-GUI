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
    pin_changed = pyqtSignal(int, str, float)
    listener_ready = pyqtSignal()
    led_status = False
    pins: list = []

    def __init__(self, board, pin_analogs):
        super().__init__()
        self.board = board
        self.pin_analogs = pin_analogs

        self.it = Iterator(self.board)
        self.it.start()

        self.builtin_led = self.board.digital[13]

        for analog_pin in self.pin_analogs:
            potentiometer = self.board.analog[analog_pin]
            potentiometer.enable_reporting()
            self.pins.append(('analog', analog_pin, potentiometer))
            del potentiometer

    def run(self):
        self.listener_ready.emit()

        while not self.isInterruptionRequested():

            for pin_type, pin_number, pin in self.pins:
                val = pin.read()
                print(val)
                if val is None:
                    val = 0

                if (val > 0.5) and (val < 20):
                    print(val)

                    self.builtin_led.write(1)

                    timestamp = datetime.now().strftime("%d:%m:%Y %H:%M:%S.%f")

                    self.pin_changed.emit(pin_number, timestamp, val)


class ArduinoListenerWidget(QWidget):
    _latest_entry: tuple | None = None
    history_story = ""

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
        self.update_timer.start(1)

        self.log_entries = []

    def start_logging(self):
        self.worker = ArduinoListenerWorker(
            board=self.arduino_dock.board,
            pin_analogs=self.arduino_dock.pins['analog']
        )

        self.worker.pin_changed.connect(self.buffer_log_entry)
        self.worker.listener_ready.connect(self.set_status_listening)

        self.worker.board = self.arduino_dock.board
        self.worker.pin_analogs = self.arduino_dock.pins['analog']

        self.worker.start()

    def stop_logging(self):
        self.worker.requestInterruption()

    def buffer_log_entry(self, log_entry, timestamp, value):
        self.log_entries.append((log_entry, timestamp, value))

    def periodic_update(self):
        if self.log_entries:
            latest_entry = self.log_entries[-1]
            if self._latest_entry is None:
                self._add_log_entry(latest_entry)
            else:
                if self._latest_entry != latest_entry:
                    self._add_log_entry(latest_entry)
                else:
                    pass

    def _add_log_entry(self, latest_entry):

        self._latest_entry = latest_entry

        latest_entry = f"Pin {latest_entry[0]} {latest_entry[1]} at {latest_entry[1]}, PIN value recorded {latest_entry[2]}"
        self.latest_input_display.setPlainText(latest_entry)

        self.stimuli_history_display.setPlainText(self.history_story)

        self.history_story = self.history_story + latest_entry + "\n"

    def set_status_listening(self):
        self.status_bar.setText("Listening")
        self.status_bar.setStyleSheet("background-color: green; color: white;")

    def set_status_waiting(self):
        self.status_bar.setText("Waiting")
        self.status_bar.setStyleSheet("background-color: yellow; color: black;")
