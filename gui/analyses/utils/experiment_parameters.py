import pandas as pd
import numpy as np


class ExperimentParameters:
    """
    A class to initialize and manage experiment parameters for data analysis in neuroscience experiments.

    This class calculates essential attributes such as the number of frames before stimulus onset 
    and the total number of frames per trial. It is designed to encapsulate all relevant parameters 
    for a neuroscience experiment involving stimuli and responses captured through various devices.

    Parameters
    ----------
    pre_stimulus_dur : np.int32
        Duration of the pre-stimulus period in seconds. This period refers to the time interval
        before the stimulus is presented to the subject.

    post_stimulus_dur : np.int32
        Duration of the post-stimulus period in seconds. This period refers to the time interval
        following the stimulus presentation.

    camera_sampling_rate : np.int32
        Sampling rate of the camera in frames per second (FPS). It determines the frequency at 
        which the camera captures data during the experiment.

    analog_sampling_rate : np.int32
        Sampling rate of analog data in samples per second (Hz). Typically set to 1000 Hz in 
        the WideFieldImager, unless modified.

    stimulus_line : np.int32
        Identifier for the stimulus channel in the analog data.

    blue_line : np.int32
        Index representing the blue stimulus channel in the analog data.

    violet_line : np.int32
        Index representing the violet stimulus channel in the analog data.

    kernel_smoothing_factor : np.int32
        Factor used for kernel smoothing operations in data analysis.

    Attributes
    ----------
    frames_before_stimulus_onset : np.int32
        Number of frames before the stimulus onset, calculated based on `pre_stimulus_dur` 
        and `camera_sampling_rate`. Represents the duration in frames prior to the stimulus.

    frames_per_trial : np.int32
        Total number of frames for each trial, calculated from `pre_stimulus_dur`, 
        `post_stimulus_dur`, and `camera_sampling_rate`. Represents the combined duration 
        in frames for both pre- and post-stimulus periods.

    Notes
    -----
    The class prohibits modification of attributes after initialization to prevent accidental 
    alteration of parameters which could lead to incorrect experiment results. Any attempt to 
    modify an attribute will raise an AttributeError.

    Examples
    --------
    >>> experiment_params = ExperimentParameters(10, 20, 30, 1000, 1, 2, 3, 5)
    >>> prnp.int32(experiment_params.frames_per_trial)
    450  # Assuming a camera_sampling_rate of 30 FPS
    """
    def __init__(
            self,
            pre_stimulus_dur: np.int32,
            post_stimulus_dur: np.int32,
            camera_sampling_rate: np.float32,
            analog_sampling_rate: np.float32,
            stimulus_line: np.int32,
            blue_line: np.int32,
            violet_line: np.int32,
            kernel_smoothing_factor: np.int32,
            flip_info: pd.DataFrame = None,
            phase_map_smoothing_factor: np.int32 = None
    ):
        self.frames_before_stimulus_onset: np.int32 = np.int32(pre_stimulus_dur * camera_sampling_rate / 2)

        self.frames_per_trial: np.int32 = np.int32((pre_stimulus_dur + post_stimulus_dur) * camera_sampling_rate / 2)

        self.pre_stimulus_dur: np.int32 = np.int32(pre_stimulus_dur)
        self.post_stimulus_dur: np.int32 = np.int32(post_stimulus_dur)

        self.camera_sampling_rate: np.float32 = np.int32(camera_sampling_rate)
        self.analog_sampling_rate: np.float32 = np.int32(analog_sampling_rate)

        self.stimulus_line: np.int32 = np.int32(stimulus_line)
        self.blue_line: np.int32 = np.int32(blue_line)
        self.violet_line: np.int32 = np.int32(violet_line)

        self.kernel_smoothing_factor: np.int32 = np.int32(kernel_smoothing_factor)

        if flip_info is None:
            pass  # this is expected in the case of processing gabor patches
        else:  # when processing data for retinotopic mapping
            self.sweep_rate = self._calculate_sweep_rates(flip_info)
            self.phase_map_smoothing_factor = np.int32(phase_map_smoothing_factor)

    def __getattr__(self, name: str):
        if name in self.__dict__:
            return self.__dict__[name]
        else:
            raise AttributeError(f"'StimuliEvents' object has no attribute '{name}'")

    def __setattr__(self, name: str, item: any):
        if hasattr(self, name):
            raise AttributeError(
                "You cannot modify values of attributes in ExperimentParameters. "
                "This was implemented in order to avoid any misuse "
                "of the routine that could lead to producing "
                "invalid results."
            )
        else:
            self.__dict__[name] = item

    @staticmethod
    def _calculate_sweep_rates(sweep_info: pd.DataFrame) -> dict[str, np.float32]:
        """
                Calculates the average sweep rates for different directions from the given sweep information.

                This method processes a DataFrame containing sweep information, groups the data by trial start
                times and directions, and calculates the average frequency of sweeps in each direction. It is
                assumed that the DataFrame contains columns 'trial_start', 'direction', 'phase', and 'datetime'.

                Parameters
                ----------
                sweep_info : pd.DataFrame
                    A DataFrame containing columns 'trial_start', 'direction', 'phase', and 'datetime'.
                    'datetime' should be in a format that allows subtraction to yield a duration.

                Returns
                -------
                dict[str, np.float32]
                    A dictionary where keys are sweep directions and values are the average frequency
                    (as float32) of sweeps in that direction, rounded to three decimal places.

                Notes
                -----
                The function internally defines a helper function `calculate_sweep_duration` to calculate
                the duration of each sweep. It filters the DataFrame for entries where 'phase' is 'sweep',
                then calculates the duration based on the 'datetime' column. The average frequency of sweeps
                is calculated as the inverse of the duration.

                The function groups the data by 'trial_start' and 'direction', calculates the frequency for
                each group, and then averages these frequencies by direction.
        """
        grouped = sweep_info.groupby(["trial_start", "direction"])

        def calculate_sweep_duration(x):
            x = x[x['phase'] == 'sweep']
            duration = x['datetime'].iat[-1] - x['datetime'].iat[0]
            return np.float32(1/duration.total_seconds())

        frequencies: pd.Series = grouped.apply(calculate_sweep_duration)
        frequencies.droplevel(level=0)

        frequencies = frequencies.groupby('direction').mean().round(3)

        return frequencies.to_dict()
