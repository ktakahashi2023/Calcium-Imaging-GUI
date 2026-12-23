import os

from PyQt6.QtWidgets import QWidget

from gui.analyses import RetinotopicMapper
from .utils.progress_dialog import AnalysisProgressDialog

from .utils.retinotopic_stimulus_generation import RetinotopicStimulusGeneration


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

        try:
            direction = retinotopic_mapping.generate_maps_gui(process_stack_callback=progress_dialog.update_progress)

            stim_gen = RetinotopicStimulusGeneration(
                save_directory=os.path.join(wfield_directory, 'save_directory'),
                speed=experiment_parameters['STIMULUS_SPEED']/2,
                flicker_frequency=experiment_parameters['STIMULUS_FLICKER_FREQUENCY'],
                target_frame_rate=experiment_parameters['STIMULUS_TARGET_FRAME_RATE'],
                square_size=experiment_parameters['STIMULUS_BAR_SQUARE_SIZE'],
                downsample_rate=experiment_parameters['STIMULUS_DOWNSAMPLE_RATE'],
                distance_from_monitor=experiment_parameters['STIMULUS_DISTANCE_FROM_MONITOR'],
                monitor_height=experiment_parameters['STIMULUS_MONITOR_HEIGHT'],
                monitor_width=experiment_parameters['STIMULUS_MONITOR_WIDTH'],
                bar_short_edge=experiment_parameters['STIMULUS_BAR_SHORT_EDGE'],
                monitor_resolution_x=experiment_parameters['STIMULUS_MONITOR_RESOLUTION_X'],
                monitor_resolution_y=experiment_parameters['STIMULUS_MONITOR_RESOLUTION_Y'],
                baseline_duration=experiment_parameters['STIMULUS_BASELINE_DURATION'],
                camera_sampling_rate=experiment_parameters['CAMERA_SAMPLING_RATE'],
                directions=direction['order']
            )

            stim_gen.generate_retinotopic_map(direction['length'])
        except Exception:
            progress_dialog.hide()
            raise

        if progress_dialog.wasCanceled():
            return False
        else:
            return retinotopic_mapping
