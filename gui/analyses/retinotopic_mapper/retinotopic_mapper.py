import glob as glb
import os
import pickle

import numpy as np
import concurrent.futures
import numpy.typing as npt
import pandas as pd

from scipy.fft import rfft, rfftfreq
from scipy.ndimage import gaussian_filter
from scipy.stats import zscore

from ..gabor_analyses.calcium_imaging import CalciumImaging
from .retinotopic_plots import RetinotopicPlots
from .utils import RetinotopicMapsUtils
from ..utils.experiment_parameters import ExperimentParameters


class RetinotopicMapper(CalciumImaging, RetinotopicMapsUtils, RetinotopicPlots):

    def __init__(
            self,
            ttl_directory: str,
            wfield_directory: str,
            stimulus_line: np.int32 = 1,
            blue_line: np.int32 = 2,
            violet_line: np.int32 = 3,
            pre_stimulus_dur: np.int32 = 2,
            post_stimulus_dur: np.int32 = 6,
            camera_sampling_rate: np.float32 = 30,
            analog_sampling_rate: np.float32 = 1000,
            kernel_smoothing_factor: np.int32 = 5,
            phase_map_smoothing_factor: np.int32 = 5
    ):

        with open(glb.glob(os.path.join(ttl_directory, '*.pkl'))[0], 'rb') as f:
            self.settings = pickle.load(f)

        # preallocating fields later set via setattr
        self.flip_info: None | pd.DataFrame = None
        self.texture_info_bottom2top: None | pd.DataFrame = None
        self.texture_info_left2right: None | pd.DataFrame = None
        self.texture_info_right2left: None | pd.DataFrame = None
        self.texture_info_top2bottom: None | pd.DataFrame = None

        for file in glb.glob(os.path.join(ttl_directory, '*.csv')):
            file_name = os.path.splitext(os.path.basename(file))[0]
            df = pd.read_csv(file)
            df = df.loc[:, ~df.columns.str.contains('^Unnamed')]
            setattr(self, file_name, df)
            del df, file, file_name

        self.flip_info['datetime'] = pd.to_datetime(self.flip_info['datetime'])
        
        self.directories: dict[str, str] = self._directories_and_import(wfield_directory)

        self.experiment_parameters = ExperimentParameters(
            pre_stimulus_dur=pre_stimulus_dur,
            post_stimulus_dur=post_stimulus_dur,
            camera_sampling_rate=camera_sampling_rate,
            analog_sampling_rate=analog_sampling_rate,
            stimulus_line=stimulus_line,
            blue_line=blue_line,
            violet_line=violet_line,
            kernel_smoothing_factor=kernel_smoothing_factor,
            flip_info=self.flip_info,
            phase_map_smoothing_factor=phase_map_smoothing_factor
        )

        # preallocating fields
        self.phase_map: dict[str, npt.NDArray] = {}
        self.magnitude_map: dict[str, npt.NDArray] = {}
        self.smoothed_phase_map: dict[str, npt.NDArray] = {}
        self.sign_map: npt.NDArray | None = None

    def generate_maps(self) -> None | dict:
        """
        This function is called within the gui to generate retinotopic maps.

        Parameters
        ----------
        process_stack_callback

        Returns
        -------
        None | dict
        if it returns a dict, the dict contains the order of the directions presented during retinotopy
        acquisition and the length of the arrays for each direction. They will be used later
        to generate the retinotopic stimulus of a length that is the same as the length of the
        processed stack of images.

        """

        paths: list[str] = list(self._get_filepaths(self.directories.get('mixed'), return_filename=True))
        path_stimuli = self.files_wfield_stimuli_alignment(paths, self.flip_info.groupby('trial_start'))

        stimulus_line: np.int32 = self.experiment_parameters.stimulus_line
        blue_line: np.int32 = self.experiment_parameters.blue_line
        violet_line: np.int32 = self.experiment_parameters.violet_line
        camera_sampling_rate: np.float32 = self.experiment_parameters.camera_sampling_rate
        analog_sampling_rate: np.float32 = self.experiment_parameters.analog_sampling_rate
        kernel_smoothing_factor: np.float32 = self.experiment_parameters.kernel_smoothing_factor
        sweep_rate: dict[np.float32] = self.experiment_parameters.sweep_rate
        phase_map_smoothing_factor: np.int32 = self.experiment_parameters.phase_map_smoothing_factor

        total_files = len(path_stimuli)
        processed_files = 0

        results = []
        for i, path in enumerate(path_stimuli):

            print(path)

            processed_files += 1
            cleaned_data, stim_info = self._clean_data(
                path[2],
                stimulus_line,
                blue_line,
                violet_line,
                camera_sampling_rate,
                analog_sampling_rate,
                kernel_smoothing_factor,
                return_stimon_info=True
            )

            result = (path[0], path[1], cleaned_data, path[3], stim_info)
            results.append(result)

        stack: dict[str, list[tuple[npt.NDArray, pd.DataFrame]]] = self.group_by_direction(results)

        stack_time_aligned: list = []
        stimon_info: list = []
        direction_order: list = []
        for key, item in stack.items():
            # todo to modify maja
            stack_loop, self.magnitude_map[key], self.phase_map[key], self.smoothed_phase_map[
                key], stimon_on_loop = (
                self._process_by_direction(
                    item,
                    sweep_rate=sweep_rate[key],
                    camera_sampling_rate=camera_sampling_rate,
                    phase_map_smoothing_factor=phase_map_smoothing_factor,
                    return_stimon_info=True
                )
            )

            direction_order.append(key)
            stimon_info.append(stimon_on_loop)
            stack_time_aligned.append(stack_loop)
            del stack_loop

        direction_length = list(map(lambda x: x.shape[0], stack_time_aligned))
        height = stack_time_aligned[0].shape[1]
        width = stack_time_aligned[0].shape[2]

        self.stack_time_aligned = np.concatenate(stack_time_aligned, axis=0)

        stimon_info = np.concatenate(stimon_info, axis=0)

        np.save(os.path.join(self.directories['save_directory'], 'stimon_info.npy'), stimon_info)

        self.export_npy_movie(suppress_open_window=True)
        self.export_avi_movie(suppress_open_window=True)

        self._export_avi_movie(
            to_save=self.stack_watershed_segmented,
            path=os.path.join(self.directories['save_directory'], f"watershed_active_region.avi"),
        )

        # todo to modify maja
        self.sign_map = self._generate_sign_map(self.smoothed_phase_map, phase_map_smoothing_factor)

        return dict(order=direction_order, length=direction_length, height=height, width=width)

    def generate_maps_gui(self, process_stack_callback: callable) -> None | dict:
        """
        This function is called within the gui to generate retinotopic maps.

        Parameters
        ----------
        process_stack_callback

        Returns
        -------
        None | dict
        if it returns a dict, the dict contains the order of the directions presented during retinotopy
        acquisition and the length of the arrays for each direction. They will be used later
        to generate the retinotopic stimulus of a length that is the same as the length of the
        processed stack of images.

        """

        paths: list[str] = list(self._get_filepaths(self.directories.get('mixed'), return_filename=True))
        path_stimuli = self.files_wfield_stimuli_alignment(paths, self.flip_info.groupby('trial_start'))

        stimulus_line: np.int32 = self.experiment_parameters.stimulus_line
        blue_line: np.int32 = self.experiment_parameters.blue_line
        violet_line: np.int32 = self.experiment_parameters.violet_line
        camera_sampling_rate: np.float32 = self.experiment_parameters.camera_sampling_rate
        analog_sampling_rate: np.float32 = self.experiment_parameters.analog_sampling_rate
        kernel_smoothing_factor: np.float32 = self.experiment_parameters.kernel_smoothing_factor
        sweep_rate: dict[np.float32] = self.experiment_parameters.sweep_rate
        phase_map_smoothing_factor: np.int32 = self.experiment_parameters.phase_map_smoothing_factor

        total_files = len(path_stimuli)
        processed_files = 0

        results = []
        for i, path in enumerate(path_stimuli):
            if not process_stack_callback(i, total_files):
                break

            processed_files += 1
            cleaned_data, stim_info = self._clean_data(
                path[2],
                stimulus_line,
                blue_line,
                violet_line,
                camera_sampling_rate,
                analog_sampling_rate,
                kernel_smoothing_factor,
                return_stimon_info=True
            )

            result = (path[0], path[1], cleaned_data, path[3], stim_info)
            results.append(result)
            if not process_stack_callback(i + 1, total_files):
                break

        stack: dict[str, list[tuple[npt.NDArray, pd.DataFrame]]] = self.group_by_direction(results)

        stack_time_aligned: list = []
        stimon_info: list = []
        direction_order: list = []
        for key, item in stack.items():
            stack_loop, self.magnitude_map[key], self.phase_map[key], self.smoothed_phase_map[key], stimon_on_loop = (
                self._process_by_direction(
                    item,
                    sweep_rate=sweep_rate[key],
                    camera_sampling_rate=camera_sampling_rate,
                    phase_map_smoothing_factor=phase_map_smoothing_factor,
                    return_stimon_info=True
                )
            )

            direction_order.append(key)
            stimon_info.append(stimon_on_loop)
            stack_time_aligned.append(stack_loop)
            del stack_loop

        direction_length = list(map(lambda x: x.shape[0], stack_time_aligned))
        height = stack_time_aligned[0].shape[1]
        width = stack_time_aligned[0].shape[2]

        self.stack_time_aligned = np.concatenate(stack_time_aligned, axis=0)

        stimon_info = np.concatenate(stimon_info, axis=0)

        np.save(os.path.join(self.directories['save_directory'], 'stimon_info.npy'), stimon_info)

        self.export_npy_movie(suppress_open_window=True)
        self.export_avi_movie(suppress_open_window=True)

        self._export_avi_movie(
            to_save=self.stack_watershed_segmented,
            path=os.path.join(self.directories['save_directory'], f"watershed_active_region.avi"),
        )

        self.sign_map = self._generate_sign_map(self.smoothed_phase_map, phase_map_smoothing_factor)

        return dict(order=direction_order, length=direction_length, height=height, width=width)

    def _process_by_direction(
            self,
            stack: list[tuple[npt.NDArray, pd.DataFrame]],
            sweep_rate: np.float32,
            camera_sampling_rate: np.float32,
            phase_map_smoothing_factor: np.int32 = 5,
            return_stimon_info: bool = False
    ) -> tuple[npt.NDArray, npt.NDArray, npt.NDArray, npt.NDArray, npt.NDArray]:
        """
        Processes the given stack by direction to create retinotopic maps.

        This function performs several operations on the input stack:
        1. Time-aligns the stack using `_time_align_stack` method.
        2. Computes the z-score of the mean intensity of each frame to find outliers and removes them.
        3. Executes a real Fast Fourier Transform (FFT) on the stack.
        4. Identifies the nearest frequency maps to the given sweep frequency.
        5. Calculates magnitude and phase maps from the nearest frequency maps.

        Parameters
        ----------
        stack : tuple[str, list[tuple[npt.NDArray, pd.DataFrame]]]
            A tuple containing an identifier string and a list of tuples, each containing a numpy array
            and a pandas DataFrame representing the data to process.
        sweep_freq : np.float32
            The sweep frequency in Hz to find the nearest frequency in the Fourier transform.
        camera_sampling_rate : np.float32
            The sampling rate of the camera in Hz.

        Returns
        -------
        tuple[npt.NDArray, np.float64, np.float64]
            A tuple containing:
            - The time-aligned stack after outlier removal (npt.NDArray)
            - Magnitude map of the nearest frequency maps (np.float64)
            - Phase map of the nearest frequency maps (np.float64)

        Notes
        -----
        The function uses z-score for outlier detection, where frames with a z-score greater
        than 2 are considered outliers.

        """

        stack_time_aligned, _ = self._time_align_stack(list(map(lambda x: x[0], stack)))

        # find outliers and remove them
        # these outliers correspond to frames where
        # a large whitening artifact occurs
        stack_mean = zscore(np.mean(stack_time_aligned, axis=(1, 2)))  # mean intensity of each frame

        outliers = stack_mean > 2

        stack_time_aligned = stack_time_aligned[~outliers, :, :]

        freqs: npt.NDArray = rfftfreq(stack_time_aligned.shape[0], (1 / camera_sampling_rate))

        fourier_transf: npt.NDArray = rfft(stack_time_aligned, axis=0)

        deviations: npt.NDArray = np.abs(freqs - sweep_rate)

        nearest_maps: npt.NDArray = fourier_transf[np.argmin(deviations), :, :]
        magnitude_map: np.float64 = np.absolute(nearest_maps)
        phase_map: np.float64 = np.angle(nearest_maps)

        smoothed_phase_map = gaussian_filter(phase_map, phase_map_smoothing_factor)

        if return_stimon_info:
            stimon_info = list(map(lambda x: x[2], stack))
            min_length: np.int32 = np.min([trial.size for trial in stimon_info])
            stack_cut: list[npt.NDArray[np.float64]] = [trial[:min_length] for trial in stimon_info]
            stimon_info: npt.NDArray[np.float64] = np.stack(stack_cut, axis=0)
            stimon_info = np.ceil(np.mean(stimon_info, axis=0)).astype(np.uint8)
            stimon_info = stimon_info[~outliers]

            return stack_time_aligned, magnitude_map, phase_map, smoothed_phase_map, stimon_info
        else:
            return stack_time_aligned, magnitude_map, phase_map, smoothed_phase_map

    @staticmethod
    def _generate_sign_map(
            smoothed_phase_maps: dict[str, npt.NDArray],
            phase_map_smoothing_factor
    ) -> dict[str, npt.NDArray]:
        azimuth_map = smoothed_phase_maps["top2bottom"] - smoothed_phase_maps["bottom2top"]
        altitude_map = smoothed_phase_maps["left2right"] - smoothed_phase_maps["right2left"]

        grad1a, grad1b = np.gradient(altitude_map)
        grad2a, grad2b = np.gradient(azimuth_map)

        grad1 = grad1a + 1j * grad1b
        grad2 = grad2a + 1j * grad2b

        sign_map = np.sin(np.angle(grad1) - np.angle(grad2))
        sign_map = gaussian_filter(sign_map, phase_map_smoothing_factor)
        return sign_map
