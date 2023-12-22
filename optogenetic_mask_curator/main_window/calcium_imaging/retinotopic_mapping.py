from PyQt6.QtWidgets import QWidget

from .utils.progress_dialog import AnalysisProgressDialog

from calcium_imaging import RetinotopicMapper


class RetinotopicMapping(QWidget):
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

        progress_dialog = AnalysisProgressDialog(self, "Retinotopic Mapping Analyzes")

        retinotopic_mapping.generate_maps_gui(process_stack_callback=progress_dialog.update_progress)

        if progress_dialog.wasCanceled():
            return False
        else:
            return retinotopic_mapping
