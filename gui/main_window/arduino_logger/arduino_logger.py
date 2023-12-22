from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QTextEdit, QLabel

from .logger_dock import ArduinoLoggerDock
from .logger_worker import Worker


class ArduinoLoggerWidget(QWidget):
    def __init__(self):
        super().__init__()

        self.layout = QVBoxLayout()
        self.arduino_logger_dock = ArduinoLoggerDock()  # Assuming this is defined elsewhere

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

        self.arduino_logger_dock.play_button.clicked.connect(self.start_logging)
        self.arduino_logger_dock.stop_button.clicked.connect(self.stop_logging)

        self.update_timer = QTimer(self)
        self.update_timer.timeout.connect(self.periodic_update)
        self.update_timer.start(100)

        self.log_entries = []

    def start_logging(self):
        directory = self.arduino_logger_dock.directory
        self.worker = Worker(
            board=self.arduino_logger_dock.arduino_board.text(),
            streams=self.arduino_logger_dock.arduino_streams_manager.streams,
            directory=directory
        )
        self.worker.log_updated.connect(self.buffer_log_entry)
        self.set_status_listening()
        self.worker.start()

    def stop_logging(self):
        if hasattr(self, 'worker') and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait()
            self.set_status_waiting()
            self.arduino_logger_dock.enable_buttons()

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
