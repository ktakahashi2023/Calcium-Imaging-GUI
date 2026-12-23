import logging
import os
import glob as glb
from pathlib import PurePath
from tkinter import Tk, filedialog

import plotly.graph_objects as go

import numpy as np
import numpy.typing as npt

from tifffile import imread
from scipy.io import loadmat
from scipy.stats import zscore
from sklearn.mixture import GaussianMixture
import numpy as np



class AnalogStimuliLengthError(Exception):
    """
    Exception raised when no valid stimuli are found in the analog data.

    This exception is raised when an operation, such as finding the longest stimulus period
    in analog data, fails to identify any valid stimuli in the data.

    Attributes:
    -----------
    message : str
        A description of the error.

    Example:
    ---------
    >>> try:
    ...     # Attempt to find the longest stimulus period, but none are found
    ...     stimulus_clean = correct_visual_stimulus_voltage(analog_in, analog_sampling_rate)
    ... except AnalogStimuliLengthError as e:
    ...     print(e)
    ...
    No valid stimuli have been found in analog
    """
    def __str__(self):
        return "No valid stimuli have been found in analog"


class ImportMixin:

    @staticmethod
    def _get_filepaths(mixed_dir: str, return_filename: bool = False) -> zip:
        """
        Get file paths for frame time data, image files, and analog data from a specified directory.

        This static method searches a given directory for files related to frame timing data, image files,
        and analog data, and aligns them based on identifiers in their filenames. It can optionally return
        the identifiers of these files.

        Parameters
        ----------
        mixed_dir : str
            The directory containing the files to be processed.
        return_filename : bool, default False
            If True, the method also returns the identifiers of the files.

        Returns
        -------
        Union[zip, Tuple[np.ndarray, zip]]
            If return_filename is False, returns a zip object containing tuples of file paths for frame times,
            image files, and analog data. If return_filename is True, returns a tuple where the first element
            is an array of file identifiers, and the second element is a zip object of the file paths.

        Notes
        -----
        1. Searches for frame time files with the pattern 'frameTimes_*.mat'.
        2. Searches for image files with the extension '.tif'.
        3. Searches for analog data files with the pattern 'Analog_*.dat'.
        4. Sorts analog data files based on numerical identifiers in their names.
        5. Performs alignment checks on file identifiers. If a mismatch occurs, opens a dialog window with
           Windows File Explorer for manual inspection.
        """
        times_files: list[str] = glb.glob(
            os.path.join(
                mixed_dir,
                'frameTimes_*.mat'
            )
        )

        image_files: list[str] = glb.glob(
            os.path.join(
                mixed_dir,
                '*.tif'
            )
        )

        analog_files: list[str] = glb.glob(
            os.path.join(
                mixed_dir,
                'Analog_*.dat'
            )
        )

        analog_files.sort(
            key=lambda x: int(PurePath(x).stem.split("_")[-1])
        )

        for time, image, analog in zip(times_files, image_files, analog_files):
            time_name: np.int32 = np.int32(PurePath(time).stem.split('_')[-1])
            image_name: np.int32 = np.int32(PurePath(image).stem.split('_')[-1])
            analog_name: np.int32 = np.int32(PurePath(analog).stem.split('_')[-1])

            if time_name == image_name and time_name == analog_name:
                pass  # Correct alignment between files
            else:
                raise NameError(
                    "There is a mismatch between frame names, image files, and analog files. "
                    "A dialog window with Windows File Explorer has been opened. "
                    "Check the files."
                )

        if return_filename is True:
            names: list[str] = [PurePath(file).stem.split('_')[-1] for file in image_files]
            names: list[int] = list(map(int, names))
            return zip(names, zip(times_files, image_files, analog_files))

        else:
            return zip(times_files, image_files, analog_files)

    @staticmethod
    def _directories_and_import(experiment_dir: str | None) -> dict[str]:
        if experiment_dir is None:
            root = Tk()
            root.withdraw()

            experiment_dir: str = filedialog.askdirectory()

            root.destroy()
        else:
            pass

        sub_folders = [os.path.basename(f.path) for f in os.scandir(experiment_dir) if f.is_dir()]

        if 'Mixed' not in sub_folders:
            directories: dict = {
                'mixed': experiment_dir,
            }
        else:
            directories: dict = {}

            foldername_mapping = {'blue': 'BLueOnly', 'mixed': 'Mixed', 'violet': 'VioletOnly'}

            for key in foldername_mapping:
                directories[key] = os.path.join(
                    experiment_dir,
                    foldername_mapping.get(key)
                )

        if 'save_directory' not in sub_folders:
            os.makedirs(os.path.join(experiment_dir, 'save_directory'))
        else:
            pass

        directories['save_directory'] = os.path.join(experiment_dir, 'save_directory')

        return directories

    @staticmethod
    def _load_metadata(
            metadata_file: str,
    ) -> dict:
        """
        Import and process metadata and frame times from a MATLAB file.

        This static method loads metadata from a MATLAB file, standardizes key names, and
        processes various data elements for consistency and ease of use. The method checks for
        consistency in metadata values and raises a ValueError if inconsistencies are detected.

        Parameters
        ----------
        metadata_file : str
            The path to the MATLAB file containing metadata and frame times.

        Returns
        -------
        dict
            A dictionary containing processed and standardized metadata. Key transformations and
            data processing include:
            - Renaming 'frameTimes' to 'frame_time' and converting to microseconds.
            - Renaming 'imgSize' to 'im_size' and converting to a dictionary with height, width,
              and frame sample count.
            - Renaming 'preStim' and 'postStim' to 'prestim_samples' and 'poststim_samples',
              respectively, and converting to integers.
            - Removing 'removedFrames' key.

        Raises
        ------
        ValueError
            If there is an inconsistency in the metadata values, suggesting a potential failure
            during recording.

        Notes
        -----
        The method removes '__globals__', '__header__', and '__version__' fields from the loaded
        MATLAB file. It also performs a consistency check to ensure the sum of 'prestim_samples'
        and 'poststim_samples' matches the 'frames_samples' in 'im_size'.
        """

        new_keys: dict = {
            'frameTimes': 'frame_time',
            'imgSize': 'im_size',
            'preStim': 'prestim_samples',
            'postStim': 'poststim_samples',
            'removedFrames': 'removed_frames'
        }  # Laudetur Python, semper laudatur

        metadata_in: dict = loadmat(metadata_file)

        del metadata_in['__globals__'], metadata_in['__header__'], metadata_in['__version__']

        metadata: dict = {}
        for key in metadata_in.keys():
            metadata[new_keys[key]] = metadata_in[key]

        metadata['prestim_samples']: np.int32 = np.int32(metadata['prestim_samples'].flatten()[0])
        metadata['poststim_samples']: np.int32 = np.int32(metadata['poststim_samples'].flatten()[0])

        im_size: npt.NDArray[np.int_] = metadata['im_size'].flatten()
        metadata['im_size'] = {
            'height': im_size[0],
            'width': im_size[1],
            'frames_samples': im_size[-1]
        }

        metadata['frame_time']: npt.NDArray = metadata['frame_time'].flatten() * 86400000  # conversion from Unix time
        if metadata['prestim_samples'] + metadata['poststim_samples'] == metadata['im_size']['frames_samples']:
            pass
        else:
            raise ValueError(
                "Metadata contains inconsistent values, indicating a failure during recording."
                "Please check the metadata for consistency."
            )
        return metadata

    def _load_image_file(
            self,
            image_file: str,
            sfreq: np.float32,
            dark_frames_detection_threshold: np.float32,
            blue_only: bool,
            iter_count=None,
            log_txt_path=None,
            save_dir_validation_plot=None,
    ) -> tuple[npt.NDArray, dict]:

        def cut_end(last_accepted_video_frame, data_to_stimulus):
            last_frame_diff = np.abs(np.abs(data_to_stimulus[last_accepted_video_frame]) - np.abs(
                data_to_stimulus[last_accepted_video_frame - 1]))
            if last_frame_diff > 0.02:
                last_accepted_video_frame = last_accepted_video_frame - 1
                last_accepted_video_frame = cut_end(last_accepted_video_frame, data_to_stimulus)
                return last_accepted_video_frame
            else:
                return last_accepted_video_frame

        image_data: npt.NDArray = np.transpose(imread(image_file, maxworkers=8), (1, 2, 0))

        data_to_stimulus: npt.NDArray = zscore(image_data.mean(axis=(0, 1)))  # zscored along time

        data_min: np.int32 = data_to_stimulus.min()
        data_size: int = data_to_stimulus.size

        # identifies dark frames. dark_idx_threshold prevents too-early detection that could happen
        frames_to_dark_idx_detection = 10  # leave hardcoded
        dark_idx_threshold: int = data_size - frames_to_dark_idx_detection
        dark_idx_all_rec: npt.NDArray = np.where(data_to_stimulus < data_min * dark_frames_detection_threshold)[0]
        dark_idx_end_rec: npt.NDArray = dark_idx_all_rec[dark_idx_all_rec > dark_idx_threshold]

        if dark_idx_end_rec.size == 0:
            self._log_dropped_trial(
                f"No dark frames were detected in the last {frames_to_dark_idx_detection} frames of "
                f"{PurePath(image_file).name}",
                iter_count,
                log_txt_path
            )
            return None, None

        frame_mask: npt.NDArray[np.bool_] = np.ones(data_size, dtype=np.bool_)
        frame_mask[dark_idx_end_rec]: npt.NDArray = False
        frame_mask[dark_idx_all_rec[dark_idx_all_rec < dark_idx_threshold]]: npt.NDArray = False
        last_accepted_video_frame = dark_idx_end_rec[0] - 1

        if (iter_count is not None) and (log_txt_path is not None):
            with open(log_txt_path, 'a') as f:
                f.write(f"[ITER {iter_count}]   last_accepted_video_frame: {last_accepted_video_frame}. last_accepted_video_frame: is the last frame that"
                        f"shows values below {dark_frames_detection_threshold*100}% the data minimum ({data_min}) at the end of the recording. The end"
                        f"of the recording is represented by the last {frames_to_dark_idx_detection} frames.\n")
                f.write(f"[ITER {iter_count}]   identified dark frames: {dark_idx_threshold} out of {data_size}\n")

        if blue_only:
            last_accepted_video_frame = cut_end(last_accepted_video_frame, data_to_stimulus)
            frame_mask[last_accepted_video_frame:] = False
            blue_mask = frame_mask
            violet_mask = np.full(blue_mask.shape, False)
            bad_frames_mask = blue_mask
            last_frame_color = 'blue'
            first_frame_color = 'blue'

        else:
            initial_blue_mask: npt.NDArray = (data_to_stimulus > 0.2)
            initial_violet_mask: npt.NDArray = np.logical_and(data_to_stimulus > data_min * 0.75, data_to_stimulus < 0)

            blue_mask: npt.NDArray = initial_blue_mask.copy()
            violet_mask: npt.NDArray = initial_violet_mask.copy()

            rolled_blue_mask: npt.NDArray = np.roll(initial_blue_mask, 1)
            rolled_violet_mask: npt.NDArray = np.roll(initial_violet_mask, 1)

            same_color_consecutive: npt.NDArray = (
                    (rolled_blue_mask & initial_blue_mask) |
                    (rolled_violet_mask & initial_violet_mask)
            )

            same_color_consecutive[0] = False
            frame_mask &= ~same_color_consecutive

            bad_frames_mask = np.roll(frame_mask, -1)
            bad_frames_mask[-1] = False

            blue_mask &= frame_mask
            violet_mask &= frame_mask

            blue_indices = np.nonzero(blue_mask)[0]
            violet_indices = np.nonzero(violet_mask)[0]

            if (blue_indices.size == 0) or (violet_indices.size == 0):
                self._log_dropped_trial(
                    f"Blue and violet frames could not be separated in {PurePath(image_file).name} "
                    f"(no dark frames at the end of the trial?)",
                    iter_count,
                    log_txt_path
                )
                return None, None

            last_frame_color = 'blue' if np.argmin(np.array([blue_indices[0], violet_indices[0]])) == 0 else 'violet'
            first_frame_color = 'blue' if np.argmax(np.array([blue_indices[-1], violet_indices[-1]])) == 0 else 'violet'

            # labels, blue_label, violet_label = self.find_violet_blue_frames_gmm(data_to_stimulus)
            #
            # initial_blue_mask = (labels == blue_label)
            # initial_violet_mask = (labels == violet_label)
            #
            # blue_mask = initial_blue_mask.copy()
            # violet_mask = initial_violet_mask.copy()
            #
            # rolled_blue = np.roll(initial_blue_mask, 1)
            # rolled_violet = np.roll(initial_violet_mask, 1)
            #
            # same_color_consecutive = (
            #         (rolled_blue & initial_blue_mask) |
            #         (rolled_violet & initial_violet_mask)
            # )
            #
            # same_color_consecutive[0] = False
            # frame_mask &= ~same_color_consecutive
            #
            # bad_frames_mask = np.roll(frame_mask, -1)
            # bad_frames_mask[-1] = False
            #
            # blue_mask &= frame_mask
            # violet_mask &= frame_mask
            #
            # blue_indices = np.flatnonzero(blue_mask)
            # violet_indices = np.flatnonzero(violet_mask)
            #
            # last_frame_color = (
            #     'blue' if blue_indices[0] < violet_indices[0] else 'violet'
            # )
            #
            # first_frame_color = (
            #     'blue' if blue_indices[-1] > violet_indices[-1] else 'violet'
            # )

        blue_shape = [image_data.shape[0], image_data.shape[1], np.sum(blue_mask)]
        violet_shape = [image_data.shape[0], image_data.shape[1], np.sum(violet_mask)]
        full_shape = [image_data.shape[0], image_data.shape[1], last_accepted_video_frame]
        bad_frames = np.argwhere(bad_frames_mask[:last_accepted_video_frame] == 0).flatten()
        image_info: dict[any] = {
            'first_black_frame': dark_idx_end_rec[0],
            'last_accepted_video_frame': last_accepted_video_frame,
            'violet_mask': violet_mask,
            'blue_mask': blue_mask,
            'bad_frames_mask': bad_frames_mask,
            'violet_shape': violet_shape,
            'blue_shape': blue_shape,
            'full_shape': full_shape,
            'last_frame_color': last_frame_color,
            'first_frame_color': first_frame_color,
            'bad_frames': bad_frames,
            'end_black_frames_nr': len(dark_idx_end_rec)
        }

        if (iter_count is not None) and (log_txt_path is not None):
            with open(log_txt_path, 'a') as f:
                f.write(
                    f"[ITER {iter_count}]   last_accepted_video_frame: {last_accepted_video_frame}. "
                    f"last_accepted_video_frame is the last frame that shows values below "
                    f"{dark_frames_detection_threshold * 100}% of the data minimum ({data_min}) at the end of the recording. "
                    f"The end of the recording is represented by the last {frames_to_dark_idx_detection} frames.\n"
                )

                f.write(
                    f"[ITER {iter_count}]   identified dark frames: {dark_idx_threshold} out of {data_size}\n"
                )

                f.write(
                    f"[ITER {iter_count}]   Shape of the violet frames' matrix: {violet_shape}\n"
                    f"[ITER {iter_count}]   Shape of the blue frames' matrix: {blue_shape}\n"
                    f"[ITER {iter_count}]   Shape of the entire matrix matrix: {full_shape}\n"
                )

                f.write(
                    f"[ITER {iter_count}]   bad_frames (count={len(bad_frames_mask[:last_accepted_video_frame])}): "
                    f"{bad_frames.tolist()}\n"
                )
                if save_dir_validation_plot:
                    savedir = self.plot_frame_masks_plotly(
                        blue_mask=blue_mask,
                        violet_mask=violet_mask,
                        bad_frames_mask=bad_frames_mask,
                        last_accepted_video_frame=last_accepted_video_frame,
                        savedir=save_dir_validation_plot
                    )
                    f.write(
                        f"[ITER {iter_count}]   validation plot was saved at: {savedir}\n"
                    )

        return image_data, image_info

    @staticmethod
    def _log_dropped_trial(reason: str, iter_count=None, log_txt_path=None):
        logging.warning(f"{reason}: the trial is dropped from further analyses")
        if (iter_count is not None) and (log_txt_path is not None):
            with open(log_txt_path, 'a') as f:
                f.write(f"[ITER {iter_count}]   {reason}: the trial is dropped from further analyses\n")

    def _load_analog_files(
            self,
            analog_file: str,
            stimulus_line: np.int32,
            blue_line: np.int32,
            violet_line: np.int32,
            analog_sampling_rate: np.float32,
            iter_count = None,
            log_txt_path = None,
            save_dir_validation_plot=None,
    ) -> tuple[npt.NDArray, dict, bool]:
        analog_data, analog_info = analog_file

        analog_data_debug = analog_data.copy()

        analog_data[0, :] = False

        zscored: npt.NDArray[np.uint16] = zscore(analog_data, axis=1)

        analog_data[stimulus_line, :], dur_longest_debug = self.correct_visual_stimulus_voltage(
            zscored[stimulus_line, :],
            analog_sampling_rate=analog_sampling_rate,
            iter_count=iter_count,
            log_txt_path=log_txt_path,
            return_debugging_info=True
        )

        # replace with z-scored values
        analog_data[blue_line, :] = (zscored[blue_line, :] >= 0)
        analog_data[violet_line, :] = (zscored[violet_line, :] >= 0)

        analog_data: npt.NDArray[np.int32] = analog_data[:-1, :]

        last_frame_changes = np.diff(analog_data[[blue_line, violet_line], :].astype(np.int8), axis=1)
        # used to identify the latest frame down the way

        # analog_info['begin_stimulus_idx'] = np.int32(np.argmax(analog_data[stimulus_line, :] == 1))

        # if np.sum(analog_data[stimulus_line, :]) > 200:
        analog_info['begin_stimulus_idx'] = np.int32(np.argwhere(analog_data[stimulus_line, :] == 1)[0])[0]
        # else:
        #     analog_info['begin_stimulus_idx'] = np.int32(np.argwhere(analog_data[stimulus_line, :] == 1)[-1])[0]

        analog_info['begin_last_frame_idx'], blue_only = self.check_blueonly_signal(
            blue_data=analog_data[blue_line, :],
            violet_data=analog_data[violet_line, :],
            last_frame_changes=last_frame_changes,
            iter_count=iter_count,
            log_txt_path=log_txt_path
        )

        if (iter_count is not None) and (log_txt_path is not None):
            with open(log_txt_path, 'a') as f:
                f.write(f"[ITER {iter_count}] begin_stimulus_idx: {analog_info['begin_stimulus_idx']}. func _load_analog_files\n")
                if save_dir_validation_plot:
                    savedir = self.plot_analog_data_validation(
                        save_dir_validation_plot,
                        stimulus=analog_data[stimulus_line, :],
                        blue=analog_data[blue_line, :],
                        violet=analog_data[violet_line, :],
                        name=r"analog_processed.html"
                    )

                    savedir_raw = self.plot_analog_data_validation(
                        save_dir_validation_plot,
                        stimulus=analog_data_debug[stimulus_line, :],
                        blue=analog_data_debug[blue_line, :],
                        violet=analog_data_debug[violet_line, :],
                        name="analog_raw.html"
                    )
                    f.write(f"[ITER {iter_count}] Analog signals validation plots for RAW SIGNALS were saved to: {savedir_raw}")
                    f.write(f"[ITER {iter_count}] Analog signals validation plots were saved to: {savedir}")

        return analog_data, analog_info, blue_only

    def analog_image_realignment(
            self,
            metadata: dict,
            begin_last_frame_idx: np.int32,
            begin_stimulus_idx: np.int32,
            last_nonblack_frame: np.int32,
            analog_sampling_rate: np.float32,
            iter_count=None,
            log_txt_path=None,
            save_dir_validation_plot=None,
    ):
        """
        Perform realignment of analog and image frame time information.

        Parameters:
        -----------
        metadata : dict
            A dictionary containing metadata information, including 'frame_time'.

        begin_last_frame_idx : np.int32
            The index indicating the beginning of the last frame in the analog data.

        begin_stimulus_idx : np.int32
            The index indicating the beginning of the stimulus period in the analog data.

        last_nonblack_frame : np.int32
            The index indicating the last non-black frame based on frame_time.

        analog_sampling_rate : np.int32
            The sampling rate of the analog data in samples per second (Hz).

        Returns:
        --------
        metadata_updated : dict
            A dictionary containing updated metadata information.

        Notes:
        ------
        This method performs realignment of frame time information in the metadata. It aligns the 'frame_time'
        to match the analog data. This is necessary because, at the beginning of the recording, there might
        be extra, undesired frames stored in the analog data.

        The realignment is performed based on the provided indices ('begin_last_frame_idx' and 'begin_stimulus_idx').
        The method calculates the offset between the last non-black frame and the beginning of the last frame,
        as well as the offset between the last non-black frame and the beginning of the stimulus. These offsets
        are used to adjust the 'frame_time'.

        The updated metadata, including the aligned 'frame_time' and the number of prestimulus frames, is returned.

        """
        time_conversion_factor: np.float32 = np.float32(1000 / analog_sampling_rate)

        begin_last_frame_time: np.float32 = begin_last_frame_idx * time_conversion_factor
        begin_stimulus_time: np.float32 = begin_stimulus_idx * time_conversion_factor

        metadata_ft: npt.NDArray[np.float32] = metadata['frame_time']
        # frame_time: npt.NDArray[np.float32] = begin_last_frame_time - metadata_ft[last_nonblack_frame] + metadata_ft
        frame_time: npt.NDArray[np.float32] = begin_last_frame_time+1 - metadata_ft[last_nonblack_frame] + metadata_ft

        # finding first stimulus on frame.
        first_stimon: np.int32 = np.argmin(np.abs(frame_time - begin_stimulus_time))
        # differences: npt.NDArray[np.float64] = frame_time - begin_stimulus_time
        # negative_indices: npt.NDArray[np.int64] = np.where(differences > 0)[0]
        # first_stimon: np.int32 = np.int32(negative_indices[np.argmin(np.abs(differences[negative_indices]))])

        stimon_frames: npt.NDArray[np.bool_] = np.zeros(frame_time.shape, dtype=np.bool_)
        stimon_frames[first_stimon:metadata['poststim_samples']] = True

        if (iter_count is not None) and (log_txt_path is not None):
            with open(log_txt_path, 'a') as f:
                f.write(f"[ITER {iter_count}] first frame after stimulus on: {first_stimon}\n")
                if save_dir_validation_plot is not None:
                    savedir = self.plot_analog_image_realignment_validation(
                        frame_time, stimon_frames, first_stimon, save_dir_validation_plot
                    )
                    f.write(f"[ITER {iter_count}] Analog signals validation plots were saved to: {savedir}")

        if first_stimon == 0:
            logging.warning('A bad frame was detected in the processing, it is dropped from further analyses')
            return None
        else:
            pass

        metadata_updated: dict[any] = {
            'original': metadata,
            'analog_aligned': dict(frame_time=frame_time, prestim_frames=first_stimon, stimon_frames=stimon_frames)
        }

        return metadata_updated

    @staticmethod
    def plot_frame_masks_plotly(
            blue_mask,
            violet_mask,
            bad_frames_mask,
            last_accepted_video_frame,
            savedir
    ):

        savedir = os.path.join(savedir, 'frames.html')

        blue = blue_mask.astype(int)
        violet = violet_mask.astype(int)
        bad = bad_frames_mask.astype(int)

        x = np.arange(len(blue))

        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=x, y=blue,
            name="blue_mask (blue)",
            mode="lines"
        ))

        fig.add_trace(go.Scatter(
            x=x, y=violet,
            name="violet_mask (violet)",
            mode="lines"
        ))

        fig.add_trace(go.Scatter(
            x=x, y=bad,
            name="bad_frames_mask (black)",
            mode="lines"
        ))

        fig.add_trace(go.Scatter(
            x=[last_accepted_video_frame, last_accepted_video_frame],
            y=[0, 1],
            name="last_accepted_video_frame",
            mode="lines",
            line=dict(dash="dash")
        ))

        fig.update_layout(
            title="Frame analysis",
            xaxis_title="Frame index",
            yaxis_title="Mask value (binary)",
            template="simple_white"
        )

        fig.write_html(savedir)

        return savedir

    @staticmethod
    def plot_analog_image_realignment_validation(frame_time, stimon_frames, first_stimon, savedir):

        savedir = os.path.join(savedir, 'metadata_image_realignment.html')

        x = np.arange(len(frame_time))

        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=x,
            y=stimon_frames.astype(int),
            name="stimon_frames",
            mode="lines"
        ))

        fig.add_trace(go.Scatter(
            x=[first_stimon, first_stimon],
            y=[np.min(frame_time), np.max(frame_time)],
            name="first_stimon",
            mode="lines",
            line=dict(dash="dash")
        ))

        fig.update_layout(
            title="Analog to frames alignment",
            xaxis_title="Frame Index",
            yaxis_title="Value",
            template="simple_white"
        )

        fig.write_html(savedir)
        return savedir

    @staticmethod
    def correct_visual_stimulus_voltage(
            analog_in: npt.NDArray,
            analog_sampling_rate: np.int32,
            iter_count=None,
            log_txt_path=None,
            return_debugging_info=False
    ) -> npt.NDArray[np.int32]:

        analog_in = np.int32(np.round(analog_in, 0))

        stimulus: npt.NDArray[np.int32] = (analog_in > 0).astype(np.int32)
        diff_stimulus: npt.NDArray[np.int32] = np.diff(stimulus)

        start_indices: npt.NDArray[np.int32] = np.where(diff_stimulus == 1)[0] + 1
        end_indices: npt.NDArray[np.int32] = np.where(diff_stimulus == -1)[0] + 1

        if stimulus[0] == 1:
            start_indices = np.insert(start_indices, 0, 0)
        if stimulus[-1] == 1:
            end_indices = np.append(end_indices, len(stimulus))

        sequences: npt.NDArray[np.int32] = np.vstack((start_indices, end_indices)).T

        durations: npt.NDArray[np.int32] = sequences[:, 1] - sequences[:, 0]

        min_duration: int = int(0.002 * analog_sampling_rate)
        valid_sequences: npt.NDArray[np.int32] = sequences[durations > min_duration]

        if len(valid_sequences) == 0:
            raise AnalogStimuliLengthError

        longest_sequence: npt.NDArray[np.int32] = valid_sequences[np.argmax(durations[durations > min_duration])]

        dur_longest = longest_sequence[-1] - longest_sequence[0]
        if (iter_count is not None) and (log_txt_path is not None):
            with open(log_txt_path, 'a') as f:
                f.write(f'[ITER {iter_count}] Stimulus duration: {dur_longest} samples\n')
                f.write(f'[ITER {iter_count}] Stimulus duration: {dur_longest / analog_sampling_rate} seconds\n')
                f.write(f'[ITER {iter_count}] Analog sampling rate: {analog_sampling_rate} Hz\n')
                f.write(f'[ITER {iter_count}] Analog indexes for stimulus begin'
                        f'(func: correct_visual_stimulus_voltage): {longest_sequence[0]}'
                        f'\n')
                f.write(f'[ITER {iter_count}] Analog indexes for stimulus end'
                        f'(func: correct_visual_stimulus_voltage): {longest_sequence[-1]}'
                        f'\n')

        stimulus_clean: npt.NDArray[np.bool_] = np.zeros(analog_in.shape, dtype=np.bool_)
        stimulus_clean[longest_sequence[0]:longest_sequence[1]] = True

        if return_debugging_info:
            return stimulus_clean, dur_longest
        else:
            return stimulus_clean

    @staticmethod
    def find_violet_blue_frames_gmm(data_to_stimulus):
        x = data_to_stimulus.reshape(-1, 1)

        gmm = GaussianMixture(
            n_components=2,
            covariance_type='full',
            max_iter=500,
            tol=1e-6,
            random_state=0
        )
        gmm.fit(x)

        labels = gmm.predict(x)

        means = gmm.means_.flatten()
        blue_label = np.argmax(means)  # higher intensity = blue
        violet_label = np.argmin(means)  # lower intensity = violet

        return labels, blue_label, violet_label

    @staticmethod
    def check_blueonly_signal(blue_data, violet_data, last_frame_changes, iter_count=None, log_txt_path=None):
        blue_prop = np.round(np.sum(blue_data) / blue_data.size * 100)
        violet_prop = np.round(np.sum(violet_data) / violet_data.size * 100)
        # here I calculate the proportion of events per each channel. If both blue and violet
        # are being used, I expect to be closed to 50%. if not, blue only is detected (violet only never happens)

        tolerance = 5

        if (np.int32(blue_prop - tolerance) < violet_prop < np.int32(blue_prop + tolerance)) and (45 < violet_prop < 55):
            begin_last_frame = np.argwhere(last_frame_changes == 1)[-1, 1]
            blue_only = False
            begin_last_frame_idx = np.int32(begin_last_frame).flatten()[0]
        else:
            begin_last_frame = np.argwhere(np.abs(last_frame_changes[0, :]) == 1)[-1]
            blue_only = True
            begin_last_frame_idx = \
                np.int32(begin_last_frame).flatten()[0]

        if (iter_count is not None) and (log_txt_path is not None):
            with open(log_txt_path, 'a') as f:
                f.write(
                    f"[ITER {iter_count}]  Percentage of analog samples in violet_line above mean: {violet_prop} %.\n")
                f.write(f"[ITER {iter_count}]  Percentage of analog samples in blue_line above mean: {blue_prop} %.\n")
                f.write(
                    f"[ITER {iter_count}]  How to read this information: if the proportion is similar (tolerance was set to"
                    f"{blue_prop} +/- {tolerance} the recording is considered violet stimulus active.")
                f.write(f"[ITER {iter_count}]  Blue Only: {blue_only}. If true, violet line was not detected\n")
        return begin_last_frame_idx, blue_only

    @staticmethod
    def plot_analog_data_validation(savedir, stimulus, blue, violet, name):
        savedir = os.path.join(savedir, name)

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            y=stimulus,
            name="Stimulus Line",
            mode="lines",
        ))

        fig.add_trace(go.Scatter(
            y=blue,
            name="Blue Line",
            mode="lines",
        ))

        fig.add_trace(go.Scatter(
            y=violet,
            name="Violet Line",
            mode="lines",
        ))

        fig.update_layout(
            title="Analog signals after processing",
            xaxis_title="Time (samples)",
            yaxis_title="Binary Value",
            template="simple_white",
        )
        fig.write_html(savedir)
        return savedir