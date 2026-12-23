import importlib
import os
import sys
from pathlib import Path

import numpy as np
import yaml
from PyQt6.QtWidgets import QDialog, QPushButton, QDoubleSpinBox, QSpinBox, QVBoxLayout, QHBoxLayout, QWidget

from .defaults import Defaults


class DefaultsDialog(QDialog):
    """
    N.B.: this class is constructed everytime is called instead of being a singleton, this is
    implemented to allow the modification of the parameters during the execution of the program,
    instead of having to restart the program to see the changes.
    """

    def __init__(self, parent: object, gabor_or_retinotopy: str):
        super().__init__(parent)
        self._widget_list: list | None = None

        if gabor_or_retinotopy == 'gabor':
            self.custom_file: str = 'gabor_mapping_custom.yaml'
            self.factory_file: str = 'gabor_mapping_factory.yaml'

        elif gabor_or_retinotopy == 'retinotopy':
            self.custom_file: str = 'retinotopy_mapping_custom.yaml'
            self.factory_file: str = 'retinotopy_mapping_factory.yaml'

        self.gabor_or_retinotopy: str = gabor_or_retinotopy

        self.defaults: object = Defaults(
            custom_file=self.custom_file,
            factory_file=self.factory_file
        )

        self._box_dropdown_list: list = []
        self._widget_list: list = []

        self.setup_widgets()
        self.setup_layout()

    def setup_widgets(self):
        for default in self.defaults._defaults_list:
            attr = getattr(self.defaults, default)

            if attr['double']:
                box = QDoubleSpinBox()
            else:
                box = QSpinBox()

            if attr['range'] is not None:
                box.setRange(*attr['range'])
            else:
                box.setMaximum(2_147_483_647)

            box.setValue(attr['default'])

            box.setPrefix(f"{attr['prefix']}:  ")

            if attr['decimals'] is not None:
                box.setDecimals(attr['decimals'])

            self._widget_list.append(default)
            setattr(self, default, box)

    def setup_layout(self):
        if len(self._widget_list) > 8:
            outer_layout = QHBoxLayout()
            for i in range(np.ceil(len(self._widget_list)/8).astype('int32')):
                # 8 is arbitrary, and it is based on the fact that a QVBox of length 8 looks ok
                _widget = QWidget()
                layout = QVBoxLayout()
                for widget in self._widget_list[i*8:i*8+8]:
                    layout.addWidget(getattr(self, widget))
                    _widget.setLayout(layout)
                outer_layout.addWidget(_widget)

        else:
            outer_layout = QVBoxLayout()
            for widget in self._widget_list:
                outer_layout.addWidget(getattr(self, widget))
        self.setLayout(outer_layout)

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

        self.layout().addWidget(self.reset_defaults_button)
        self.layout().addWidget(self.confirm_button)

    def _accept_modify_custom(self):
        experiment_parameters: dict = {}
        for widget in self._widget_list:
            experiment_parameters[widget] = getattr(self, widget).value()
        self.experiment_parameters: dict = experiment_parameters
        self.accept()

    def _accept_new_defaults(self):
        current_script_path = Path(__file__)
        project_root = current_script_path.parents[0]
        file_path = os.path.join(
            project_root,
            self.custom_file
        )

        os.makedirs(os.path.dirname(file_path), exist_ok=True)

        new_defaults = {}

        for default in self.defaults._defaults_list:
            attr = getattr(self.defaults, default)
            attr['default'] = getattr(self, default).value()
            new_defaults[default] = attr

        with open(file_path, 'w') as file:
            yaml.dump(new_defaults, file)

        sys.path.insert(0, str(project_root))
        importlib.reload(importlib.import_module('gui.defaults'))

        self.accept()

    def reset_defaults_window_custom(self):
        """
        Reset the experiment parameters to the default values
        """
        for widget in self._widget_list:
            getattr(self, widget).setValue(getattr(self.defaults, widget)['default'])

    def reset_factory_defaults(self):
        """
        Reset the experiment parameters to the factory default values
        """
        factory_defaults = self.defaults.factory_defaults
        for widget in self._widget_list:
            getattr(self, widget).setValue(factory_defaults[widget]['default'])
