from PyQt6.QtWidgets import QVBoxLayout, QGridLayout, QWidget, QPushButton, QGroupBox

from ..constants import welcoming_central_widget


class WelcomingCentralWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("central_widget")

        self.button_open_gabor_mapping = QPushButton("New Gabor Analyses")
        self.button_open_analyzed_gabor = QPushButton("Open old Gabor Analyses")
        self.button_open_retinotopic_mapping = QPushButton("Retinotopic Mapping")
        self.button_open_analyzed_retinotopy = QPushButton("Open old Retinotopic Mapping")
        self.button_project_mask = QPushButton("Mask projection")
        self.button_arduino_logger = QPushButton("Arduino Logger")

        min_button_height = welcoming_central_widget.BUTTON_MIN_HEIGHT
        self.button_open_gabor_mapping.setMinimumHeight(min_button_height)
        self.button_open_analyzed_gabor.setMinimumHeight(min_button_height)
        self.button_open_retinotopic_mapping.setMinimumHeight(min_button_height)
        self.button_open_analyzed_retinotopy.setMinimumHeight(min_button_height)
        self.button_project_mask.setMinimumHeight(min_button_height)
        self.button_arduino_logger.setMinimumHeight(min_button_height)

        title_style = "QGroupBox::title { subcontrol-position: top center; }"

        analyzes_group_box = QGroupBox("Analyzes")
        analyzes_group_box.setStyleSheet(title_style)
        analyzes_layout = QVBoxLayout()
        analyzes_layout.addWidget(self.button_open_gabor_mapping)
        analyzes_layout.addWidget(self.button_open_retinotopic_mapping)
        analyzes_group_box.setLayout(analyzes_layout)

        visualization_group_box = QGroupBox("Visualization")
        visualization_group_box.setStyleSheet(title_style)
        visualization_layout = QVBoxLayout()
        visualization_layout.addWidget(self.button_open_analyzed_gabor)
        visualization_layout.addWidget(self.button_open_analyzed_retinotopy)
        visualization_group_box.setLayout(visualization_layout)

        utils_group_box = QGroupBox("Utils")
        utils_group_box.setStyleSheet(title_style)
        utils_layout = QVBoxLayout()
        utils_layout.addWidget(self.button_project_mask)
        utils_layout.addWidget(self.button_arduino_logger)
        utils_group_box.setLayout(utils_layout)

        buttons_layout = QGridLayout()
        buttons_layout.addWidget(analyzes_group_box, 0, 0)
        buttons_layout.addWidget(visualization_group_box, 0, 1)
        buttons_layout.addWidget(utils_group_box, 1, 0, 1, 2)
        buttons_layout.setSpacing(welcoming_central_widget.BUTTON_LAYOUT_SPACING)

        self.setLayout(buttons_layout)
