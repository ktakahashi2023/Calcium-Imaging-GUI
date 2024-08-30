import glob as glb
import os
import pickle

import numpy as np
import numpy.typing as npt
import pandas as pd

from scipy.fft import rfft, rfftfreq
from scipy.ndimage import gaussian_filter
from scipy.stats import zscore

from ..gabor_analyses.calcium_imaging import CalciumImaging
from .retinotopic_plots import RetinotopicPlots
from .utils import RetinotopicMapsUtils
from ..parameters import AcquisitionParameters, AnalysisParameters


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
            phase_map_smoothing_factor: np.int32 = 5,
            dark_frames_detection_threshold: np.float32 = .75,
            do_gaussian_smoothing: bool = True,
            smoothing_sigma: np.float32 = np.float32(1.5),
            smoothing_radius: np.int32 = np.int32(1),
            smoothing_spatial: bool = True,
            smoothing_temporal: bool = False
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

        self.acquisition_parameters = AcquisitionParameters(
            pre_stimulus_dur=pre_stimulus_dur,
            post_stimulus_dur=post_stimulus_dur,
            camera_sampling_rate=camera_sampling_rate,
            analog_sampling_rate=analog_sampling_rate,
            stimulus_line=stimulus_line,
            blue_line=blue_line,
            violet_line=violet_line,
            flip_info=self.flip_info,
            phase_map_smoothing_factor=phase_map_smoothing_factor,
        )

        self.analysis_parameters = AnalysisParameters(
            kernel_smoothing_factor=kernel_smoothing_factor,
            dark_frames_detection_threshold=dark_frames_detection_threshold,
            do_gaussian_smoothing=do_gaussian_smoothing,
            smoothing_sigma=smoothing_sigma,
            smoothing_spatial=smoothing_spatial,
            smoothing_temporal=smoothing_temporal,
            smoothing_radius=smoothing_radius
        )

        # preallocating fields
        self.phase_map: dict[str, npt.NDArray] = {}
        self.magnitude_map: dict[str, npt.NDArray] = {}
        self.smoothed_phase_map: dict[str, npt.NDArray] = {}
        self.sign_map: npt.NDArray | None = None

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

        total_files = len(path_stimuli)
        processed_files = 0

        results = []
        # import time
        # from pathlib import PurePath
        # import glob
        # folder = r'C:\Users\sp3660\Documents\Projects\LabNY\Amsterdam\Data\2408_RegistrationTest\20-Aug-2024_2\save_directory'
        # if glob.glob(folder+'\*.pkl'):
        #     with open(glob.glob(folder+'\*.pkl')[0], 'rb') as f:
        #         stack = pickle.load(f)
        # else:
        for i, path in enumerate(path_stimuli):
            if not process_stack_callback(i, total_files):
                break

            processed_files += 1
            cleaned_data, stim_info = self._process_calcium_imaging_data(
                path[2],
                self.acquisition_parameters,
                self.analysis_parameters,
                return_stimon_info=True
            )

            result = (path[0], path[1], cleaned_data.astype(np.float16), path[3], stim_info)
            results.append(result)
            if not process_stack_callback(i + 1, total_files):
                break

        stack: dict[str, list[tuple[npt.NDArray, pd.DataFrame]]] = self.group_by_direction(results)
            # timestr = time.strftime("%Y%m%d-%H%M%S")
            # datapath = str(PurePath(folder) / f'{PurePath(folder).stem}_analysis_{timestr}.pkl')
            # if not os.path.isfile(datapath):
            #     with open(datapath, 'wb') as f:
            #         # Pickle the 'data' dictionary using the highest protocol available.
            #         pickle.dump(results, f, pickle.HIGHEST_PROTOCOL)

        min_hor_dur: np.int32  # minimal horizontal duration
        min_ver_dur: np.int32  # minimal vertical duration
        # used for trimming the signals in the following for loop which calls self._process_by_direction

        min_hor_dur, min_ver_dur, stack_time_aligned_all = self.prepare_time_alignment(stack)

        camera_sampling_rate: np.float32 = self.acquisition_parameters.camera_sampling_rate
        sweep_rate: dict[np.float32] = self.acquisition_parameters.sweep_rate
        phase_map_smoothing_factor: np.int32 = self.acquisition_parameters.phase_map_smoothing_factor

        stimon_info: list = []
        direction_order: list = []
        for stim_dir, item in stack_time_aligned_all.items():

            (self.magnitude_map[stim_dir], self.phase_map[stim_dir],
             self.smoothed_phase_map[stim_dir], stimon_on_loop) = (
                self._process_by_direction(
                    item,
                    sweep_rate=sweep_rate[stim_dir],
                    camera_sampling_rate=camera_sampling_rate,
                    phase_map_smoothing_factor=phase_map_smoothing_factor,
                    return_stimon_info=True
                )
            )
            direction_order.append(stim_dir)
            stimon_info.append(stimon_on_loop)

        direction_length = list(map(lambda x: x[stack_time_aligned_all.keys()[0]].shape[0], stack_time_aligned_all))
        height = stack_time_aligned_all[stack_time_aligned_all.keys()[0]].shape[1]
        width = stack_time_aligned_all[stack_time_aligned_all.keys()[0]].shape[2]

        self.stack_time_aligned = np.concatenate([val for val in stack_time_aligned_all.values()], axis=0)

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
            # min_dur_trimming: np.int32,
            phase_map_smoothing_factor: np.int32 = 5,
            return_stimon_info: bool = False,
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

        # stack_time_aligned, _ = self._time_align_stack(
        #     list(map(lambda x: x[0], stack)),
        #     min_dur_trimming=min_dur_trimming
        # )
        stack_time_aligned=stack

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

            return  magnitude_map, phase_map, smoothed_phase_map, stimon_info
        else:
            return  magnitude_map, phase_map, smoothed_phase_map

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

    @staticmethod
    def _time_align_stack_retinotopy(stack: list):
        """
        Aligns and processes a stack of trials for time synchronization.

        This method aligns trials in the stack based on the minimum length across all trials, cuts them to this length,
        and then computes the mean across the aligned trials. It also calculates the grand average across all trials.

        Parameters
        ----------
        stack : list
            A list of trial data represented as Numpy arrays. Each array in the list should be a 3D array
            of shape (n_channels, n_samples, n_time_points).

        Returns
        -------
        tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]
            A tuple containing two Numpy arrays:
            1. stack_time_aligned: A 3D Numpy array of shape (n_time_points, n_channels, n_samples) representing
               the time-aligned and averaged stack.
            2. grand_average_stack: A 2D Numpy array of shape (n_channels, n_samples) representing the grand average
               across all trials.

        Notes
        -----
        - The trials are aligned based on the minimum number of time points across all trials.
        - The alignment is done by cutting the longer trials to match the length of the shortest trial.
        - The method calculates the mean across the third dimension (time) after alignment and also computes the grand
          average across all trials.
        """
        min_length: np.int32 = np.min([trial.shape[2] for trial in stack])  # same
        stack_cut: list[npt.NDArray[np.float64]] = [trial[:, :, :min_length] for trial in stack]  # same

        stack_time_aligned: npt.NDArray[np.float64] = np.stack(stack_cut, axis=3)  # same

        stack_time_aligned: npt.NDArray[np.float64] = stack_time_aligned.mean(axis=3)  # same
        stack_time_aligned = np.transpose(stack_time_aligned, (2, 0, 1))  # same
        grand_average_stack: npt.NDArray[np.float64] = np.mean(np.concatenate(stack, axis=2), axis=2)

        return stack_time_aligned, grand_average_stack
