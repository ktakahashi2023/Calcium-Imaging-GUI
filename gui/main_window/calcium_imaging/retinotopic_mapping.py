import os
import yaml

from PyQt6.QtWidgets import QWidget


from .utils.progress_dialog import AnalysisProgressDialog

from gui.analyses import RetinotopicMapper


class RetinotopicMapping(QWidget):
    code_per_direction: dict[str, str] = {
        "left2right": "L2R",
        "right2left": "R2L",
        "top2bottom": "U2B",
        "bottom2top": "B2U",
    }

    def __init__(self):
        super().__init__()
        self.setObjectName("RetinotopicMappingWidget")

    def start_analyses(self, ttl_directory: str, wfield_directory: str, experiment_parameters: dict):
        retinotopic_mapping = RetinotopicMapper(
            ttl_directory=ttl_directory,
            wfield_directory=wfield_directory,
            stimulus_line=experiment_parameters['STIMULUS_LINE'],
            blue_line=experiment_parameters['BLUE_LINE'],
            violet_line=experiment_parameters['VIOLET_LINE'],
            camera_sampling_rate=experiment_parameters['CAMERA_SAMPLING_RATE'],
            analog_sampling_rate=experiment_parameters['ANALOG_SAMPLING_RATE'],
            kernel_smoothing_factor=experiment_parameters['KERNEL_SMOOTHING_FACTOR']
        )

        retinotopic_info: dict = dict(item for item in experiment_parameters.items() if 'STIMULUS' in item[0])

        progress_dialog = AnalysisProgressDialog(self, "Retinotopic Mapping Analyzes")

        direction_order = retinotopic_mapping.generate_maps_gui(process_stack_callback=progress_dialog.update_progress)

        directions: list[str] = []
        for direction in direction_order:
            directions.append(self.code_per_direction[direction])

        retinotopic_info['directions'] = directions

        with open(os.path.join(wfield_directory, 'save_directory', "retinotopic_info.yaml"), 'w') as file:
            yaml.dump(retinotopic_info, file)

        if progress_dialog.wasCanceled():
            return False
        else:
            return retinotopic_mapping
