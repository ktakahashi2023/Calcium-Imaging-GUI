from PyQt6.QtWidgets import QWidget

from gui.analyses.gabor_analyses.calcium_imaging import CalciumImaging

from .utils.progress_dialog import AnalysisProgressDialog


class GaborMapping(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("GaborMappingWidget")

    def start_analyses(self, experiment_directory: str, experiment_parameters: dict, fragmented: bool, fragments: list | None, nfiles=None):
        gabor_mapping = CalciumImaging(
            experiment_directory=experiment_directory,
            stimulus_line=experiment_parameters['STIMULUS_LINE'],
            blue_line=experiment_parameters['BLUE_LINE'],
            violet_line=experiment_parameters['VIOLET_LINE'],
            camera_sampling_rate=experiment_parameters['CAMERA_SAMPLING_RATE'],
            analog_sampling_rate=experiment_parameters['ANALOG_SAMPLING_RATE'],
            kernel_smoothing_factor=experiment_parameters['KERNEL_SMOOTHING_FACTOR']
        )

        progress_dialog = AnalysisProgressDialog(self, "Gabor Mapping Analyzes")

        try:
            if fragmented:
                gabor_mapping.process_stack_gui_fragmented(
                    process_stack_callback=progress_dialog.update_progress,
                    fragments=fragments,
                    nfiles=nfiles
                )
            else:
                gabor_mapping.process_stack_gui(process_stack_callback=progress_dialog.update_progress)
        except Exception:
            progress_dialog.hide()
            raise

        if progress_dialog.wasCanceled():
            return False
        else:
            return gabor_mapping
