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
from gui.main_window.arduino.utils.streams_manager import ArduinoStreamsManager
from gui.defaults.arduino_defaults import arduino_defaults
from gui.icons import get_icon_from_resources
from gui.main_window.arduino.utils import ArduinoMixin


class ArduinoDock(QDockWidget, ArduinoMixin):
    available_pins: dict
    chosen_arduino_board: str

    def __init__(self):

        super().__init__("Arduino Logger")

        self.setFloating(False)

        self.directory = None

        self.play_button = QPushButton()
        self.play_button.setIcon(
            get_icon_from_resources('gui.icons', 'play_pause_icon.png')
        )
        self.play_button.setText("Start Logging")
        self.play_button.clicked.connect(self.start_logging)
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
        available_boards = self.get_available_boards()
        arduino_boards_combo = QComboBox()
        arduino_boards_combo.addItems(list(map(lambda x: x.device, available_boards)))

        combo_layout = QVBoxLayout()
        combo_layout.addWidget(arduino_boards_combo)

        combo_widget = QWidget()
        combo_widget.setLayout(combo_layout)

        self.par_layout.addWidget(combo_widget)

        def on_board_selected(index):
            self.chosen_arduino_board = arduino_boards_combo.itemText(index)

        arduino_boards_combo.currentIndexChanged.connect(on_board_selected)

        self.chosen_arduino_board = arduino_boards_combo.itemText(0)
        self.available_pins: dict = self.get_available_pins(self.chosen_arduino_board)

    def arduino_streams_manager(self):
        if not hasattr(self, 'available_pins'):
            QMessageBox.critical(
                self,
                "No Arduino Board Selected",
                "Please select an Arduino board before adding streams."
            )

        streams_manager = ArduinoStreamsManager(self.available_pins)
        if streams_manager.exec() == QDialog.DialogCode.Accepted:
            self.chosen_arduino_pins = streams_manager.checked_pins
            self.par_layout.addWidget(streams_manager.get_checked_pins())

    def arduino_log_manager(self):
        if not self.available_pins:
            QMessageBox.critical(
                self,
                "No Arduino Board Selected",
                "Please select an Arduino board before adding streams."
            )

        log_manager = LogManager(self.available_pins)
        if log_manager.exec() == QDialog.DialogCode.Accepted:
            self.chosen_arduino_logs = log_manager.chosen_log
            self.par_layout.addWidget(log_manager.get_chosen_log())
