from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QPushButton,
    QSlider,
    QWidget,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QFileDialog, QDockWidget
)

from gui.constants import mask_curator_constants
from gui.icons import get_icon_from_resources


class MaskCuratorBottomUtils(QDockWidget):
    def __init__(self, painter, parent, intensity: bool):
        super().__init__(parent)

        self.setAllowedAreas(Qt.DockWidgetArea.BottomDockWidgetArea)

        self.setFloating(False)

        self.painter = painter
        if not intensity:
            self.generate_mask = QPushButton("Generate Mask (1)", self)

            self.accept_mask = QPushButton("Accept Mask (2)", self)
            self.accept_mask.setIcon(
                get_icon_from_resources('gui.icons', 'save_icon.png')
            )
            self.superimpose_anatomy_button = QPushButton("Superimpose to Anatomy")
            self.superimpose_anatomy_button.setIcon(
                get_icon_from_resources('gui.icons', 'brain_icon.png')
            )

            self.superimpose_anatomy_button.clicked.connect(self.open_file_dialog)
            self.generate_mask.clicked.connect(self.painter.generate_mask)
            self.accept_mask.clicked.connect(self.painter.accept_mask)
        else:
            self.accept_intensity_area = QPushButton("Accept Area", self)
            self.accept_intensity_area.setIcon(
                get_icon_from_resources('gui.icons', 'intensity_icon.png')
            )
            self.accept_intensity_area.clicked.connect(self.painter.accept_intensity_area)

        self.eraser_button = QPushButton("Eraser", self)
        self.eraser_button.setIcon(
            get_icon_from_resources('gui.icons', 'eraser_icon.png')
        )
        self.pen_size_slider = QSlider(Qt.Orientation.Horizontal)
        self.pen_size_slider.setMinimum(mask_curator_constants.PEN_SIZE_MIN)
        self.pen_size_slider.setMaximum(mask_curator_constants.PEN_SIZE_MAX)
        self.pen_size_slider.setValue(mask_curator_constants.PEN_SIZE_DEFAULT)
        self.reset_button = QPushButton("Reset")

        self.reset_button.clicked.connect(self.painter.reset_original_image)
        self.pen_size_slider.valueChanged.connect(self.change_pen_size)
        self.eraser_button.clicked.connect(self.painter.toggle_pen_eraser)

        if intensity:
            self.add_layout_intensity()
        else:
            self.add_layout()

    def open_file_dialog(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Select Image", "", "Image Files (*.jpg)")
        if file_name:
            self.painter.anatomy_projection(file_name)

    def change_pen_size(self, value):
        self.painter.set_pen_size(value)

    def add_layout_intensity(self):
        buttons_widget = QWidget()
        buttons_layout = QGridLayout(buttons_widget)
        buttons_layout.addWidget(self.accept_intensity_area, 0, 0)
        buttons_layout.addWidget(self.eraser_button, 0, 1)
        buttons_widget.setLayout(buttons_layout)

        main_widget = QWidget()
        main_layout = QHBoxLayout(main_widget)
        main_layout.addWidget(buttons_widget)
        main_layout.addWidget(QLabel("Pen Size"))
        main_layout.addWidget(self.pen_size_slider)
        main_layout.addWidget(self.reset_button)
        main_widget.setLayout(main_layout)
        self.setWidget(main_widget)

    def add_layout(self):
        buttons_widget = QWidget()
        buttons_layout = QGridLayout(buttons_widget)
        buttons_layout.addWidget(self.superimpose_anatomy_button, 0, 0)
        buttons_layout.addWidget(self.eraser_button, 0, 1)
        buttons_layout.addWidget(self.generate_mask, 1, 0)
        buttons_layout.addWidget(self.accept_mask, 1, 1)
        buttons_widget.setLayout(buttons_layout)

        main_widget = QWidget()
        main_layout = QHBoxLayout(main_widget)
        main_layout.addWidget(buttons_widget)
        main_layout.addWidget(QLabel("Pen Size"))
        main_layout.addWidget(self.pen_size_slider)
        main_layout.addWidget(self.reset_button)
        main_widget.setLayout(main_layout)
        self.setWidget(main_widget)
