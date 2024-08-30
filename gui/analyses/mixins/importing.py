import os
import glob as glb
from pathlib import PurePath
from tkinter import Tk, filedialog

import numpy as np
import numpy.typing as npt

from tifffile import imread
from scipy.io import loadmat
from scipy.stats import zscore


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


def correct_visual_stimulus_voltage(
    analog_in: npt.NDArray,
    analog_sampling_rate: np.int32
) -> npt.NDArray[np.int32]:
    """
    Find the longest continuous stimulus period in an analog input signal.

    Parameters
    ----------
    analog_in : npt.NDArray
        1D array of analog input values.
    analog_sampling_rate : int
        The sampling rate of the analog input.

    Returns
    -------
    npt.NDArray[np.int32]
        Boolean array indicating the longest stimulus period within the analog input signal.

    Raises
    ------
    AnalogStimuliLengthError
        If no valid stimulus sequence longer than a specified minimum duration is found.

    Notes
    -----
    The function identifies periods where the analog input is non-zero, signifying the presence
    of a stimulus. It calculates the start and end indices of these periods and then identifies the
    longest among them. The minimum duration of a valid stimulus is set to 2 milliseconds.
    """

    # Convert analog input to a binary representation of stimulus presence
    stimulus: npt.NDArray[np.int32] = (analog_in != 0).astype(np.int32)
    diff_stimulus: npt.NDArray[np.int32] = np.diff(stimulus)

    start_indices: npt.NDArray[np.int32] = np.where(diff_stimulus == 1)[0] + 1
    end_indices: npt.NDArray[np.int32] = np.where(diff_stimulus == -1)[0] + 1

    if stimulus[0] == 1:
        start_indices = np.insert(start_indices, 0, 0)
    if stimulus[-1] == 1:
        end_indices = np.append(end_indices, len(stimulus))

    # Combine start and end indices into a single array for vectorized operations
    sequences: npt.NDArray[np.int32] = np.vstack((start_indices, end_indices)).T

    # Calculate durations and filter sequences
    durations: npt.NDArray[np.int32] = sequences[:, 1] - sequences[:, 0]
    min_duration: int = int(0.002 * analog_sampling_rate)
    valid_sequences: npt.NDArray[np.int32] = sequences[durations > min_duration]

    if len(valid_sequences) == 0:
        raise AnalogStimuliLengthError

    # Find the longest sequence
    longest_sequence: npt.NDArray[np.int32] = valid_sequences[np.argmax(durations[durations > min_duration])]

    stimulus_clean: npt.NDArray[np.bool_] = np.zeros(analog_in.shape, dtype=np.bool_)
    stimulus_clean[longest_sequence[0]:longest_sequence[1]] = True

    return stimulus_clean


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

        # Convert 'prestim_samples' and 'poststim_samples' from arrays to integers for easier usage
        metadata['prestim_samples']: np.int32 = np.int32(metadata['prestim_samples'].flatten()[0])
        metadata['poststim_samples']: np.int32 = np.int32(metadata['poststim_samples'].flatten()[0])

        # Unpack 'im_size' into a dictionary for better organization
        im_size: npt.NDArray[np.int_] = metadata['im_size'].flatten()
        metadata['im_size'] = {
            'height': im_size[0],
            'width': im_size[1],
            'frames_samples': im_size[-1]
        }

        metadata['frame_time']: npt.NDArray = metadata['frame_time'].flatten() * 86400000  # Conversion from Unix time

        if metadata['prestim_samples'] + metadata['poststim_samples'] == metadata['im_size']['frames_samples']:
            pass
        else:
            raise ValueError(
                "Metadata contains inconsistent values, indicating a failure during recording."
                "Please check the metadata for consistency."
            )
        return metadata



    @staticmethod
    def _load_image_file(
            image_file: str,
            sfreq: np.float32,
            dark_frames_detection_threshold: np.float32
    ) -> tuple[npt.NDArray, dict]:
        """
        Load image data and infer frame types.

        Parameters:
        -----------
        image_file : str
            The path to the image file to be analyzed.

        sfreq : int
            The sampling frequency of the data, representing frames per second.

        Returns:
        --------
        frame_type : np.chararray
            A NumPy chararray of the same shape as the input data's third dimension. It contains
            frame type labels, such as 'dark', 'missed', 'blue', or 'violet', inferred from the
            image data.

        image_info : dict
            A dictionary containing information inferred from the image data, including the index of
            the last non-black frame, missed frames indices, and more.

        Notes:
        ------
        This method loads image data from the specified image file and analyzes it to classify individual
        frames based on their characteristics. The frame types are determined as follows:

        - 'dark' frames are those with stimulus values significantly lower than the minimum stimulus
          value in the z-scored data (below 95% of the minimum).

        - 'missed' frames are a subset of 'dark' frames, specifically those occurring within the first
          10 seconds of data (adjusted for the sampling frequency), which might be indicative of missed
          data capture at the start.

        - 'blue' frames are frames that precede the first 'dark' frame and have a stimulus value
          greater than 0.2.

        - 'violet' frames are frames that precede the first 'dark' frame and have a stimulus value
          within the range of -1 to -0.01.

        The function loads the image data from the specified image file and calculates the mean stimulus
        values across all frames. It then identifies the frame types based on the calculated z-scored data
        and returns a chararray with the frame type labels.

        The 'last_nonblack_frame' index indicates the last frame before the data turns completely black,
        based on the calculated frame types and the specified sampling frequency (sfreq).

        The 'missed_frames_idx' is a list of indices indicating frames that are classified as 'missed'.

        Example:
        ---------
        >>> image_file = "sample_image.tif"
        >>> sfreq = 30  # Sampling frequency of 30 frames per second
        >>> frame_type, image_info = YourClass._load_image(image_file, sfreq)
        >>> print(frame_type)
        chararray([['violet', 'violet', 'violet', 'violet', 'violet'],
                   ['violet', 'violet', 'violet', 'violet', 'violet'],
                   ['violet', 'violet', 'violet', 'violet', 'violet']], itemsize=6)
        >>> print(image_info['last_nonblack_frame'])
        123
        >>> print(image_info['missed_frames_idx'])
        [1, 2, 3, 4, 5]

        In this example, the 'image_file' is loaded, and the method preprocesses the image data to
        determine the frame types. The 'frame_type' variable contains the inferred frame types for each frame,
        and 'image_info' includes the 'last_nonblack_frame' index and the 'missed_frames_idx'.
        """
        image_data: npt.NDArray = np.transpose(imread(image_file, maxworkers=8), (1, 2, 0))

        data_to_stimulus: npt.NDArray = zscore(image_data.mean(axis=(0, 1)))

        data_min: np.int32 = data_to_stimulus.min()
        data_size: int = data_to_stimulus.size
        dark_idx_threshold: int = data_size - 10

        dark_idx_all_rec: npt.NDArray = np.where(data_to_stimulus < data_min * dark_frames_detection_threshold)[0]
        dark_idx_end_rec: npt.NDArray = dark_idx_all_rec[dark_idx_all_rec > dark_idx_threshold]

        frame_mask: npt.NDArray[np.bool_] = np.ones(data_size, dtype=np.bool_)
        frame_mask[dark_idx_end_rec]: npt.NDArray = False
        frame_mask[dark_idx_all_rec[dark_idx_all_rec < dark_idx_threshold]]: npt.NDArray = False
        last_accepted_video_frame = dark_idx_end_rec[0] - 1
        #TEMPORARY HARD CODE FOR DATA 20-Aug-2024_2
        blue_only=True

        def cut_end(last_accepted_video_frame, data_to_stimulus):
            """
            This is an utility function to use whith bklue recording only that cycle trhoufh dark frames at the end of the movie until it reaches  the required instensity therehold
            This is because with blue frames the end frame detection is not as clear
            And cutting at the end of the recording is not problemnatic, as wi wil cut even more later
            """
            last_frame_diff = np.abs(np.abs(data_to_stimulus[last_accepted_video_frame]) - np.abs(
                data_to_stimulus[last_accepted_video_frame - 1]))
            if last_frame_diff > 0.02:
                last_accepted_video_frame = last_accepted_video_frame - 1
                last_accepted_video_frame = cut_end(last_accepted_video_frame, data_to_stimulus)
                return last_accepted_video_frame
            else:
                return last_accepted_video_frame

        if blue_only:
            last_accepted_video_frame = cut_end(last_accepted_video_frame, data_to_stimulus)
            frame_mask[last_accepted_video_frame:] = False
            blue_mask = frame_mask
            violet_mask = np.full(blue_mask.shape, False)
            bad_frames_mask = blue_mask
            blue_indices = np.nonzero(blue_mask)[0]
            violet_indices = np.nonzero(violet_mask)[0]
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

            last_frame_color = 'blue' if np.argmin(np.array([blue_indices[0], violet_indices[0]])) == 0 else 'violet'
            first_frame_color = 'blue' if np.argmax(np.array([blue_indices[-1], violet_indices[-1]])) == 0 else 'violet'

        image_info: dict[any] = {
            'first_black_frame': dark_idx_end_rec[0],
            'last_accepted_video_frame': last_accepted_video_frame,
            'violet_mask': violet_mask,
            'blue_mask': blue_mask,
            'bad_frames_mask': bad_frames_mask,
            'violet_shape': [image_data.shape[0], image_data.shape[1], np.sum(violet_mask)],
            'blue_shape': [image_data.shape[0], image_data.shape[1], np.sum(blue_mask)],
            'full_shape': [image_data.shape[0], image_data.shape[1], last_accepted_video_frame],
            'last_frame_color': last_frame_color,
            'first_frame_color': first_frame_color,
            'bad_frames': np.argwhere(bad_frames_mask[:last_accepted_video_frame] == 0).flatten(),
            'end_black_frames_nr': len(dark_idx_end_rec)
        }

        return image_data, image_info

    @staticmethod
    def _load_analog_files(
            analog_file: str,
            stimulus_line: np.int32,
            blue_line: np.int32,
            violet_line: np.int32,
            analog_sampling_rate: np.float32
    ) -> tuple[npt.NDArray, dict, bool]:
        """
        Load analog data from a file and perform data preprocessing.

        Parameters:
        -----------
        analog_file : str
            The path to the analog data file to be loaded.

        stimulus_line : np.int32
            Index indicating the channel with stimulus onset information.

        blue_line : np.int32
            Index indicating the channel with blue stimulus information.

        violet_line : np.int32
            Index indicating the channel with violet stimulus information.

        Returns:
        --------
            analog_data: npt.NDArray
                Imported analog data
            analog_info: dict
                Info on analog data and stimulus onset

        Raises:
        --------
        ValueError:
            If the length of the 'analog_data' does not match the expected length based on the
            stimulus onset information, indicating potential data inconsistency.

        Notes:
        ------
        This method loads analog data from a specified file and performs several preprocessing steps
        to extract meaningful information from the data. The analog data is assumed to be a 2D array
        with time along the columns and various analog channels along the rows.

        1. The data is z-scored along the channel axis.

        2. The method identifies the active stimulus periods in the analog data. It treats the
           specified 'stimulus_line' as a trigger channel. When a non-zero value is detected
           on this channel, it is considered as the onset of a stimulus.

        3. For 'blue_line' and 'violet_line', the method marks stimulus periods by
           checking the z-scored data. If the z-score is less than 0, it is considered as not
           part of the stimulus period; otherwise, it is considered as part of the stimulus.

        4. The last channel is dropped as it typically contains only noise in the setup. The data
           is converted to int64 for further analysis.

        5. The method calculates the beginning of the last frame by finding indices where a stimulus
           frame begins, based on changes in the values of the 'blue_line' and 'violet_line' channels.
           This information is added to 'analog_info'.

        Returns a tuple containing the preprocessed analog data and the modified 'analog_info'
        dictionary.

        """

        analog_data, analog_info = analog_file  # same in both routines

        analog_data[0, :] = False  # same in both routines

        zscored: npt.NDArray[np.uint16] = zscore(analog_data, axis=1)  # same in both routines

        analog_data[stimulus_line, :] = correct_visual_stimulus_voltage(
            analog_data[stimulus_line, :],
            analog_sampling_rate=analog_sampling_rate
        )

        # replace with z-scored values
        analog_data[blue_line, :] = (zscored[blue_line, :] >= 0)
        analog_data[violet_line, :] = (zscored[violet_line, :] >= 0)

        analog_data: npt.NDArray[np.int32] = analog_data[:-1, :]

        last_frame_changes = np.diff(analog_data[[blue_line, violet_line], :].astype(np.int8), axis=1)

        # analog_info['begin_stimulus_idx'] = np.int32(np.argmax(analog_data[stimulus_line, :] == 1))

        # HERE MISSING THIS TEMPPRARY ADDED A N IF CONDITION. THE GABOR VSTIMULUS LINE SHOUDL BE LONGER

        if np.sum(analog_data[stimulus_line, :])>200:
            analog_info['begin_stimulus_idx'] =np.int32(np.argwhere(analog_data[stimulus_line, :] == 1)[0])[0]

        else:
            analog_info['begin_stimulus_idx'] =np.int32(np.argwhere(analog_data[stimulus_line, :] == 1)[-1])[0]

        blue_prop = np.round(np.sum(analog_data[blue_line, :])/analog_data[blue_line, :].size * 100)
        violet_prop = np.round(np.sum(analog_data[violet_line, :])/analog_data[violet_line, :].size * 100)

        if np.int32(blue_prop-2) < violet_prop < np.int32(blue_prop+2):
            blue_only = False
            analog_info['begin_last_frame_idx'] = np.int32(np.argwhere(last_frame_changes == 1)[-1, 1]).flatten()
        else:
            blue_only = True
            analog_info['begin_last_frame_idx'] = \
                np.int32(np.argwhere(np.abs(last_frame_changes[0, :]) == 1)[-1]).flatten()[0]

        return analog_data, analog_info, blue_only

    @staticmethod
    def analog_image_realignment(
            metadata: dict,
            begin_last_frame_idx: np.int32,
            begin_stimulus_idx: np.int32,
            last_nonblack_frame: np.int32,
            analog_sampling_rate: np.float32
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
        # previously was: first_stimon: np.int32 = np.argmin(np.abs(frame_time - begin_stimulus_time))
        differences: npt.NDArray[np.float64] = frame_time - begin_stimulus_time
        negative_indices: npt.NDArray[np.int64] = np.where(differences > 0)[0]
        first_stimon: np.int32 = np.int32(negative_indices[np.argmin(np.abs(differences[negative_indices]))])

        stimon_frames: npt.NDArray[np.bool_] = np.ones(frame_time.shape, dtype=np.bool_)
        stimon_frames[:first_stimon] = False

        metadata_updated: dict[any] = {
            'original': metadata,
            'analog_aligned': dict(frame_time=frame_time, prestim_frames=first_stimon, stimon_frames=stimon_frames)
        }

        return metadata_updated
