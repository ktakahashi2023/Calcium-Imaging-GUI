import numpy as np
import numpy.typing as npt
from scipy.signal import convolve2d


class ImageMixin:
    @staticmethod
    def compute_temporal_smoothing(
            to_smoothing: npt.NDArray,
            smoothing_factor: np.int32
    ) -> npt.NDArray:
        """
        Compute temporal smoothing for a given data array.

        Parameters:
        -----------
        to_smoothing : npt.NDArray
            A 2-dimensional NumPy array representing the data to be smoothed. The data should have
            temporal values along the columns.

        smoothing_factor : np.int32
            An integer specifying the size of the smoothing window for temporal smoothing.

        Returns:
        --------
        smoothed : npt.NDArray
            A NumPy array containing the smoothed data.

        Notes:
        ------
        This function performs temporal smoothing on a 2D data array. It applies a smoothing kernel to
        the data, which is calculated based on the provided 'smoothing_factor'. The function operates
        on temporal data, with each column representing a different temporal signal.

        The steps involved in the smoothing process include:
        1. Reshaping the input data to work with it more effectively.

        2. Creating a smoothing kernel based on the 'smoothing_factor'.

        3. Calculating cumulative sums for segments of the data to handle the edges efficiently.

        4. Applying the smoothing kernel using 2D convolution.

        5. Concatenating the smoothed segments back together.

        The result is a smoothed data array.

        Example:
        ---------
        >>> data_to_smooth = np.array([[1, 2, 3, 4, 5],
        ...                           [6, 7, 8, 9, 10]])
        >>> smoothing_window = 3
        >>> smoothed_data = compute_temporal_smoothing(data_to_smooth, smoothing_window)
        >>> print(smoothed_data)
        array([[0.5, 2.5, 3.5, 4.5],
               [6.5, 8.5, 9.5, 10.5]])
        """

        # Create a smoothing kernel
        kernel: npt.NDArray = np.ones((1, smoothing_factor)) / smoothing_factor

        # Calculate cumulative sums for padding
        padding_begin: npt.NDArray = to_smoothing[:, 0:smoothing_factor - 2].cumsum(axis=1)
        padding_begin2: npt.NDArray = padding_begin[:, ::2] / np.arange(1, smoothing_factor - 1, 2)
        padding_end: npt.NDArray = to_smoothing[:, -1:-(smoothing_factor - 1):-1].cumsum(axis=1)
        padding_end2: npt.NDArray = padding_end[:, ::-2] / np.arange(smoothing_factor - 2, 0, -2)

        # Apply convolution for smoothing
        smoothed: npt.NDArray = convolve2d(to_smoothing, kernel, 'full')

        # Concatenate padding and smoothed data
        smoothed = np.concatenate(
            [padding_begin2, smoothed[:, smoothing_factor - 1:-smoothing_factor + 1], padding_end2],
            axis=1
        )

        return smoothed

    @staticmethod
    def compute_baseline_norm(
        input_image: npt.NDArray[np.uint16],
        baseline_duration: np.int32,
        channel_indices: npt.NDArray[np.bool_],
        keepdims: bool = False
    ) -> npt.NDArray:
        """
        Compute baseline-normalized channel values from an input image.

        This function normalizes specified channels of a given 3D image by their baseline values.
        The baseline is calculated over a specified duration for each channel. The normalization
        is achieved by subtracting and then dividing by the channel-specific baseline average.

        Parameters
        ----------
        input_image : npt.NDArray[np.uint16]
            A 3-dimensional NumPy array representing the raw image data.
            The dimensions are expected to be in the format (height, width, channels).

        baseline_duration : np.int32
            An integer specifying the duration (in frames) of the baseline period.
            This duration is used for calculating the baseline average for normalization.

        channel_indices : npt.NDArray
            A 1-dimensional array of integers indicating the indices of the channels
            in 'input_image' that should be baseline-normalized.

        Returns
        -------
        npt.NDArray[np.uint16]
            A 2-dimensional NumPy array containing the baseline-normalized channel values.
            The dimensions are (number of pixels, number of channels specified by channel_indices).

        Notes
        -----
        The function executes the following steps:
        1. Creates a mask_projector to select channels within the baseline duration.
        2. Extracts the specified channels from 'input_image'.
        3. Calculates the average value for each channel over the baseline duration.
        4. Normalizes the channel values by subtracting and dividing by the baseline average.

        This normalization technique is often used in image processing tasks, particularly
        in scientific applications where relative changes to a baseline state are of interest.

        Examples
        --------
        >>> input_image = np.random.rand(100, 100, 10)
        >>> baseline_duration = 5
        >>> channel_indices = np.array([0, 1, 2])
        >>> normalized = compute_baseline_norm(input_image, baseline_duration, channel_indices)
        >>> normalized.shape
        (10000, 3)
        """

        baseline_mask = np.arange(input_image.shape[2]) < baseline_duration
        baseline_mask = baseline_mask[channel_indices]

        input_image = input_image[:, :, channel_indices]
        baseline_average = np.mean(input_image[:, :, baseline_mask], axis=2, keepdims=True)

        normalized_channel = (input_image - baseline_average) / baseline_average

        if keepdims:
            return normalized_channel
        else:
            return normalized_channel.reshape(-1, normalized_channel.shape[-1])
