import importlib
import os
import sys
from pathlib import Path

import yaml
from PyQt6.QtWidgets import QDialog, QPushButton, QDoubleSpinBox, QSpinBox, QGridLayout

from .gabor_defaults import GaborDefaults
from .retinotopy_defaults import RetinotopyDefaults


class DefaultsDialog(QDialog):
    def __init__(self, parent, gabor_or_retinotopy):
        super().__init__(parent)
        if gabor_or_retinotopy == 'gabor':
            self.defaults = GaborDefaults(
                custom_file='experiment_parameters_custom.yaml',
                factory_file='gabor_mapping_factory.yaml'
            )

        elif gabor_or_retinotopy == 'retinotopy':
            
            self.defaults = RetinotopyDefaults(
                custom_file='retinotopy_mapping_custom.yaml',
                factory_file='retinotopy_mapping_factory.yaml'
            )

        self.setup_widgets()
        self.setup_layout()

    def setup_widgets(self):
        self.camera_sampling_rate = QDoubleSpinBox()
        self.camera_sampling_rate.setValue(self.defaults.CAMERA_SAMPLING_RATE)
        self.camera_sampling_rate.setDecimals(1)
        self.camera_sampling_rate.setPrefix("Camera sampling rate (Hz): ")

        self.analog_sampling_rate = QDoubleSpinBox()
        self.analog_sampling_rate.setRange(0, 10000)
        self.analog_sampling_rate.setValue(self.defaults.ANALOG_SAMPLING_RATE)
        self.analog_sampling_rate.setDecimals(2)
        self.analog_sampling_rate.setPrefix("Analog sampling rate (Hz): ")

        self.stimulus_line = QSpinBox()
        self.stimulus_line.setValue(self.defaults.STIMULUS_LINE)
        self.stimulus_line.setPrefix("Stimulus line: ")

        self.blue_line = QSpinBox()
        self.blue_line.setValue(self.defaults.BLUE_LINE)
        self.blue_line.setPrefix("Blue line: ")

        self.violet_line = QSpinBox()
        self.violet_line.setValue(self.defaults.VIOLET_LINE)
        self.violet_line.setPrefix("Violet line: ")

        self.kernel_smoothing_factor = QSpinBox()
        self.kernel_smoothing_factor.setValue(self.defaults.KERNEL_SMOOTHING_FACTOR)
        self.kernel_smoothing_factor.setPrefix("Kernel smoothing factor for Hemodinamic Correction: ")

    def setup_layout(self):
        layout = QGridLayout()
        layout.addWidget(self.camera_sampling_rate, 0, 0)
        layout.addWidget(self.analog_sampling_rate, 1, 0)
        layout.addWidget(self.stimulus_line, 2, 0)
        layout.addWidget(self.blue_line, 3, 0)
        layout.addWidget(self.violet_line, 4, 0)
        layout.addWidget(self.kernel_smoothing_factor, 5, 0)
        self.setLayout(layout)

    @classmethod
    def for_menu_bar(cls, parent, retinotopy_or_gabor):
        dialog = cls(parent, retinotopy_or_gabor)
        dialog.setWindowTitle("Modify Default Experiment Parameters")
        dialog.add_specific_buttons(dialog.reset_factory_defaults, dialog._accept_new_defaults)
        return dialog

    @classmethod
    def for_gabor_analyses(cls, parent, retinotopy_or_gabor):
        dialog = cls(parent, retinotopy_or_gabor)
        dialog.setWindowTitle("Modify Experiment Parameters for this analysis")
        dialog.add_specific_buttons(dialog.reset_defaults_window_custom, dialog._accept_modify_custom)
        return dialog

    def add_specific_buttons(self, reset_method, accept_method):
        self.reset_defaults_button = QPushButton("Reset Default", self)
        self.reset_defaults_button.clicked.connect(reset_method)

        self.confirm_button = QPushButton("Confirm", self)
        self.confirm_button.clicked.connect(accept_method)

        self.layout().addWidget(self.reset_defaults_button, 6, 0)
        self.layout().addWidget(self.confirm_button, 7, 0)

    def _accept_modify_custom(self):
        self.experiment_parameters = {
            "CAMERA_SAMPLING_RATE": self.camera_sampling_rate.value(),
            "ANALOG_SAMPLING_RATE": self.analog_sampling_rate.value(),
            "STIMULUS_LINE": self.stimulus_line.value(),
            "BLUE_LINE": self.blue_line.value(),
            "VIOLET_LINE": self.violet_line.value(),
            "KERNEL_SMOOTHING_FACTOR": self.kernel_smoothing_factor.value()
        }
        self.accept()

    def _accept_new_defaults(self):
        current_script_path = Path(__file__)
        project_root = current_script_path.parents[0]
        file_path = os.path.join(
            project_root,
            'experiment_parameters_custom.yaml'
        )

        os.makedirs(os.path.dirname(file_path), exist_ok=True)

        defaults = {
            "CAMERA_SAMPLING_RATE": self.camera_sampling_rate.value(),
            "ANALOG_SAMPLING_RATE": self.analog_sampling_rate.value(),
            "STIMULUS_LINE": self.stimulus_line.value(),
            "BLUE_LINE": self.blue_line.value(),
            "VIOLET_LINE": self.violet_line.value(),
            "KERNEL_SMOOTHING_FACTOR": self.kernel_smoothing_factor.value()
        }

        with open(file_path, 'w') as file:
            yaml.dump(defaults, file)

        sys.path.insert(0, str(project_root))
        importlib.reload(importlib.import_module('optogenetic_mask_curator.defaults'))

        self.accept()

    def reset_defaults_window_custom(self):
        """
        Reset the experiment parameters to the default values
        """
        self.camera_sampling_rate.setValue(self.defaults.CAMERA_SAMPLING_RATE)
        self.analog_sampling_rate.setValue(self.defaults.ANALOG_SAMPLING_RATE)
        self.stimulus_line.setValue(self.defaults.STIMULUS_LINE)
        self.blue_line.setValue(self.defaults.BLUE_LINE)
        self.violet_line.setValue(self.defaults.VIOLET_LINE)
        self.kernel_smoothing_factor.setValue(self.defaults.KERNEL_SMOOTHING_FACTOR)

    def reset_factory_defaults(self):
        """
        Reset the experiment parameters to the factory default values
        """
        factory_defaults = self.defaults.factory_defaults
        self.camera_sampling_rate.setValue(factory_defaults['CAMERA_SAMPLING_RATE'])
        self.analog_sampling_rate.setValue(factory_defaults['ANALOG_SAMPLING_RATE'])
        self.stimulus_line.setValue(factory_defaults['STIMULUS_LINE'])
        self.blue_line.setValue(factory_defaults['BLUE_LINE'])
        self.violet_line.setValue(factory_defaults['VIOLET_LINE'])
        self.kernel_smoothing_factor.setValue(factory_defaults['KERNEL_SMOOTHING_FACTOR'])
