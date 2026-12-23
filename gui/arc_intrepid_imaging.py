import os
import traceback

import numpy as np
import numpy.typing as npt

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QImage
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
from .main_window.calcium_imaging.utils.mask_curator import MaskCurator
from .menu_bar import MainWindowMenuBar


class ArcIntrepidImaging(QMainWindow):
    """
    Entry class for GUI
    """
    current_position: int | None
    process_type: None
    analyzed_folder: None
    retinotopic_analyses_data: None
    gabor_analyses_data: None
    mask_curator_drawing_history: None
    fragmented: None
    welcoming_central_widget: object
    gabor_mapping_widget: object
    analyzed_gabor_widget: object
    arduino_logger_widget: object
    analyzed_retinotopy_widget: object
    retinotopic_mapping_widget: object
    prepare_mask_widget: object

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

        self.showMaximized()

        self.init_gui()

    def init_gui(self):

        self.welcoming_central_widget = WelcomingCentralWidget()

        self.setCentralWidget(self.welcoming_central_widget)

        self.gabor_mapping_widget = GaborMapping()
        self.analyzed_gabor_widget = AnalyzedGaborWidget()
        self.analyzed_retinotopy_widget = AnalyzedRetinotopyWidget()
        self.retinotopic_mapping_widget = RetinotopicMapping()
        self.prepare_mask_widget = PrepareMask()

        self.current_position: int | None = None
        self.gabor_analyses_data: None = None
        self.retinotopic_analyses_data: None = None
        self.analyzed_folder: None = None
        self.mask_curator_drawing_history: None | list = None
        self.fragmented: None | bool = None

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

            self.fragmented = select_folder_dialog.fragmented

            frag = np.array(self.fragmented, dtype=np.bool_)
            save_path = os.path.join(select_folder_dialog.folder_to_analyses, 'save_directory')
            os.makedirs(save_path, exist_ok=True)
            np.save(os.path.join(save_path, 'fragmentation_info.npy'), frag)

            try:
                analyses_output = self.gabor_mapping_widget.start_analyses(
                    experiment_directory=select_folder_dialog.folder_to_analyses,
                    experiment_parameters=select_folder_dialog.experiment_parameters,
                    fragmented=select_folder_dialog.fragmented,
                    fragments=select_folder_dialog.fragments,
                    nfiles=select_folder_dialog.nfiles
                )
            except Exception as error:
                self._show_analysis_error(error)
                return

            if analyses_output is False:
                QMessageBox.information(self, "Information", "Analysis was canceled.")
            else:
                self.setCentralWidget(self.gabor_mapping_widget)
                self.gabor_analyses_data = analyses_output
                self.open_analyzed_gabor()

    def open_retinotopic_mapping(self):

        select_folder_dialog = SelectFolderDialog(self.retinotopic_mapping_widget, ttl=True)
        if select_folder_dialog.exec() == QDialog.DialogCode.Accepted:

            try:
                analyses_output = self.retinotopic_mapping_widget.start_analyses(
                    ttl_directory=select_folder_dialog.ttl_folder,
                    wfield_directory=select_folder_dialog.folder_to_analyses,
                    experiment_parameters=select_folder_dialog.experiment_parameters
                )
            except Exception as error:
                self._show_analysis_error(error)
                return

            if analyses_output is False:
                QMessageBox.information(self, "Information", "Analysis was canceled.")
            else:
                self.setCentralWidget(self.retinotopic_mapping_widget)
                self.retinotopic_analyses_data = analyses_output
                self.open_analyzed_retinotopy()

    def _show_analysis_error(self, error: Exception):
        traceback.print_exc()
        QMessageBox.critical(
            self,
            "Error",
            f"The analysis stopped because of an error:\n{type(error).__name__}: {error}"
        )

    def open_analyzed_gabor(self):
        try:
            if self.analyzed_folder:
                self.analyzed_gabor_widget.init_visualization(
                    stack_time_aligned=self.analyzed_folder,
                    overrun_check=True
                )
            else:
                self.analyzed_gabor_widget.init_visualization(
                    stack_time_aligned=self.gabor_analyses_data
                )

            self.analyzed_folder = self.analyzed_gabor_widget.save_directory

            self.setCentralWidget(self.analyzed_gabor_widget.window)
            self.addDockWidget(
                Qt.DockWidgetArea.BottomDockWidgetArea,
                self.analyzed_gabor_widget.playback_controls
            )
            self.addDockWidget(
                Qt.DockWidgetArea.TopDockWidgetArea,
                self.analyzed_gabor_widget.top_dock_widget
            )
            self.analyzed_gabor_widget.open_mask_curator_signal.connect(self.open_mask_curator)
            self.analyzed_gabor_widget.intensity_analyzer_signal.connect(self.open_intensity_analyzer)
        except VisualizationFileError:
            self.back_to_main()

    def open_analyzed_retinotopy(self):
        try:
            if self.analyzed_folder:
                self.analyzed_retinotopy_widget.init_visualization(
                    stack_time_aligned=self.analyzed_folder,
                    overrun_check=True
                )
            else:
                self.analyzed_retinotopy_widget.init_visualization(
                    stack_time_aligned=self.retinotopic_analyses_data,
                )

            self.analyzed_folder = self.analyzed_retinotopy_widget.save_directory

            self.setCentralWidget(self.analyzed_retinotopy_widget.window)
            self.addDockWidget(
                Qt.DockWidgetArea.BottomDockWidgetArea,
                self.analyzed_retinotopy_widget.playback_controls
            )

            self.analyzed_retinotopy_widget.open_mask_curator_signal.connect(self.open_mask_curator)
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

    def open_intensity_analyzer(
            self,
            video_frame_colormap: QImage,
            process_type: str,
            current_position,
            save_directory: str
    ):
        for dock in self.findChildren(QDockWidget):
            self.removeDockWidget(dock)

        self.process_type: str = process_type  # DO NOT REMOVE. This is used in ArcIntrepidImaging.back_from_mask_curator
        # to go back from visualization (and create a new instance of the widget in use

        self.current_position: int = current_position  # this is used in back_from_mask_curator to return to the
        # last timestamp

        self.intensity_analyzer_window: object = MaskCurator(
            video_frame_colormap=video_frame_colormap,
            retinotopy_or_gabor='intensity',
            save_directory=save_directory,
            drawing_history=self.mask_curator_drawing_history
        )

        self.intensity_analyzer_window.top_utils.back_button.clicked.connect(self.back_from_mask_curator)

        # self.intensity_analyzer_window.painter.drawing_history_signal.connect(self._update_drawing_history)

        self.setCentralWidget(
            self.intensity_analyzer_window.painter
        )
        self.addDockWidget(
            Qt.DockWidgetArea.TopDockWidgetArea,
            self.intensity_analyzer_window.top_utils
        )
        self.addDockWidget(
            Qt.DockWidgetArea.BottomDockWidgetArea,
            self.intensity_analyzer_window.bottom_utils
        )

    def open_mask_curator(
            self,
            video_frame_colormap: QImage,
            process_type: str,
            current_position,
            save_directory: str
    ):
        if self.fragmented is None:
            filepath: str = os.path.join(self.analyzed_folder, 'fragmentation_info.npy')
            if not os.path.exists(filepath):
                self.fragmented = False
            else:
                self.fragmented: npt.NDArray[np.bool_] = np.load(filepath)
        else:
            pass

        if self.fragmented:
            self.fragmented: bool = True
            if isinstance(self.mask_curator_drawing_history, list): # is None
                pass
            else:
                self.mask_curator_drawing_history = []
        else:
            self.fragmented: bool = False
            pass  # self.mask_curator_drawing_history will be None, handled within MaskCurator

        for dock in self.findChildren(QDockWidget):
            self.removeDockWidget(dock)

        self.process_type: str = process_type

        self.current_position: int = current_position  # this is used in back_from_mask_curator to return to the
        # last timestamp

        self.mask_curator_window: object = MaskCurator(
            video_frame_colormap=video_frame_colormap,
            retinotopy_or_gabor=process_type,
            save_directory=save_directory,
            drawing_history=self.mask_curator_drawing_history
        )

        self.mask_curator_window.top_utils.back_button.clicked.connect(self.back_from_mask_curator)

        self.mask_curator_window.painter.drawing_history_signal.connect(self._update_drawing_history)

        self.setCentralWidget(
            self.mask_curator_window.painter
        )
        self.addDockWidget(
            Qt.DockWidgetArea.TopDockWidgetArea,
            self.mask_curator_window.top_utils
        )
        self.addDockWidget(
            Qt.DockWidgetArea.BottomDockWidgetArea,
            self.mask_curator_window.bottom_utils
        )

    def _update_drawing_history(self, new_history: list):
        self.mask_curator_drawing_history.append(new_history)

    def back_from_mask_curator(self):
        process_type: str = self.process_type
        del self.process_type

        for dock in self.findChildren(QDockWidget):
            self.removeDockWidget(dock)

        match process_type:
            case 'gabor':
                del self.analyzed_gabor_widget
                self.analyzed_gabor_widget = AnalyzedGaborWidget()
                self.open_analyzed_gabor()
            case 'retinotopy':
                del self.analyzed_retinotopy_widget
                self.analyzed_retinotopy_widget = AnalyzedRetinotopyWidget()
                self.open_analyzed_retinotopy()
            case _:
                raise ValueError

    def back_to_main(self):
        for toolbar in self.findChildren(QToolBar):
            self.removeToolBar(toolbar)

        for dock in self.findChildren(QDockWidget):
            self.removeDockWidget(dock)

        self.init_gui()
