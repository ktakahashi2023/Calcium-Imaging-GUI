import cv2
import numpy as np
import numpy.typing as npt

from sklearn.decomposition import PCA
from scipy.interpolate import interp1d
from scipy.ndimage import gaussian_filter


class ImageMixin:

    def process_single_colorline(
            self,
            image_raw: npt.NDArray[np.uint16],
            baseline_duration: np.int32,
            channel_indices: npt.NDArray[np.bool_],
            bad_frame_mask: npt.NDArray[np.bool_],
            frame_time: np.float64,
            clean_timestamps: npt.NDArray[np.float64]
    ):

        corrected_mask: npt.NDArray[np.bool_] = np.logical_and(channel_indices, bad_frame_mask)
        clean_frame_time: npt.NDArray[np.bool_] = frame_time[corrected_mask]  # removing bad frames

        clean_image: npt.NDArray[np.uint16] = image_raw[:, :, corrected_mask]

        interpolator = interp1d(clean_frame_time, clean_image, fill_value="extrapolate")
        interpolated_image: npt.NDArray[np.float64] = interpolator(clean_timestamps)

        # breakpoint()

        norm: npt.NDArray[np.float64] = self.compute_baseline_norm(
            interpolated_image,
            baseline_duration=baseline_duration,
            time_axis=2,
            keepdims=True
        )

        # norm = self._compute_histogram_normalization(norm)
        # norm = self._compute_pca(norm)
        norm = norm.reshape(-1, norm.shape[-1])

        return norm

    @staticmethod
    def _compute_histogram_normalization(data: npt.NDArray[np.float64]) -> npt.NDArray[np.uint8]:
        equalized = []
        for i in range(data.shape[2]):
            normalized_data = cv2.normalize(data[:, :, i], None, alpha=0, beta=255, norm_type=cv2.NORM_MINMAX)

            data_uint8 = normalized_data.astype(np.uint8)

            equalized.append(cv2.equalizeHist(data_uint8))

        equalized = np.stack(equalized, axis=2)

        return equalized

    @staticmethod
    def _compute_pca(data, n_components=1):
        reconstructed = []
        for i in range(data.shape[2]):

            to_pca = data[:, :, i].reshape(-1, 1)
            pca = PCA(n_components=n_components)
            trained_pca = pca.fit(to_pca)
            reduced_frame = trained_pca.transform(to_pca)

            reconstructed_frame = pca.inverse_transform(reduced_frame)

            reconstructed_frame = reconstructed_frame.reshape(data.shape[0], data.shape[1])
            reconstructed_frame = reconstructed_frame.astype(dtype=np.uint8)
            reconstructed.append(reconstructed_frame)

        reconstructed = np.stack(reconstructed, axis=2)

        return reconstructed

    @staticmethod
    def apply_gaussian_smoothing(input_array: npt.NDArray, parameters: object):

        smoothed_array = input_array.copy()
        if parameters.spatial:
            smoothed_array[..., :-1] = gaussian_filter(
                smoothed_array[..., :-1],
                sigma=parameters.sigma,
                radius=parameters.radius
            )

        if parameters.temporal:
            smoothed_array[..., -1] = gaussian_filter(
                smoothed_array[..., -1],
                sigma=parameters.sigma,
                radius=parameters.radius
            )

        return smoothed_array

    @staticmethod
    def compute_baseline_norm(
        input_image: npt.NDArray[np.uint16],
        baseline_duration: np.int32,
        time_axis: int,
        keepdims: bool = False,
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

        """
        baseline_mask = np.arange(input_image.shape[2]) < baseline_duration

        onset = np.argwhere(baseline_mask)[-1][0]+1

        if len(input_image.shape) > 1:

            _slice = np.s_[:, :, :onset]
        elif time_axis == 0 and len(input_image.shape) == 1:
            _slice = np.s_[:onset]

        baseline = input_image[_slice].mean(axis=time_axis, keepdims=True)

        normalized_channel = (input_image - baseline)/baseline

        if keepdims:
            return normalized_channel
        else:
            return normalized_channel.reshape(-1, normalized_channel.shape[-1])
