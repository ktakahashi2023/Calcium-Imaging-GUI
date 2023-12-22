from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QToolBar, QPushButton, QSlider, QWidget, QGridLayout, QHBoxLayout, QLabel, QFileDialog

from optogenetic_mask_curator.constants import mask_curator_constants
from optogenetic_mask_curator.icons import get_icon_from_resources


class BottomUtils(QToolBar):
    def __init__(self, painter):
        super().__init__("Curation Utils")
        self.setMovable(False)
        self.setFloatable(False)
        self.painter = painter

        self.toggle_color_button = QPushButton("White Pen")

        self.color_picker_button = QPushButton("Change Frame Color", self)

        self.superimpose_button = QPushButton("Superimpose to Stack")

        self.superimpose_colormap_button = QPushButton("Superimpose to Colormap")

        self.superimpose_anatomy_button = QPushButton("Superimpose to Anatomy")

        self.pen_size_slider = QSlider(Qt.Orientation.Horizontal)
        self.pen_size_slider.setMinimum(mask_curator_constants.PEN_SIZE_MIN)
        self.pen_size_slider.setMaximum(mask_curator_constants.PEN_SIZE_MAX)
        self.pen_size_slider.setValue(mask_curator_constants.PEN_SIZE_DEFAULT)

        self.reset_button = QPushButton("Reset")

        self.add_icons()

        self.add_layout()

        self.add_connections()

    def toggle_pen_color(self):
        if self.toggle_color_button.text() == "White Pen":
            self.painter.set_pen_color(Qt.GlobalColor.white)
            self.toggle_color_button.setText("Black Pen")
        else:
            self.painter.set_pen_color(Qt.GlobalColor.black)
            self.toggle_color_button.setText("White Pen")

    def open_file_dialog(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Select Image", "", "Image Files (*.jpg)")
        if file_name:
            self.painter.anatomy_projection(file_name)

    def change_pen_size(self, value):
        self.painter.set_pen_size(value)

    def add_icons(self):
        self.superimpose_button.setIcon(
            get_icon_from_resources('optogenetic_mask_curator.icons', 'stack_icon.png')
        )
        self.superimpose_colormap_button.setIcon(
            get_icon_from_resources('optogenetic_mask_curator.icons', 'colormap_icon.png')
        )
        self.superimpose_anatomy_button.setIcon(
            get_icon_from_resources('optogenetic_mask_curator.icons','brain_icon.png')
        )

    def add_layout(self):
        buttons_widget = QWidget()
        buttons_layout = QGridLayout(buttons_widget)
        buttons_layout.addWidget(self.toggle_color_button, 0, 0, 1, 2)
        buttons_layout.addWidget(self.color_picker_button, 0, 2)
        buttons_layout.addWidget(self.superimpose_button, 1, 0)
        buttons_layout.addWidget(self.superimpose_colormap_button, 1, 1)
        buttons_layout.addWidget(self.superimpose_anatomy_button, 1, 2)
        buttons_widget.setLayout(buttons_layout)

        main_widget = QWidget()
        main_layout = QHBoxLayout(main_widget)
        main_layout.addWidget(buttons_widget)
        main_layout.addWidget(QLabel("Pen Size"))
        main_layout.addWidget(self.pen_size_slider)
        main_layout.addWidget(self.reset_button)
        main_widget.setLayout(main_layout)

        self.addWidget(main_widget)

    def add_connections(self):
        self.superimpose_anatomy_button.clicked.connect(self.open_file_dialog)
        self.reset_button.clicked.connect(self.painter.reset_original_image)
        self.pen_size_slider.valueChanged.connect(self.change_pen_size)
        self.superimpose_colormap_button.clicked.connect(self.painter.colormap_projection)
        self.color_picker_button.clicked.connect(self.painter.change_frame_color)
        self.toggle_color_button.clicked.connect(self.toggle_pen_color)
