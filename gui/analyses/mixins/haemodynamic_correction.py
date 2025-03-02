import numpy as np
import numpy.typing as npt

from scipy.signal import convolve2d


class HaemodynamicCorrectionMixin:

    def haemodynamic_correction(
            self,
            norm_blue: npt.NDArray[np.float64],
            norm_violet: npt.NDArray[np.float64],
            kernel_smoothing_factor: np.int32
    ) -> npt.NDArray[np.float64]:
        """
        Perform hemodynamic correction on normalized and smoothed fluorescence imaging data.

        This method applies hemodynamic correction to multi-channel fluorescence imaging data using linear regression.
        It computes linear regression coefficients between the normalized 'blue' and smoothed 'violet' channels
        and uses these coefficients to correct the 'blue' channel data for hemodynamic artifacts.

        Parameters
        ----------
        norm_blue : npt.NDArray[np.float64]
            Normalized blue channel fluorescence imaging data, typically a 2D array (space, time).

        smoothed_violet : npt.NDArray[np.float64]
            Smoothed violet channel fluorescence imaging data, matching the dimensions of `norm_blue`.

        Returns
        -------
        npt.NDArray[np.float64]
            The hemodynamically corrected blue channel data, matching the dimensions of `norm_blue`.

        Notes
        ------
        - Linear regression is used to model the relationship between the 'blue' and 'violet' channels.
        - The correction is applied by subtracting the predicted 'blue' channel data (based on the 'violet' channel)
          from the normalized 'blue' channel data.
        """

        smoothed_violet: npt.NDArray[np.float64] = self._compute_temporal_smoothing(
            norm_violet,
            kernel_smoothing_factor
        )

        to_lstsq: npt.NDArray[np.float64] = np.stack((norm_blue, smoothed_violet, np.ones(norm_blue.shape)),
                                                     axis=2)

        coeffs = []
        for i in range(to_lstsq.shape[0]):
            coeffs.append(np.linalg.lstsq(
                to_lstsq[i, :, 1:],
                to_lstsq[i, :, 0],
                rcond=None
            )[0]
                          )

        linreg_coeffs = np.array(coeffs).reshape(-1, 2)[:, :, np.newaxis]

        linreg_prediction: npt.NDArray[np.float64] = smoothed_violet * linreg_coeffs[:, 0, :] + linreg_coeffs[:, 1, :]
        corrected_data: npt.NDArray[np.float64] = norm_blue - linreg_prediction

        return corrected_data

    @staticmethod
    def _compute_temporal_smoothing(
            to_smoothing: npt.NDArray,
            smoothing_factor: np.int32
    ) -> npt.NDArray:
        kernel: npt.NDArray = np.ones((1, smoothing_factor)) / smoothing_factor

        padding_begin: npt.NDArray = to_smoothing[:, 0:smoothing_factor - 2].cumsum(axis=1)
        padding_begin2: npt.NDArray = padding_begin[:, ::2] / np.arange(1, smoothing_factor - 1, 2)
        padding_end: npt.NDArray = to_smoothing[:, -1:-(smoothing_factor - 1):-1].cumsum(axis=1)
        padding_end2: npt.NDArray = padding_end[:, ::-2] / np.arange(smoothing_factor - 2, 0, -2)

        smoothed: npt.NDArray = convolve2d(to_smoothing, kernel, 'full')

        smoothed = np.concatenate(
            [padding_begin2, smoothed[:, smoothing_factor - 1:-smoothing_factor + 1], padding_end2],
            axis=1
        )

        return smoothed
