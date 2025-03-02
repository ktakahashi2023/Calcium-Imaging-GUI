from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QToolButton, QMenu, QColorDialog, QDockWidget, QHBoxLayout, QWidget, QPushButton

from gui.icons import get_icon_from_resources
from .publication_video_exporter import PublicationVideoExporter


class MaskCuratorTopUtils(QDockWidget, PublicationVideoExporter):
    def __init__(self, painter, drawing_history: None | list, save_directory):
        super().__init__()
        self.painter = painter
        self.save_directory = save_directory

        self.back_button = QToolButton(self)
        # self.back_button.setIcon(
        #     get_icon_from_resources('gui.icons', '')
        # )
        self.back_button.setText("Back")

        self.drawing_history_button = QToolButton(self,)
        self.drawing_history_button.setText('Draw History')
        if drawing_history is None or (isinstance(drawing_history, list) and len(drawing_history) == 0):
            drawable: bool = False
        else:
            drawable: bool = True
        print(f'Drawable: {drawable}')
        self.drawing_history_button.setEnabled(drawable)
        self.drawing_history_button.clicked.connect(self.painter.draw_history)

        save_action = QAction("Save", self)

        self.save_button = QToolButton(self)
        self.save_button.setDefaultAction(save_action)

        self.save_button.setMenu(self._create_save_menu())
        self.save_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)

        self.export_publication_video_button = QPushButton(self)
        self.export_publication_video_button.setText("Export Video")
        self.export_publication_video_button.clicked.connect(self.export_publication_video)

        self.color_picker_mask_button = QToolButton(self)
        self.color_picker_mask_button.setIcon(
            get_icon_from_resources('gui.icons', 'color_icon.png')
        )
        self.color_picker_mask_button.setText("Mask Color")
        self.color_picker_mask_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.color_picker_mask_button.clicked.connect(self.open_color_picker_mask)

        self.color_picker_contour_button = QToolButton(self)
        self.color_picker_contour_button.setIcon(
            get_icon_from_resources('gui.icons', 'color_icon.png')
        )
        self.color_picker_contour_button.setText("Contour Color")
        self.color_picker_contour_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.color_picker_contour_button.clicked.connect(self.open_color_picker_contour)

        window = QWidget()
        layout = QHBoxLayout()
        layout.addWidget(self.back_button)
        layout.addWidget(self.save_button)
        layout.addWidget(self.export_publication_video_button)
        layout.addWidget(self.drawing_history_button)
        layout.addWidget(self.color_picker_mask_button)
        layout.addWidget(self.color_picker_contour_button)
        window.setLayout(layout)
        self.setWidget(window)

    def _create_save_menu(self):
        save_menu = QMenu("Save")
        npy = QAction(self)
        npy.setText("Save NPY")
        npy.triggered.connect(lambda x: self.painter.save_image('npy'))
        save_menu.addAction(npy)
        
        tif = QAction(self)
        tif.setText("Save tif")
        tif.triggered.connect(lambda x: self.painter.save_image('tif'))
        save_menu.addAction(tif)

        png = QAction(self)
        png.setText("Save png")
        png.triggered.connect(lambda x: self.painter.save_image('png'))
        save_menu.addAction(png)
        
        jpg = QAction(self)
        jpg.setText("Save jpg")
        jpg.triggered.connect(lambda x: self.painter.save_image('jpg'))
        save_menu.addAction(jpg)

        return save_menu

    def open_color_picker_mask(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.painter.set_mask_color(color)

    def open_color_picker_contour(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.painter.set_contour_color(color)
