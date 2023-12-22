from PyQt6.QtWidgets import (
    QDockWidget,
    QPushButton,
    QFileDialog,
    QVBoxLayout,
    QWidget,
    QGroupBox,
    QLineEdit,
)

from .streams_manager import ArduinoStreamsManager
from ...defaults.arduino_defaults import arduino_defaults
from ...icons import get_icon_from_resources


class ArduinoLoggerDock(QDockWidget):
    def __init__(self):

        super().__init__("Arduino Logger")

        self.setFloating(False)

        self.directory = arduino_defaults.DIRECTORY

        self.arduino_streams_manager = ArduinoStreamsManager()

        self.play_button = QPushButton()
        self.play_button.setIcon(
            get_icon_from_resources('optogenetic_mask_curator.icons', 'play_pause_icon.png')
        )
        self.play_button.setText("Start Logging")

        self.stop_button = QPushButton()
        self.stop_button.setIcon(
            get_icon_from_resources('optogenetic_mask_curator.icons', 'stop_icon.png')
        )
        self.stop_button.setText("Stop Logging")

        self.save_directory_button = QPushButton()
        self.save_directory_button.setIcon(
            get_icon_from_resources('optogenetic_mask_curator.icons', 'folder_icon.png')
        )
        self.save_directory_button.setText("Save Directory")

        self.save_directory_button.clicked.connect(self.choose_save_directory)

        self.arduino_board = QLineEdit()
        self.arduino_board.setText(str(arduino_defaults.ARDUINO_BOARD))
        self.arduino_board.setPlaceholderText("Arduino board: ")

        self.arduino_button = QPushButton()
        self.arduino_button.setIcon(
            get_icon_from_resources('optogenetic_mask_curator.icons', 'arduino_logo_icon.png')
        )
        self.arduino_button.setText("Change Arduino Streams")
        self.arduino_button.clicked.connect(self.arduino_streams_manager.show)
        # self.arduino_streams_manager.visibility_changed.connect(
        #     self.on_arduino_streams_manager_visibility_changed
        # )

        self.parameters_group_box = QGroupBox("Parameters")
        self.par_layout = QVBoxLayout()

        self.parameters_group_box.setLayout(self.par_layout)

        layout = QVBoxLayout()
        layout.addWidget(self.play_button)
        layout.addWidget(self.stop_button)
        layout.addWidget(self.save_directory_button)
        layout.addWidget(self.arduino_board)
        layout.addWidget(self.arduino_button)
        layout.addWidget(self.parameters_group_box)
        layout.addStretch(1)

        container = QWidget()
        container.setLayout(layout)
        self.setWidget(container)

    def choose_save_directory(self):
        dialog = QFileDialog.getExistingDirectory(self, "Select Directory")
        self.directory = dialog

    def on_arduino_streams_manager_visibility_changed(self, is_visible):
        # update parameters to analysis
        if not is_visible:
            for i in self.arduino_streams_manager.scrollable_layout:
                self.parameters_group_box.addWidget(i)
                self.parameters_group_box.setLayout(self.par_layout)
