import glob as glb
import os

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget, QLabel,
    QGridLayout, QDialog,
    QPushButton, QMessageBox,
    QFileDialog, QVBoxLayout,
    QSpinBox, QSlider, QHBoxLayout
)
from scipy.io import loadmat

from gui.analyses.mixins import ImportMixin
from ....constants import gabor_mapping_widget_constants
from ....defaults.defaults_dialog import DefaultsDialog


class RecordingInfoWidget(QWidget):
    def __init__(self, ttl):
        super().__init__()
        self.folder_label = QLabel("No folder selected", self)
        if ttl:
            self.ttl_label = QLabel("No TTL folder selected", self)
        else:
            pass
        self.n_trials_label = QLabel("Number of trials: N.A.", self)
        self.trials_validity_status_label = QLabel("Trials validity status: N.A.", self)
        self.image_dimensions_label = QLabel("Image dimensions: N.A.", self)
        self.baseline_duration_label = QLabel("Baseline duration: N.A.", self)

        folder_widget = QWidget()
        folder_layout = QGridLayout()
        folder_layout.addWidget(self.folder_label, 0, 0)
        if ttl:
            folder_layout.addWidget(self.ttl_label, 1, 0)
        else:
            pass
        folder_widget.setLayout(folder_layout)

        layout = QGridLayout()
        layout.addWidget(folder_widget, 0, 0, 1, 2)
        layout.addWidget(self.n_trials_label, 1, 0)
        layout.addWidget(self.trials_validity_status_label, 2, 0)
        layout.addWidget(self.image_dimensions_label, 1, 1)
        layout.addWidget(self.baseline_duration_label, 2, 1)
        self.setLayout(layout)


class FragmentedDialog(QDialog, ImportMixin):
    def __init__(self, parent, folder_to_analyses):
        super().__init__(parent)

        self.files, self.len_files = self._get_len_files(
            list(self._get_filepaths(folder_to_analyses)),
        )
        self.fragments = []

        self.tick_interval: int = 20

        self.slider_label = QLabel('Fragment')

        self.slider = QSlider(parent=self, orientation=Qt.Orientation.Horizontal)
        self.slider.TickPosition(self.slider.TickPosition)
        self.slider.setTickInterval(self.tick_interval)
        self.slider.setTickInterval(20)

        self.slider.setMaximum(self.len_files)
        self.slider.setMinimum(10)
        self.slider.valueChanged.connect(self._on_value_changed)

        self.accept_button = QPushButton('Accept')
        self.accept_button.clicked.connect(self._FragmentedDialog__accept)

        layout = QGridLayout()

        layout.addWidget(self.slider_label, 0, 0)
        layout.addWidget(self.slider, 0, 1)

        layout.setColumnStretch(0, 1)
        layout.setColumnStretch(1, 3)

        layout.addWidget(self.accept_button, 1, 0, 1, 2)

        layout.setRowStretch(0, 0)
        layout.setRowStretch(1, 1)

        self.setLayout(layout)

    def _on_value_changed(self, new_value):
        self.tick_interval = new_value
        self.slider.setTickInterval(new_value)

    def __accept(self):
        self.fragmented = True
        self.fragments = list(zip(*[iter(self.files)]*self.tick_interval))

        self.accept()

    @staticmethod
    def _get_len_files(files):
        length = len(files)
        if length % 2 == 0:
            return files, length
        else:
            return files[:-1], length-1


class SelectFolderDialog(QDialog, ImportMixin):
    def __init__(self, parent: QWidget, ttl=False):
        super().__init__(parent)

        self.validity_status = None
        self.folder_to_analyses: str | None = None
        self.ttl_folder: str | None = None

        self.select_folder_button = QPushButton("Select Calcium Imaging Folder", self)
        self.select_folder_button.clicked.connect(self.open_folder_dialog_calcium_imaging)

        self.start_analyses_button = QPushButton("Start Analyses", self)
        self.start_analyses_button.clicked.connect(self._SelectFolderDialog__accept)

        self.fragmented_button = QPushButton('Fragmented')
        self.fragmented_button.clicked.connect(self.fragmented_dialog)

        self.modify_experiment_parameters_button = QPushButton("Modify params", self)
        self.modify_experiment_parameters_button.clicked.connect(self.modify_experiment_parameters_dialog)

        self.recording_info_widget = RecordingInfoWidget(ttl)

        self.fragmented = False
        self.fragments = None

        layout = QGridLayout()
        layout.addWidget(self.recording_info_widget, 0, 0, 1, 2)
        if ttl:
            self.retinotopy = True
            self.select_ttl_button = QPushButton("Select TTL Folder", self)
            self.select_ttl_button.clicked.connect(self._open_folder_dialog_ttl)

            layout.addWidget(self.select_folder_button, 1, 0)
            layout.addWidget(self.modify_experiment_parameters_button, 1, 1)
            layout.addWidget(self.select_ttl_button, 2, 0)
            layout.addWidget(self.start_analyses_button, 3, 0, 1, 2)
        else:
            self.retinotopy = False
            layout.addWidget(self.select_folder_button, 1, 0)
            layout.addWidget(self.modify_experiment_parameters_button, 1, 1)
            layout.addWidget(self.fragmented_button, 1, 2)
            layout.addWidget(self.start_analyses_button, 2, 0, 1, 3)

        self.setLayout(layout)
        self.setWindowTitle("Select Folder for analysis")
        self.setFixedSize(
            gabor_mapping_widget_constants.WIDGET_SIZE[0],
            gabor_mapping_widget_constants.WIDGET_SIZE[1]
        )

    def __accept(self):
        if self.folder_to_analyses is None:
            QMessageBox.critical(self, "Error", "No folder selected")
            return

        if self.retinotopy and self.ttl_folder is None:
            QMessageBox.critical(self, "Error", "No TTL folder selected")
            return

        if self.validity_status != "Valid":
            validity_box = QMessageBox(
                QMessageBox.Icon.Warning,
                "Warning",
                "Some files are likely missing. Please check the validity status. "
                "If you want to proceed anyway, press Analyze",
                parent=self
            )
            analyze_button = validity_box.addButton("Analyze", QMessageBox.ButtonRole.AcceptRole)
            validity_box.addButton(QMessageBox.StandardButton.Cancel)
            validity_box.exec()
            if validity_box.clickedButton() is not analyze_button:
                return

        if not hasattr(self, 'experiment_parameters'):
            if self.retinotopy:
                self.experiment_parameters = DefaultsDialog(self, gabor_or_retinotopy='retinotopy').defaults.defaults
            else:
                self.experiment_parameters = DefaultsDialog(self, gabor_or_retinotopy='gabor').defaults.defaults

        self.accept()

    def fragmented_dialog(self):
        if self.folder_to_analyses is not None and self.validity_status == 'Valid':
            dialog = FragmentedDialog(parent=self, folder_to_analyses=self.folder_to_analyses)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self.fragmented = True
                self.fragments = dialog.fragments
                self.nfiles = dialog.len_files
            else:
                self.fragmented = False
                self.fragments = []
        else:
            QMessageBox.critical(self, "Error", "No folder selected")

    def modify_experiment_parameters_dialog(self):
        if self.retinotopy:
            dialog = DefaultsDialog.for_gabor_analyses(self, retinotopy_or_gabor='retinotopy')
        else:
            dialog = DefaultsDialog.for_gabor_analyses(self, retinotopy_or_gabor='gabor')

        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.experiment_parameters = dialog.experiment_parameters

    def open_folder_dialog_calcium_imaging(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Folder for Calcium Imaging")
        if folder:
            recording_info = self.preload_for_info(folder)
            if recording_info is None:
                return
            n_trials, validity_status, image_dimensions, baseline_duration = recording_info
            self.recording_info_widget.folder_label.setText(f"Selected Calcium Imaging Folder: {folder}")
            self.recording_info_widget.n_trials_label.setText(f"Number of recordings: {n_trials}")
            self.recording_info_widget.trials_validity_status_label.setText(f"Trials validity status: {validity_status}")
            self.recording_info_widget.image_dimensions_label.setText(f"Image dimensions (Width by Height): {image_dimensions}")
            self.recording_info_widget.baseline_duration_label.setText(f"Baseline duration: {baseline_duration} frames")
            self.validity_status = validity_status
            self.nfiles = len(list(self._get_filepaths(folder)))
            self.folder_to_analyses = folder

    def _open_folder_dialog_ttl(self) -> str:
        folder = QFileDialog.getExistingDirectory(self, "Select Folder for TTL")
        if folder:
            self.recording_info_widget.ttl_label.setText(f"Selected TTL Folder: {folder}")
            self.ttl_folder = folder

    def preload_for_info(self, folder: str) -> tuple[int, str, str, int] | None:

        metadata_files = glb.glob(os.path.join(folder, '*.mat'))
        if not metadata_files:
            QMessageBox.critical(
                self,
                "Error",
                "No frameTimes .mat files were found in the selected folder."
            )
            return None

        metadata_file = loadmat(metadata_files[0])

        try:
            filepaths = list(self._get_filepaths(folder, return_filename=False))
            validity_status: str = "Valid"
            n_trials: int = len(filepaths)
            image_dimensions: str = f"{metadata_file['imgSize'][0, 0]} by {metadata_file['imgSize'][0, 1]}"
            baseline_duration: int = metadata_file['preStim'][0, 0]
            return n_trials, validity_status, image_dimensions, baseline_duration

        except NameError:
            QMessageBox.critical(
                self,
                "Error",
                "There are missing files in the present recording."
                "It means that one among analog, frameRate and imgSize files is missing."
                "for one or more trials. Please check the validity status of this recording."
                "Please check the validity status."
            )


class SelectFolderPrepareMask(QDialog):
    def __init__(self, parent: QWidget = None):
        super().__init__(parent)

        self.gabor_mask_file: str | None = None
        self.retinotopic_mask_file: str | None = None

        self.select_gabor_mask = QPushButton("Select Gabor Mask File", self)
        self.select_gabor_mask.clicked.connect(self._open_gabor_mask_file)

        self.select_retinotopic_map = QPushButton("Select Retinotopic Map File", self)
        self.select_retinotopic_map.clicked.connect(self._open_retinotopic_map_folder)

        self.start_mask_preparation = QPushButton("Start Mask Preparation", self)
        self.start_mask_preparation.clicked.connect(self.__accept)

        layout = QVBoxLayout()
        layout.addWidget(self.select_gabor_mask)
        layout.addWidget(self.select_retinotopic_map)
        layout.addWidget(self.start_mask_preparation)

        self.setLayout(layout)
        self.setWindowTitle("Select Files for Mask Preparation")
        self.setFixedSize(400, 150)

    def __accept(self):
        if not self.gabor_mask_file or not os.path.exists(self.gabor_mask_file):
            QMessageBox.critical(self, "Error", "Gabor Mask file not found. Please select a valid file.")
            return

        if not self.retinotopic_mask_file or not os.path.exists(self.retinotopic_mask_file):
            QMessageBox.critical(self, "Error", "Retinotopic Map file not found. Please select a valid file.")
            return

        self.accept()

    def _open_gabor_mask_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select Gabor Mask File", "", "NumPy Files (*.png)")
        if file_path:
            self.gabor_mask_file = file_path

    def _open_retinotopic_map_folder(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select Gabor Mask File", "", "NumPy Files (*.png)")
        if file_path:
            self.retinotopic_mask_file = file_path

    def get_selected_files(self):
        return self.gabor_mask_file, self.retinotopic_mask_file
