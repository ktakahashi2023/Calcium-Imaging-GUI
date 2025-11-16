import glob as glb
import os
import pickle

import csv
import numpy as np
import numpy.typing as npt
import pandas as pd

from scipy.ndimage import gaussian_filter

from ..gabor_analyses.calcium_imaging import CalciumImaging
from .retinotopic_plots import RetinotopicPlots
from .time_alignment import TimeAlignment
from .utils import RetinotopicMapsUtils
from ..parameters import AcquisitionParameters, AnalysisParameters


class RetinotopicMapper(CalciumImaging, RetinotopicMapsUtils, RetinotopicPlots, TimeAlignment):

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
        self.power_map: dict[str, npt.NDArray] = {}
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

        total_files = len(path_stimuli) + 14
        processed_files = 0

        results: list = []
        for i, path in enumerate(path_stimuli):
            if not process_stack_callback(i, total_files):
                break

            processed_files += 1
            cleaned_data, stim_info = self._process_calcium_imaging_data(
                path[2],
                self.acquisition_parameters,
                self.analysis_parameters,
                return_stimon_info=True,

            )

            if (cleaned_data is None) and (stim_info is None):
                continue
            else:
                pass

            result = (path[0], path[1], cleaned_data.astype(np.float16), path[3], stim_info)
            results.append(result)

            print(f'Analyzing {i} out of {len(path_stimuli)}')

            if not process_stack_callback(i + 1, total_files):
                break

        count: int = i

        stack: dict[str, list[tuple[npt.NDArray, pd.DataFrame]]] = self.group_by_direction(results)
        count += 1  # first non-loop for callback
        process_stack_callback(count, total_files)

        min_hor_dur: np.int32  # minimal horizontal duration
        min_ver_dur: np.int32  # minimal vertical duration
        # used for trimming the signals in the following for loop which calls self._process_by_direction

        print('Running time alignment')

        stack_time_aligned_all, direction_dur, _stimon_info = self._time_align(stack)
        count += 1  # second non-loop for callback
        process_stack_callback(count, total_files)

        phase_map_smoothing_factor: np.int32 = self.acquisition_parameters.phase_map_smoothing_factor
        count += 1  # third non-loop callback
        process_stack_callback(count, total_files)

        print('Computing phase magnitude')
        direction_order: list = []
        stimon_info: list = []
        stack_time_aligned: list = []
        for stim_dir, item in stack_time_aligned_all.items():
            self.power_map[stim_dir], self.phase_map[stim_dir] = self._compute_phase_magnitude_maps(item)
            stack_time_aligned.append(item)
            stimon_info.append(_stimon_info[stim_dir])
            direction_order.append(stim_dir)

            count += 1  # fourth from seventh second callback
            if not process_stack_callback(count, total_files):
                break

        height: int = stack_time_aligned_all[list(stack_time_aligned_all.keys())[0]].shape[1]
        width: int = stack_time_aligned_all[list(stack_time_aligned_all.keys())[0]].shape[2]

        self.stack_time_aligned = np.concatenate(stack_time_aligned, axis=0)
        count += 1  # eight non-loop for callback
        process_stack_callback(count, total_files)

        stimon_info = np.concatenate(stimon_info, axis=0)

        np.save(os.path.join(self.directories['save_directory'], 'stimon_info.npy'), stimon_info)

        print('Exporting NPY')
        self.export_npy_movie(suppress_open_window=True)
        count += 1  # ninth non-loop for callback
        process_stack_callback(count, total_files)
        print('Exporting AVI')
        self.export_avi_movie(suppress_open_window=True)
        count += 1  # tenth non-loop for callback
        process_stack_callback(count, total_files)

        print('Exporting AVI watershed')
        self._export_avi_movie(
            to_save=self.stack_watershed_segmented,
            path=os.path.join(self.directories['save_directory'], f"watershed_active_region.avi"),
        )
        count += 1  # eleventh non-loop for callback
        process_stack_callback(count, total_files)

        print('Generating sign map')
        self.sign_map = self._generate_sign_map(self.phase_map, phase_map_smoothing_factor)
        count += 1  # twelfth non-loop for callback
        process_stack_callback(count, total_files)

        print('Plotting phase maps')
        self.plot_phase_maps()
        count += 1  # thirteenth non-loop for callback
        process_stack_callback(count, total_files)
        print('Plotting sign maps')
        self.plot_sign_map()
        count += 1  # fourteenth non-loop for callback
        process_stack_callback(count, total_files)

        direction = dict(order=direction_order, length=direction_dur, height=height, width=width)
        print('Exporting Direction')
        with open(os.path.join(self.directories['save_directory'], "direction.csv"), "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(direction.keys())
            writer.writerow(direction.values())

        return direction

    @staticmethod
    def _compute_phase_magnitude_maps(
            stack_time_aligned: list[tuple[npt.NDArray, pd.DataFrame]],
    ) -> tuple[npt.NDArray, npt.NDArray]:

        spectrum_movie = np.fft.fft(stack_time_aligned, axis=0)

        power_movie = (np.abs(spectrum_movie) * 2.) / np.size(stack_time_aligned, 0)
        power_map = np.abs(power_movie[1, :, :])

        phase_movie = np.angle(spectrum_movie)
        phase_map = -1 * phase_movie[1, :, :]
        phase_map = phase_map % (2 * np.pi)

        return power_map, phase_map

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

        stack_time_aligned: npt.NDArray[np.float64] = np.stack(stack_cut, axis=3)

        stack_time_aligned: npt.NDArray[np.float64] = stack_time_aligned.mean(axis=3)
        stack_time_aligned = np.transpose(stack_time_aligned, (2, 0, 1))
        grand_average_stack: npt.NDArray[np.float64] = np.mean(np.concatenate(stack, axis=2), axis=2)

        return stack_time_aligned, grand_average_stack
