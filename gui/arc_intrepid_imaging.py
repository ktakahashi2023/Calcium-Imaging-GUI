import os

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QMainWindow, QDialog, QMessageBox, QToolBar, QDockWidget

from .main_window import (
    GaborMapping,
    PrepareMask,
    SelectFolderDialog,
    SelectFolderPrepareMask,
    AnalyzedGaborWidget,
    WelcomingCentralWidget,
    AnalyzedRetinotopyWidget,
    RetinotopicMapping,
    VisualizationFileError
)
from .menu_bar import MainWindowMenuBar


class ArcIntrepidImaging(QMainWindow):
    retinotopic_analyses_data: None
    gabor_analyses_data: None
    welcoming_central_widget: object
    gabor_mapping_widget: object
    analyzed_gabor_widget: object
    arduino_logger_widget: object
    analyzed_retinotopy_widget: object
    retinotopic_mapping_widget: object

    def __init__(self):
        super().__init__()

        self.setWindowIcon(QIcon(
            os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                '/icons',
                'uva_icon.png')
        )
        )
        self.menu_bar: object = MainWindowMenuBar()
        self.setMenuBar(self.menu_bar)
        self.menu_bar.files_menu.main_action.triggered.connect(self.back_to_main)
        self.menu_bar.files_menu.close_program_action.triggered.connect(self.close)

        self.setWindowTitle("ARC-INTREPID Imaging")

        self.init_gui()

    def init_gui(self):

        self.welcoming_central_widget = WelcomingCentralWidget()

        self.setCentralWidget(self.welcoming_central_widget)

        self.gabor_mapping_widget = GaborMapping()
        self.analyzed_gabor_widget = AnalyzedGaborWidget()
        self.analyzed_retinotopy_widget = AnalyzedRetinotopyWidget()
        self.retinotopic_mapping_widget = RetinotopicMapping()
        self.prepare_mask_widget = PrepareMask()

        self.gabor_analyses_data: None = None
        self.retinotopic_analyses_data: None = None

        self.welcoming_central_widget.button_open_gabor_mapping.clicked.connect(
            self.open_gabor_mapping
        )

        self.welcoming_central_widget.button_open_retinotopic_mapping.clicked.connect(
            self.open_retinotopic_mapping
        )

        self.welcoming_central_widget.button_open_analyzed_gabor.clicked.connect(
            self.open_analyzed_gabor
        )

        self.welcoming_central_widget.button_open_analyzed_retinotopy.clicked.connect(
            self.open_analyzed_retinotopy
        )

        self.welcoming_central_widget.button_open_prepare_mask.clicked.connect(
            self.open_prepare_mask
        )

        self.setCentralWidget(self.welcoming_central_widget)

    def open_gabor_mapping(self):
        select_folder_dialog = SelectFolderDialog(self.gabor_mapping_widget, ttl=False)
        if select_folder_dialog.exec() == QDialog.DialogCode.Accepted:

            analyses_output = self.gabor_mapping_widget.start_analyses(
                experiment_directory=select_folder_dialog.folder_to_analyses,
                experiment_parameters=select_folder_dialog.experiment_parameters,
            )

            if analyses_output is False:
                QMessageBox.information(self, "Information", "Analysis was canceled.")
            else:
                self.setCentralWidget(self.gabor_mapping_widget)
                self.gabor_analyses_data = analyses_output
                self.open_analyzed_gabor()

    def open_retinotopic_mapping(self):

        select_folder_dialog = SelectFolderDialog(self.retinotopic_mapping_widget, ttl=True)
        if select_folder_dialog.exec() == QDialog.DialogCode.Accepted:

            analyses_output = self.retinotopic_mapping_widget.start_analyses(
                ttl_directory=select_folder_dialog.ttl_folder,
                wfield_directory=select_folder_dialog.folder_to_analyses,
                experiment_parameters=select_folder_dialog.experiment_parameters
            )

            if analyses_output is False:
                QMessageBox.information(self, "Information", "Analysis was canceled.")
            else:
                self.setCentralWidget(self.retinotopic_mapping_widget)
                self.retinotopic_analyses_data = analyses_output
                self.open_analyzed_retinotopy()

    def open_analyzed_gabor(self):
        try:
            self.showMaximized()
            self.analyzed_gabor_widget.init_visualization(
                stack_time_aligned=self.gabor_analyses_data
            )
            self.setCentralWidget(self.analyzed_gabor_widget.window)
            self.addDockWidget(
                Qt.DockWidgetArea.BottomDockWidgetArea,
                self.analyzed_gabor_widget.playback_controls
            )
            self.addDockWidget(
                Qt.DockWidgetArea.TopDockWidgetArea,
                self.analyzed_gabor_widget.top_dock_widget
            )
        except VisualizationFileError:
            self.back_to_main()

    def open_analyzed_retinotopy(self):
        try:
            self.showMaximized()
            self.analyzed_retinotopy_widget.init_visualization(
                stack_time_aligned=self.retinotopic_analyses_data,
            )
            self.setCentralWidget(self.analyzed_retinotopy_widget.window)
            self.addDockWidget(
                Qt.DockWidgetArea.BottomDockWidgetArea,
                self.analyzed_retinotopy_widget.playback_controls
            )
        except VisualizationFileError:
            self.back_to_main()

    def open_prepare_mask(self):
        dialog = SelectFolderPrepareMask(self.prepare_mask_widget)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            gabor_mask_path, retinotopic_map_path = dialog.get_selected_files()
            self.prepare_mask_widget.prepare_mask(
                gabor_mask_path=gabor_mask_path,
                retinotopic_mask_path=retinotopic_map_path,
            )

            self.setCentralWidget(self.prepare_mask_widget.window())

    def back_to_main(self):
        for toolbar in self.findChildren(QToolBar):
            self.removeToolBar(toolbar)

        for dock in self.findChildren(QDockWidget):
            self.removeDockWidget(dock)

        self.init_gui()
