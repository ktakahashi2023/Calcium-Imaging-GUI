import csv
from datetime import datetime

import pyfirmata
from PyQt6.QtCore import QThread, pyqtSignal


class Worker(QThread):
    finished = pyqtSignal()
    log_updated = pyqtSignal(str)
    stop_flag = False

    def __init__(self, board: int, directory: str, streams: dict):
        super().__init__()

        timestamp: str = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        self.csv_file_path: str = f"{directory}/pupillometry_stimulus_log_{timestamp}.csv"

        self.streams = streams

        self.board = pyfirmata.Arduino(str(board))
        it = pyfirmata.util.Iterator(self.board)
        it.start()

        self.listeners = self._initialize_listeners(streams)

    def run(self):
        self.stop_flag = False

        with open(self.csv_file_path, 'a', newline='') as csv_file:
            csv_writer = csv.writer(csv_file, delimiter=';')
            csv_writer.writerow(["timestamp", "event", "status"])

            while not self.stop_flag:

                for pin, val in self.listeners.items():
                    listener_value = val['listener'].read()
                    if listener_value is not None:

                        current_time = str(datetime.now())

                        if listener_value > 0.5:
                            log_entry = f"{current_time}, {val['log_text']}, on"
                        else:
                            log_entry = f"{current_time}, {val['log_text']}, off"
                        csv_writer.writerow(log_entry.split(', '))

                        self.log_updated.emit(log_entry)
                    del listener_value

                if self.stop_flag:
                    break

        self.finished.emit()

    def stop(self):
        self.stop_flag = True

    def _initialize_listeners(self, streams: list[str]) -> dict[str, object]:

        listeners = {}
        for stream in streams:
            input_pin = stream['pin']
            potentiometer = self.board.analog[input_pin]
            potentiometer.enable_reporting()
            listeners[stream['pin']] = {
                'listener': potentiometer,
                'log_text': stream['log_text']
            }

        return listeners
