from PyQt6.QtWidgets import (
    QDockWidget,
    QPushButton,
    QFileDialog,
    QVBoxLayout,
    QWidget,
    QGroupBox,
    QComboBox, QMessageBox, QDialog,
)

from gui.main_window.arduino.utils.log_manager import LogManager
from gui.main_window.arduino.utils.pyfirmata import Arduino
from gui.main_window.arduino.utils.streams_manager import ArduinoStreamsManager
from gui.defaults.arduino_defaults import arduino_defaults
from gui.icons import get_icon_from_resources
from gui.main_window.arduino.utils import ArduinoMixin


class ArduinoDock(QDockWidget, ArduinoMixin):
    _chosen_port: str
    _available_pins: dict
    _available_ports: list
    _chosen_pins: dict
    pins: dict
    _chosen_logs: dict
    logs: dict
    port: str
    board: Arduino
    directory: str

    def __init__(self):

        super().__init__("Arduino Logger")

        self.setFloating(False)

        self.play_button = QPushButton()
        self.play_button.setIcon(
            get_icon_from_resources('gui.icons', 'play_pause_icon.png')
        )
        self.play_button.setText("Start Logging")
        # logging must be connected to functions in the main window,
        # that will execute the code for logging or mask projection

        self.stop_button = QPushButton()
        self.stop_button.setIcon(
            get_icon_from_resources('gui.icons', 'stop_icon.png')
        )
        self.stop_button.setText("Stop Logging")
        # logging must be connected to functions in the main window,
        # that will execute the code for logging or mask projection

        self.save_directory_button = QPushButton()
        self.save_directory_button.setIcon(
            get_icon_from_resources('gui.icons', 'folder_icon.png')
        )
        self.save_directory_button.setText("Save Directory")
        self.save_directory_button.clicked.connect(self.choose_save_directory)

        self.arduino_boards_button = QPushButton()
        self.arduino_boards_button.setIcon(
            get_icon_from_resources('gui.icons', 'arduino_logo_icon.png')
        )
        self.arduino_boards_button.setText("Select Arduino Board")
        self.arduino_boards_button.clicked.connect(self.arduino_boards_manager)

        self.arduino_streams_button = QPushButton()
        self.arduino_streams_button.setIcon(
            get_icon_from_resources('gui.icons', 'arduino_logo_icon.png')
        )
        self.arduino_streams_button.setText("Select Arduino Streams")
        self.arduino_streams_button.clicked.connect(self.arduino_streams_manager)

        self.arduino_log_button = QPushButton()
        self.arduino_log_button.setIcon(
            get_icon_from_resources('gui.icons', 'arduino_logo_icon.png')
        )
        self.arduino_log_button.setText("Arduino Streams Log")
        self.arduino_log_button.clicked.connect(self.arduino_log_manager)

        self.parameters_group_box = QGroupBox("Parameters")
        self.par_layout = QVBoxLayout()

        self.parameters_group_box.setLayout(self.par_layout)

        layout = QVBoxLayout()
        layout.addWidget(self.play_button)
        layout.addWidget(self.stop_button)
        layout.addWidget(self.save_directory_button)
        layout.addWidget(self.arduino_boards_button)
        layout.addWidget(self.arduino_streams_button)
        layout.addWidget(self.arduino_log_button)
        layout.addWidget(self.parameters_group_box)
        layout.addStretch(1)

        container = QWidget()
        container.setLayout(layout)
        self.setWidget(container)

    def choose_save_directory(self):
        dialog = QFileDialog.getExistingDirectory(self, "Select Directory")
        self.directory = dialog

    def arduino_boards_manager(self):
        self._available_ports = self.get_available_ports()
        arduino_ports_combo = QComboBox()
        arduino_ports_combo.addItems(self._available_ports)

        combo_layout = QVBoxLayout()
        combo_layout.addWidget(arduino_ports_combo)

        combo_widget = QWidget()
        combo_widget.setLayout(combo_layout)

        self.par_layout.addWidget(combo_widget)

        def on_port_selected(index):
            self._chosen_port = arduino_ports_combo.itemText(index)
            self.board = Arduino([port for port in self._available_ports if port == self._chosen_port][0])
            self._available_pins: dict = self.get_available_pins(self.board)

        arduino_ports_combo.currentIndexChanged.connect(on_port_selected)

        self._chosen_port = arduino_ports_combo.itemText(0)  # default
        try:
            self.board = Arduino([port for port in self._available_ports if port == self._chosen_port][0])
        except:
            # serial.serialutil.SerialException: could not open port 'COM4': PermissionError(13, 'Access is denied.', None, 5)
            # despite being disgusting not specifically controlling for the error, there is a conflict between
            # pyserial (required by the library) and serial (that contains the error risen), so at the time being
            # i have not found yet a workaround to specifically controlling for the SerialException
            QMessageBox.critical(
                self,
                "No Arduino Board Selected",
                "Serial permission error. The port selected is used by some other process."
            )
        self._available_pins: dict = self.get_available_pins(self.board)

    def arduino_streams_manager(self):
        if not hasattr(self, 'available_pins'):
            QMessageBox.critical(
                self,
                "No Arduino Board Selected",
                "Please select an Arduino board before adding streams."
            )

        streams_manager = ArduinoStreamsManager(self._available_pins)
        if streams_manager.exec() == QDialog.DialogCode.Accepted:
            self._chosen_pins = streams_manager.checked_pins
            self.pins = self._chosen_pins
            self.par_layout.addWidget(streams_manager.get_checked_pins())

    def arduino_log_manager(self):
        if not self._available_pins:
            QMessageBox.critical(
                self,
                "No Arduino Board Selected",
                "Please select an Arduino board before adding streams."
            )

        log_manager = LogManager(self._chosen_pins)
        if log_manager.exec() == QDialog.DialogCode.Accepted:
            self._chosen_logs = log_manager.chosen_log
            self.logs = self._chosen_logs
            self.par_layout.addWidget(log_manager.get_chosen_log())
